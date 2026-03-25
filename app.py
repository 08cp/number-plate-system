from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import uuid
import database
from detector import PlateDetector

app = Flask(__name__, static_folder='static')
CORS(app)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

detector = PlateDetector()

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/detect', methods=['POST'])
def detect_plate():
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No image selected'}), 400
    
    safe_name = secure_filename(file.filename) or 'upload.jpg'
    filename = f"{uuid.uuid4().hex}_{safe_name}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    try:
        file.save(filepath)
    except PermissionError as e:
        return jsonify({'error': f'Cannot save file — permission denied: {e}'}), 500
    except Exception as e:
        return jsonify({'error': f'Failed to save uploaded file: {e}'}), 500
    
    try:
        result = detector.detect(filepath)
        
        if result:
            plate_id = database.insert_plate(
                plate_text=result['plate_text'],
                confidence=result['confidence'],
                image_path=filepath,
                vehicle_type=request.form.get('vehicle_type'),
                notes=request.form.get('notes')
            )
            result['id'] = plate_id
            result['image_path'] = f'/uploads/{filename}'
            return jsonify({'success': True, 'data': result})
        else:
            # Temporary: keep the file so we can debug image quality or OCR failure
            # os.remove(filepath)
            return jsonify({'error': 'No plate detected'}), 404
            
    except Exception as e:
        if os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({'error': str(e)}), 500

@app.route('/api/plates', methods=['GET'])
def list_plates():
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    plates = database.get_all_plates(page, per_page)
    stats = database.get_stats()
    return jsonify({'plates': plates, 'stats': stats})

@app.route('/api/plates/<int:plate_id>', methods=['GET'])
def get_plate(plate_id):
    plate = database.get_plate_by_id(plate_id)
    if plate:
        return jsonify(plate)
    return jsonify({'error': 'Plate not found'}), 404

@app.route('/api/plates/<int:plate_id>', methods=['DELETE'])
def delete_plate(plate_id):
    if database.delete_plate(plate_id):
        return jsonify({'success': True})
    return jsonify({'error': 'Plate not found'}), 404

@app.route('/api/search', methods=['GET'])
def search_plates():
    query = request.args.get('query', '')
    if not query:
        return jsonify({'plates': []})
    plates = database.search_plates(query)
    return jsonify({'plates': plates})

@app.route('/api/stats', methods=['GET'])
def get_stats():
    return jsonify(database.get_stats())

@app.route('/uploads/<filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

if __name__ == '__main__':
    database.init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)
