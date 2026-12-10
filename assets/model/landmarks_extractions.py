import os 
import csv
from unittest import result
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision 


#initialized hand landmark 
base_option = python.BaseOptions(model_asset_path=r"C:\Users\fanor\OneDrive\Desktop\REMOTION SHYTTTT\remotion\assets\model\mediapipe\hand_landmarker.task")

options = vision.HandLandmarkerOptions (
    base_options = base_option,
    running_mode= vision.RunningMode.IMAGE,
    num_hands=1,
    min_hand_detection_confidence=0.5
)
detector = vision.HandLandmarker.create_from_options (options)

def normalize_landmarks(landmarks, use_3d=True):
    if use_3d:
        coordinates = np.array([[lm.x, lm.y, lm.z] for lm in landmarks], dtype=np.float32)
    else:
        coordinates = np.array([[lm.x, lm.y] for lm in landmarks], dtype=np.float32)

    #Zero-centering 
    wrist = coordinates[0].copy()
    centered_coordinates = coordinates - wrist

    #Scale standardization 
    ref_bone_length = np.linalg.norm(centered_coordinates[9])

    if ref_bone_length > 1e-6:
        normalized_coordinates = centered_coordinates / ref_bone_length

    else:
        normalized_coordinates = centered_coordinates

    return normalized_coordinates.flatten().tolist()


dataset_path = r"C:\Users\fanor\OneDrive\Desktop\REMOTION SHYTTTT\remotion\dev\hand-opposition-dataset"
classes = sorted(os.listdir(dataset_path))

with open(r"C:\Users\fanor\OneDrive\Desktop\REMOTION SHYTTTT\remotion\assets\dataset\gestures_landmarks.csv", "w", newline="") as f:
    writer = csv.writer(f)

    for label_idx, class_name in enumerate(classes):
        class_path = os.path.join(dataset_path, class_name)
        if not os.path.isdir(class_path):
            continue

        for img_name in os.listdir(class_path):
            img_path = os.path.join(class_path, img_name)
            bgr_img = cv2.imread(img_path)
            if bgr_img is None:
                continue

            #convert bgr to rgb and wrap mediapipe image
            rgb_img = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_img)

            result = detector.detect(mp_image)

            #skip image where no hand was detected
            if result.hand_landmarks:
                features =  normalize_landmarks(result.hand_landmarks[0])
                writer.writerow([label_idx]+ features)




