import os
import shutil
import threading
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from config import Config
from models import init_db, get_db
from services import face_detection, face_recognition, alert_system

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)
init_db(app)

# Load known faces in background thread for faster startup
def load_faces_background():
    face_recognition.load_known_faces()

thread = threading.Thread(target=load_faces_background, daemon=True)
thread.start()

UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
ALERT_FOLDER = app.config['ALERT_FOLDER']
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(ALERT_FOLDER, exist_ok=True)

print(f"Upload folder: {UPLOAD_FOLDER}")
print(f"Alert folder: {ALERT_FOLDER}")


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def login_required(view_func):
    def wrapped(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return view_func(*args, **kwargs)

    wrapped.__name__ = view_func.__name__
    return wrapped


@app.route('/')
def home():
    return render_template('home.html', active_page='home')


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()

        if not username or not email or not password:
            flash('Please complete all signup fields.', 'error')
            return render_template('signup.html', active_page='signup')

        users = get_db().users

        if users.find_one({'email': email}):
            flash('A user with that email already exists.', 'error')
            return render_template('signup.html', active_page='signup')

        users.insert_one({
            'username': username,
            'email': email,
            'password': generate_password_hash(password),
            'created_at': datetime.utcnow()
        })

        flash('Signup successful. Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html', active_page='signup')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()

        users = get_db().users
        user = users.find_one({'email': email})

        if user and check_password_hash(user['password'], password):
            session['user'] = {'username': user['username'], 'email': user['email']}
            return redirect(url_for('dashboard'))

        flash('Invalid email or password.', 'error')

    return render_template('login.html', active_page='login')


@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))


@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    preview_url = None

    if request.method == 'POST':
        upload_file = request.files.get('image')

        if upload_file and allowed_file(upload_file.filename):
            filename = secure_filename(upload_file.filename)
            timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
            filename = f"upload_{timestamp}_{filename}"

            destination = os.path.join(UPLOAD_FOLDER, filename)
            upload_file.save(destination)

            session['uploaded_image'] = filename
            preview_url = url_for('static', filename=f'uploads/{filename}')

            flash('Image uploaded successfully. Ready to process.', 'success')
        else:
            flash('Upload a valid image file (png, jpg, jpeg).', 'error')

    elif 'uploaded_image' in session:
        preview_url = url_for('static', filename=f"uploads/{session['uploaded_image']}")

    return render_template('upload.html', active_page='upload', preview_url=preview_url)


@app.route('/process', methods=['GET', 'POST'])
@login_required
def process():
    result = {}
    preview_url = None

    if 'uploaded_image' in session:
        preview_url = url_for('static', filename=f"uploads/{session['uploaded_image']}")

    if request.method == 'POST':
        filename = session.get('uploaded_image')

        if not filename:
            flash('No image available. Please upload an image first.', 'error')
            return redirect(url_for('upload'))

        image_path = os.path.join(UPLOAD_FOLDER, filename)
        face_image_path = os.path.join(UPLOAD_FOLDER, f'face_{filename}')
        face_crop_path = os.path.join(UPLOAD_FOLDER, f'face_crop_{filename}')

        faces = face_detection.detect_faces(image_path, face_image_path, face_crop_path)

        result['face_image'] = url_for('static', filename=f'uploads/face_{filename}') if faces else None
        result['mask_result'] = 'No face detected'
        result['recognition'] = 'N/A'
        result['access_status'] = 'Denied'

        print(f"\n[PROCESS IMAGE]")
        print(f"  Uploaded: {filename}")
        print(f"  Faces detected: {len(faces) if faces else 0}")
        print(f"  Face crop path: {face_crop_path}")

        if not faces:
            result['mask_result'] = 'No face detected'
            log_record = alert_system.log_visit('Unknown', 'Denied', image_path, face_image_path)
            result['alert_id'] = str(log_record)

        else:
            mask_label = "No Mask"
            print(f"  Mask detection (bypassed): {mask_label}")
            result['mask_result'] = mask_label

            recognition_input = face_crop_path if os.path.exists(face_crop_path) else image_path
            print(f"  Recognition input: {recognition_input}")

            print(f"  Starting face recognition...")
            name = face_recognition.recognize_face(recognition_input)
            print(f"  Recognition result: {name}")

            if name:
                result['recognition'] = name
                result['access_status'] = 'Granted'
                print(f"  ✓ ACCESS GRANTED for {name}")
            else:
                result['recognition'] = 'Unknown'
                result['access_status'] = 'Denied'
                print(f"  ✗ ACCESS DENIED - Unknown person")

            alert_system.log_visit(name or 'Unknown', result['access_status'], image_path, face_image_path)

        result['processed_at'] = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')

    return render_template('process.html', active_page='process', preview_url=preview_url, result=result)


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', active_page='dashboard')


@app.route('/alerts')
@login_required
def alerts():
    return render_template('alerts.html', active_page='alerts')


@app.route('/get-logs')
@login_required
def get_logs():
    try:
        visitors = get_db().visitors
        records = list(visitors.find().sort('time', -1).limit(100))

        for record in records:
            record['_id'] = str(record['_id'])
            record['image_url'] = None

            if 'image_filename' in record and record['image_filename']:
                filename = record['image_filename']
                full_path = os.path.join(ALERT_FOLDER, filename)

                if os.path.exists(full_path):
                    record['image_url'] = url_for('static', filename=f'alerts/{filename}')

        return jsonify(records)

    except Exception as e:
        print(f"Database error: {e}")
        return jsonify([])


if __name__ == '__main__':
    app.run(debug=True)