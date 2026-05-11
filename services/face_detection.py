import cv2
import os

cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
if not os.path.exists(cascade_path):
    print(f"Warning: Haar cascade file not found at {cascade_path}")
face_cascade = cv2.CascadeClassifier(cascade_path)


def detect_faces(image_path, output_path, face_crop_path=None):
    image = cv2.imread(image_path)
    if image is None:
        print(f"Could not read image: {image_path}")
        return []

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
    print(f"Detected {len(faces)} faces in {image_path}")

    if len(faces) == 0:
        cv2.imwrite(output_path, image)
        return []

    # Draw rectangles on all detected faces
    for (x, y, w, h) in faces:
        cv2.rectangle(image, (x, y), (x + w, y + h), (40, 180, 99), 2)

    cv2.imwrite(output_path, image)

    # Save a cropped face image for recognition using the first detected face
    if face_crop_path:
        x, y, w, h = faces[0]
        pad = int(min(w, h) * 0.25)
        x1 = max(0, x - pad)
        y1 = max(0, y - pad)
        x2 = min(image.shape[1], x + w + pad)
        y2 = min(image.shape[0], y + h + pad)
        face_crop = image[y1:y2, x1:x2]
        if face_crop.size > 0:
            cv2.imwrite(face_crop_path, face_crop)
            print(f"Saved cropped face for recognition: {face_crop_path}")

    return faces.tolist()