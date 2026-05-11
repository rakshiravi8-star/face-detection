import os
import cv2
import numpy as np
from pathlib import Path
from config import Config

# Global variables for pre-trained recognizer
recognizer = cv2.face.LBPHFaceRecognizer_create()
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
DATASET_PATH = Path(Config.DATASET_PATH)
RESIZE_DIM = (256, 256)  # Resize for faster processing
TOLERANCE = 80  # LBPH distance threshold (lower is better match)
label_to_name = {}  # Map labels to names


def parse_person_name_from_path(dataset_path: Path) -> str:
    """Extract person name from file path."""
    parent = dataset_path.parent.name
    if parent and parent.lower() not in {'aligned images', 'images&landmarks', 'dataset', ''}:
        return parent

    stem = dataset_path.stem
    parts = stem.split('_')
    if len(parts) > 1 and parts[-1].isdigit():
        return '_'.join(parts[:-1])

    return stem


def load_known_faces():
    """Load and train recognizer with known faces at startup."""
    global recognizer, label_to_name

    if not DATASET_PATH.exists():
        print(f"✗ Dataset path does not exist: {DATASET_PATH}")
        return

    dataset_folder = DATASET_PATH / 'aligned images'
    if dataset_folder.exists():
        db_path = dataset_folder
    else:
        db_path = DATASET_PATH

    print(f"[LOADING DATASET] from {db_path}")

    faces = []
    labels = []
    label_dict = {}
    current_label = 0

    for file_path in db_path.glob('*.jpg'):
        try:
            # Load image
            image = cv2.imread(str(file_path))
            if image is None:
                continue

            # Resize for faster processing
            image = cv2.resize(image, RESIZE_DIM)

            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # Detect faces
            detected_faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))

            if len(detected_faces) == 0:
                print(f"  ⚠ No face detected in {file_path.name}")
                continue

            # Use first face
            (x, y, w, h) = detected_faces[0]
            face_roi = gray[y:y+h, x:x+w]

            # Get name and assign label
            name = parse_person_name_from_path(file_path)
            if name not in label_dict:
                label_dict[name] = current_label
                current_label += 1

            label = label_dict[name]
            faces.append(face_roi)
            labels.append(label)

            print(f"  ✓ Loaded: {name} ({file_path.name}) - label {label}")

        except Exception as e:
            print(f"  ✗ Error loading {file_path.name}: {e}")

    if len(faces) > 0:
        recognizer.train(faces, np.array(labels))
        label_to_name = {v: k for k, v in label_dict.items()}  # Reverse mapping
        print(f"[DATASET LOADED] Trained on {len(faces)} faces from {len(label_dict)} people")
        print(f"  People: {list(label_dict.keys())}")
    else:
        print("✗ No faces loaded for training")


def recognize_face(image_path):
    """Recognize face using trained LBPH recognizer."""
    try:
        print(f"\n[FACE RECOGNITION]")
        print(f"  Input image: {os.path.basename(image_path)}")

        # Load and preprocess input image
        image = cv2.imread(image_path)
        if image is None:
            print("  ✗ Failed to load image")
            return None

        # Resize for faster processing
        image = cv2.resize(image, RESIZE_DIM)

        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Detect faces
        faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))

        if len(faces) == 0:
            print("  ✗ No face detected in input image")
            return None

        print(f"  ✓ Detected {len(faces)} face(s)")

        # Use first face for recognition
        (x, y, w, h) = faces[0]
        face_roi = gray[y:y+h, x:x+w]

        # Predict
        label, confidence = recognizer.predict(face_roi)

        print(f"  [RESULT]")
        print(f"    Predicted label: {label}")
        print(f"    Confidence: {confidence:.2f} (lower is better)")

        # For LBPH, lower confidence means better match
        if confidence < TOLERANCE and label in label_to_name:
            name = label_to_name[label]
            print(f"  ✅ RECOGNIZED: {name} (confidence {confidence:.2f} < {TOLERANCE})")
            return name
        else:
            print(f"  ❌ NOT RECOGNIZED (confidence {confidence:.2f} > {TOLERANCE} or unknown label)")
            return None

    except Exception as e:
        print(f"  ✗ Recognition error: {e}")
        import traceback
        traceback.print_exc()
        return None
