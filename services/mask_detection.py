import os
import numpy as np
import cv2
from tensorflow.keras.models import load_model
from config import Config

model = None
model_path = Config.MASK_MODEL_PATH
if os.path.exists(model_path):
    try:
        model = load_model(model_path)
    except Exception:
        model = None


def preprocess_image(image_path):
    image = cv2.imread(image_path)
    if image is None:
        return None
    image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image = cv2.resize(image, (128, 128))
    image = image.astype('float32') / 255.0
    return np.expand_dims(image, axis=0)


def predict_mask(image_path):
    if model is not None:
        image = preprocess_image(image_path)
        if image is None:
            return 'Unknown'
        prediction = model.predict(image)
        label = 'Mask' if prediction[0][0] > 0.5 else 'No Mask'
        return label
    return 'No Mask'  # Fallback: assume no mask if model not available
