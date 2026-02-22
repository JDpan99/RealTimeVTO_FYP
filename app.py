import time
from flask import Flask, render_template, Response, request, jsonify
import cv2
import numpy as np
import open3d as o3d
from ultralytics import YOLO
import math
import os
import copy
from threading import Lock

app = Flask(__name__)

# --- VTO SETTINGS ---
# Available garments - add more .glb files to data folder
AVAILABLE_GARMENTS = {
    't-shirt': {
        'name': 'T-Shirt',
        'path': 'data/t_shirt.glb',
        'icon': '👕',
        'v_offset': -70,
        'h_offset': 0,
        'scale': 1.25,
        'yaw': -30,
        'tilt': 5,
    },
    'hoodie': {
        'name': 'Hoodie',
        'path': 'data/hoodie.glb',
        'icon': '🧥',
        'v_offset': -70,
        'h_offset': 0,
        'scale': 0.9,
        'yaw': 0,
        'tilt': 10,
    },
    
    'sweater': {
        'name': 'Sweater',
        'path': 'data/sweater.glb',
        'icon': '🧥',
        'v_offset': -10,
        'h_offset': 0,
        'scale': 1.15,
        'yaw': 0,
        'tilt': 3,
    }
}

# Default garment
CURRENT_GARMENT = 't-shirt'
SHIRT_PATH = AVAILABLE_GARMENTS[CURRENT_GARMENT]['path']

if not os.path.exists(SHIRT_PATH):
    print(f"⚠️ WARNING: {SHIRT_PATH} not found! Using fallback...")
    SHIRT_PATH = None

# --- GLOBAL LOCKS FOR THREAD SAFETY ---
render_lock = Lock()
state_lock = Lock()

# --- INITIALIZE 3D ENGINE ---
print("🎨 Initializing Enhanced 3D Rendering Engine...")

# Load and prepare mesh
if SHIRT_PATH and os.path.exists(SHIRT_PATH):
    original_mesh = o3d.io.read_triangle_mesh(SHIRT_PATH)
else:
    # Fallback: Create a simple t-shirt shaped mesh
    print("Creating fallback mesh...")
    original_mesh = o3d.geometry.TriangleMesh.create_box(width=1.0, height=1.2, depth=0.1)

# Properly orient the mesh
original_mesh.compute_vertex_normals()
original_mesh.translate(-original_mesh.get_center())

# FINAL SOLUTION: Only X-axis rotation = right-side up AND front-facing
R_initial = original_mesh.get_rotation_matrix_from_xyz((np.radians(180), 0, 0))
original_mesh.rotate(R_initial, center=(0, 0, 0))

# Enhanced Material Properties
original_mesh.paint_uniform_color([0.2, 0.4, 0.7])  # Deep blue fabric

mesh = copy.deepcopy(original_mesh)

# Load YOLO model
print("🤖 Loading YOLO Pose Detection Model...")
yolo_model = YOLO('yolov8n-pose.pt')

# Initialize camera
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
camera.set(cv2.CAP_PROP_FPS, 30)

# --- GLOBAL STATE ---
default_garment = AVAILABLE_GARMENTS[CURRENT_GARMENT]
vto_state = {
    # Position and scale (from current garment)
    "v_offset": default_garment['v_offset'],
    "h_offset": default_garment['h_offset'],
    "scale": default_garment['scale'],
    
    # Rotation (from current garment)
    "yaw": default_garment['yaw'],
    "tilt": default_garment['tilt'],
    "roll": 0,
    "pivot_y": 50,
    
    # Smoothing
    "prev_yaw": 0.0,
    "raw_ai_angle": 0.0,
    "smooth_factor": 0.2,
    
    # Lighting
    "ambient_light": 0.9,
    "diffuse_light": 0.8,
    "specular_light": 0.9,
    
    # Material
    "shirt_color": [0.2, 0.4, 0.7],
    "metallic": 0.1,
    "roughness": 0.8,
    
    # Render quality
    "render_width": 800,
    "render_height": 800,
    
    # Features
    "show_skeleton": False,
    "show_bounds": False,
    "mirror_mode": True,
    
    # Garment selection
    "current_garment": CURRENT_GARMENT,
}

def update_mesh_material():
    """Update mesh color based on current state"""
    with state_lock:
        color = vto_state["shirt_color"]
    
    # Wait for vis to be initialized
    if vis is not None:
        with render_lock:
            mesh.paint_uniform_color(color)

def load_garment(garment_id):
    """Load a new garment mesh"""
    global original_mesh, mesh
    
    if garment_id not in AVAILABLE_GARMENTS:
        return False, f"Garment '{garment_id}' not found"
    
    garment_info = AVAILABLE_GARMENTS[garment_id]
    garment_path = garment_info['path']
    
    # Check if file exists
    if not os.path.exists(garment_path):
        return False, f"File not found: {garment_path}"
    
    try:
        # Load new mesh
        new_mesh = o3d.io.read_triangle_mesh(garment_path)
        
        # Properly orient the mesh
        new_mesh.compute_vertex_normals()
        new_mesh.translate(-new_mesh.get_center())
        
        # Apply initial rotation (front-facing)
        R_initial = new_mesh.get_rotation_matrix_from_xyz((np.radians(180), 0, 0))
        new_mesh.rotate(R_initial, center=(0, 0, 0))
        
        # Apply current color
        with state_lock:
            color = vto_state["shirt_color"]
        new_mesh.paint_uniform_color(color)
        
        # Update original_mesh - rendering thread will pick it up
        with render_lock:
            original_mesh = new_mesh
        
        # Apply garment-specific settings
        with state_lock:
            vto_state["current_garment"] = garment_id
            vto_state["v_offset"] = garment_info['v_offset']
            vto_state["h_offset"] = garment_info['h_offset']
            vto_state["scale"] = garment_info['scale']
            vto_state["yaw"] = garment_info['yaw']
            vto_state["tilt"] = garment_info['tilt']
            vto_state["prev_yaw"] = garment_info['yaw']  # Reset smoothed rotation
            vto_state["raw_ai_angle"] = 0.0
        
        print(f"✅ Loaded {garment_info['name']} with settings:")
        print(f"   V_Offset: {garment_info['v_offset']}, H_Offset: {garment_info['h_offset']}")
        print(f"   Scale: {garment_info['scale']}, Yaw: {garment_info['yaw']}, Tilt: {garment_info['tilt']}")
        
        return True, f"Loaded {garment_info['name']}"
        
    except Exception as e:
        return False, f"Error loading garment: {str(e)}"


# --- SHARED RENDERING BUFFER ---
latest_3d_render = None
render_buffer_lock = Lock()
vis = None  # Will be created in rendering thread

def rendering_thread():
    """Dedicated thread for 3D rendering - Creates its own visualizer!"""
    global latest_3d_render, vis
    
    print("🎨 Starting dedicated rendering thread...")
    
    # Create visualizer IN THIS THREAD
    vis = o3d.visualization.Visualizer()
    vis.create_window(width=800, height=800, visible=False)
    vis.add_geometry(mesh)
    
    # Enhanced Rendering Options
    opt = vis.get_render_option()
    opt.background_color = np.asarray([0.0, 1.0, 0.0])  # Green screen
    opt.light_on = True
    opt.mesh_show_back_face = True
    opt.mesh_show_wireframe = False
    opt.point_size = 1.0
    opt.line_width = 1.0
    
    # Set up camera
    view_ctrl = vis.get_view_control()
    view_ctrl.set_zoom(0.6)
    view_ctrl.set_front([0, 0, -1])
    view_ctrl.set_lookat([0, 0, 0])
    view_ctrl.set_up([0, -1, 0])
    
    print("✅ Visualizer created in rendering thread")
    
    while True:
        try:
            # Get current rotation angles
            with state_lock:
                current_yaw = vto_state["prev_yaw"]
                tilt_angle = vto_state["tilt"]
                base_color = vto_state["shirt_color"]
                brightness = (vto_state["ambient_light"] + vto_state["diffuse_light"]) 
            
            # Render 3D garment in THIS DEDICATED THREAD ONLY
            with render_lock:
                try:
                    # Reset mesh to original state
                    mesh.vertices = o3d.utility.Vector3dVector(np.asarray(original_mesh.vertices))
                    mesh.triangles = o3d.utility.Vector3iVector(np.asarray(original_mesh.triangles))
                    
                    # Apply brightness
                    bright_color = np.array(base_color) * brightness
                    bright_color = np.clip(bright_color, 0.0, 1.0)
                    mesh.paint_uniform_color(bright_color.tolist())

                    # Apply Y-axis rotation (yaw)
                    R_yaw = mesh.get_rotation_matrix_from_xyz((0, np.radians(current_yaw), 0))
                    mesh.rotate(R_yaw, center=(0, 0, 0))
                    
                    # Apply roll (shoulder tilt)
                    R_roll = mesh.get_rotation_matrix_from_xyz((0, 0, np.radians(tilt_angle)))
                    mesh.rotate(R_roll, center=(0, 0, 0))
                    
                    # Update normals
                    mesh.compute_vertex_normals()
                    
                    # Update geometry in visualizer
                    vis.update_geometry(mesh)
                    vis.poll_events()
                    vis.update_renderer()
                    
                    # Capture rendered image
                    image = vis.capture_screen_float_buffer(do_render=False)
                    image = np.asarray(image)
                    
                    # Store in shared buffer
                    with render_buffer_lock:
                        latest_3d_render = image.copy()
                        
                except Exception as e:
                    print(f"Rendering error: {e}")
            
            # Small sleep to limit rendering rate
            time.sleep(0.03)  # ~30 FPS
            
        except Exception as e:
            print(f"Rendering thread error: {e}")
            time.sleep(0.1)

def generate_frames():
    """Main video streaming function - reads from rendering thread"""
    frame_count = 0
    
    while True:
        success, frame = camera.read()
        if not success:
            break
        
        frame_count += 1
        
        # Mirror mode
        with state_lock:
            mirror = vto_state["mirror_mode"]
        
        if mirror:
            frame = cv2.flip(frame, 1)
        
        # Run YOLO pose detection
        results = yolo_model(frame, verbose=False)
        
        # Extract pose information
        cx, cy, tilt_angle, shldr_width = 0, 0, 0, 0
        shoulder_left, shoulder_right, nose = None, None, None
        person_detected = False
        
        for r in results:
            if r.keypoints is not None and len(r.keypoints.xy) > 0:
                kpts = r.keypoints.xy[0].cpu().numpy()
                
                # Check if we have valid shoulder and nose keypoints
                if len(kpts) > 6 and kpts[5][0] > 0 and kpts[6][0] > 0:
                    shoulder_left = kpts[5]
                    shoulder_right = kpts[6]
                    nose = kpts[0]
                    person_detected = True
                    
                    # Calculate center point between shoulders
                    cx = (shoulder_left[0] + shoulder_right[0]) / 2
                    cy = (shoulder_left[1] + shoulder_right[1]) / 2
                    
                    # Calculate shoulder width and tilt
                    dx = shoulder_right[0] - shoulder_left[0]
                    dy = shoulder_right[1] - shoulder_left[1]
                    shldr_width = np.sqrt(dx**2 + dy**2)
                    
                    if dx != 0:
                        tilt_angle = math.degrees(math.atan(dy / dx))
                    
                    # Calculate rotation based on nose position
                    if shldr_width > 30 and nose[0] > 0:
                        span = shoulder_right[0] - shoulder_left[0]
                        if abs(span) > 30:
                            nose_ratio = (nose[0] - shoulder_left[0]) / span
                            ai_angle = (nose_ratio - 0.5) * -140
                            
                            # Invert for mirror mode
                            if mirror:
                                ai_angle = -ai_angle
                            
                            with state_lock:
                                vto_state["raw_ai_angle"] = ai_angle
                            
                            # Smooth rotation
                            with state_lock:
                                target_yaw = ai_angle + vto_state["yaw"]
                                smooth = vto_state["smooth_factor"]
                                vto_state["prev_yaw"] = (
                                    vto_state["prev_yaw"] * (1 - smooth) + 
                                    target_yaw * smooth
                                )
                    
                    # Optional: Draw skeleton
                    with state_lock:
                        show_skel = vto_state["show_skeleton"]
                    
                    if show_skel:
                        # Draw shoulder line
                        cv2.line(frame, 
                                tuple(shoulder_left.astype(int)), 
                                tuple(shoulder_right.astype(int)), 
                                (0, 255, 0), 3)
                        # Draw keypoints
                        cv2.circle(frame, tuple(shoulder_left.astype(int)), 8, (255, 0, 0), -1)
                        cv2.circle(frame, tuple(shoulder_right.astype(int)), 8, (0, 255, 0), -1)
                        cv2.circle(frame, tuple(nose.astype(int)), 8, (0, 0, 255), -1)
                        
                        # Draw center point
                        cv2.circle(frame, (int(cx), int(cy)), 10, (255, 0, 255), -1)
                        
                        # Draw text labels
                        cv2.putText(frame, f"Shoulder Width: {int(shldr_width)}px", (10, 70), 
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # --- 3D RENDERING (Read from dedicated thread) ---
        with render_buffer_lock:
            if latest_3d_render is not None:
                image = latest_3d_render.copy()
            else:
                image = np.zeros((800, 800, 3), dtype=np.float32)
        
        # --- OVERLAY LOGIC ---
        if image.shape[0] > 0 and shldr_width > 0:
            # Convert to BGR
            image = (image * 255).astype(np.uint8)
            img_bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            
            # Create mask from green screen
            mask = cv2.inRange(img_bgr, np.array([0, 200, 0]), np.array([100, 255, 100]))
            mask_inv = cv2.bitwise_not(mask)
            mask_inv = cv2.GaussianBlur(mask_inv, (5, 5), 0)
            
            # Create RGBA image
            b, g, r = cv2.split(img_bgr)
            shirt_final = cv2.merge([b, g, r, mask_inv])
            
            # Scale based on shoulder width
            with state_lock:
                scale_factor = vto_state["scale"]
                render_size = vto_state["render_width"]
            
            # Perfect multiplier for proper fit
            scale = (shldr_width * 2.0 * scale_factor) / render_size
            
            if scale > 0.1:
                new_w = int(render_size * scale)
                new_h = int(render_size * scale)
                
                # Resize shirt
                shirt_resized = cv2.resize(shirt_final, (new_w, new_h), 
                                          interpolation=cv2.INTER_LINEAR)
                
                # Apply tilt rotation
                M = cv2.getRotationMatrix2D((new_w//2, new_h//2), tilt_angle, 1.0)
                shirt_rotated = cv2.warpAffine(shirt_resized, M, (new_w, new_h))
                
                # Position shirt on upper body
                with state_lock:
                    v_off = vto_state["v_offset"]
                    h_off = vto_state["h_offset"]
                    raw_angle = vto_state["raw_ai_angle"]  # Get current rotation

                # Calculate dynamic horizontal offset based on rotation
                dynamic_h_offset = raw_angle * -2.0  # Adjust 0.8 to control sensitivity
                
                # Better alignment with shoulders
                tx = int(cx - (new_w // 2) + h_off + dynamic_h_offset)
                ty = int(cy - (new_h * 0.20) + v_off)
                
                # Safe overlay with alpha blending
                h, w = frame.shape[:2]
                
                # Calculate valid regions
                y1 = max(0, ty)
                y2 = min(h, ty + new_h)
                x1 = max(0, tx)
                x2 = min(w, tx + new_w)
                
                y1_o = max(0, -ty)
                y2_o = min(new_h, h - ty)
                x1_o = max(0, -tx)
                x2_o = min(new_w, w - tx)
                
                if y1 < y2 and x1 < x2:
                    # Extract regions
                    overlay_region = shirt_rotated[y1_o:y2_o, x1_o:x2_o]
                    background_region = frame[y1:y2, x1:x2].copy()
                    
                    # Alpha blending
                    alpha = overlay_region[:, :, 3] / 255.0
                    alpha = np.expand_dims(alpha, axis=2)
                    
                    # Blend
                    blended = (alpha * overlay_region[:, :, :3] + 
                              (1 - alpha) * background_region).astype(np.uint8)
                    
                    frame[y1:y2, x1:x2] = blended
        
        # Add UI overlay
        add_ui_overlay(frame, person_detected)
        
        # Encode frame for streaming
        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
        frame_bytes = buffer.tobytes()
        
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

def add_ui_overlay(frame, person_detected):
    """Add status overlay to frame"""
    h, w = frame.shape[:2]
    
    # Status indicator - only show if person detected
    if person_detected:
        status_color = (0, 255, 0)
        status_text = "PERSON DETECTED"
        
        cv2.rectangle(frame, (10, 10), (250, 50), (0, 0, 0), -1)
        cv2.rectangle(frame, (10, 10), (250, 50), status_color, 2)
        cv2.putText(frame, status_text, (20, 35), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)
    
    # LIVE indicator
    cv2.putText(frame, "LIVE", (w - 80, 30), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

# --- API ROUTES ---
def convert_to_json_serializable(obj):
    """Convert numpy types to Python types for JSON serialization"""
    if isinstance(obj, dict):
        return {k: convert_to_json_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_json_serializable(item) for item in obj]
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, (np.float32, np.float64)):
        return float(obj)
    elif isinstance(obj, (np.int32, np.int64)):
        return int(obj)
    else:
        return obj

# --- ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/diagnostic')
def diagnostic():
    """Diagnostic page for testing controls"""
    return render_template('diagnostic.html')

@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/settings', methods=['GET', 'POST'])
def settings():
    """API endpoint to get/update VTO settings"""
    
    if request.method == 'POST':
        data = request.json
        with state_lock:
            # Update settings
            for key, value in data.items():
                if key in vto_state:
                    vto_state[key] = value
            
            # Update mesh if color changed
            if 'shirt_color' in data:
                color = data['shirt_color']
        
        # Update mesh material (with its own lock)
        if 'shirt_color' in data:
            with render_lock:
                mesh.paint_uniform_color(color)
        
        with state_lock:
            # Convert numpy types to Python types for JSON
            clean_state = convert_to_json_serializable(dict(vto_state))
            return jsonify({"success": True, "settings": clean_state})
    
    else:
        with state_lock:
            # Convert numpy types to Python types for JSON
            clean_state = convert_to_json_serializable(dict(vto_state))
            return jsonify(clean_state)

@app.route('/api/reset', methods=['POST'])
def reset_settings():
    """Reset settings to current garment's defaults"""
    with state_lock:
        current_garment = vto_state["current_garment"]
        garment_info = AVAILABLE_GARMENTS.get(current_garment)
        
        if garment_info:
            vto_state.update({
                "v_offset": garment_info['v_offset'],
                "h_offset": garment_info['h_offset'],
                "scale": garment_info['scale'],
                "yaw": garment_info['yaw'],
                "tilt": garment_info['tilt'],
                "prev_yaw": 0.0,
            })
    
    return jsonify({"success": True, "message": "Settings reset to garment defaults"})

@app.route('/api/color', methods=['POST'])
def change_color():
    """Change shirt color"""
    data = request.json
    color = data.get('color', [0.2, 0.4, 0.7])
    
    with state_lock:
        vto_state["shirt_color"] = color
    
    # Update mesh with render lock (only if vis is ready)
    if vis is not None:
        with render_lock:
            mesh.paint_uniform_color(color)
    
    return jsonify({"success": True, "color": color})

@app.route('/api/garments', methods=['GET'])
def get_garments():
    """Get list of available garments"""
    garments_list = []
    for garment_id, info in AVAILABLE_GARMENTS.items():
        garments_list.append({
            'id': garment_id,
            'name': info['name'],
            'icon': info['icon'],
            'available': os.path.exists(info['path'])
        })
    
    with state_lock:
        current = vto_state["current_garment"]
    
    return jsonify({
        "garments": garments_list,
        "current": current
    })

@app.route('/api/garment', methods=['POST'])
def change_garment():
    """Switch to a different garment"""
    data = request.json
    garment_id = data.get('garment_id', 't-shirt')
    
    success, message = load_garment(garment_id)
    
    return jsonify({
        "success": success,
        "message": message,
        "garment_id": garment_id
    })

if __name__ == '__main__':
    print("🚀 Starting Virtual Try-On Server...")
    print("📱 Open http://localhost:5000 in your browser")
    print("🔧 Controls are now REAL-TIME responsive!")
    print("=" * 50)
    
    # Start dedicated rendering thread
    import threading
    render_thread = threading.Thread(target=rendering_thread, daemon=True)
    render_thread.start()
    
    # Wait for rendering thread to initialize
    print("⏳ Waiting for rendering thread to initialize...")
    time.sleep(2)  # Give it time to create visualizer
    print("✅ Rendering thread ready")
    
    # Use Waitress for proper multi-threading
    from waitress import serve
    print("✅ Starting Waitress server...")
    serve(app, host='0.0.0.0', port=5000, threads=4)