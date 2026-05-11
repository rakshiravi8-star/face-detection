import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'change-this-secret-key')
    MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://127.0.0.1:27017')
    MONGO_DBNAME = os.environ.get('MONGO_DBNAME', 'smart_door')
    UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', str(BASE_DIR / 'static' / 'uploads'))
    ALERT_FOLDER = os.environ.get('ALERT_FOLDER', str(BASE_DIR / 'static' / 'alerts'))
    DATASET_PATH = os.environ.get('DATASET_PATH', r'C:\Users\Rakshi\Downloads\calfw (2)\calfw')
    MASK_MODEL_PATH = os.environ.get('MASK_MODEL_PATH', str(BASE_DIR / 'models' / 'mask_detector.h5'))
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
