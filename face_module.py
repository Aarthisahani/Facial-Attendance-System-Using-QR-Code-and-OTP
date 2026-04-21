import cv2
import numpy as np
import base64
import os
import json

class FaceModule:
    def __init__(self):
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()
        self.trainer_path = 'data/trainer/trainer.yml'
        self.labels_path = 'data/trainer/labels.json'
        self.faces_path = 'data/faces'
        self.user_labels = self._load_labels()
        self._model_loaded = False
        if os.path.exists(self.trainer_path):
            try:
                self.recognizer.read(self.trainer_path)
                self._model_loaded = True
            except:
                pass

    def _load_labels(self):
        if os.path.exists(self.labels_path):
            with open(self.labels_path) as f:
                return json.load(f)
        return {}

    def _save_labels(self):
        os.makedirs(os.path.dirname(self.labels_path), exist_ok=True)
        with open(self.labels_path, 'w') as f:
            json.dump(self.user_labels, f)

    def b64_to_cv2(self, b64_str):
        if ',' in b64_str:
            b64_str = b64_str.split(',')[1]
        data = base64.b64decode(b64_str)
        arr = np.frombuffer(data, dtype=np.uint8)
        return cv2.imdecode(arr, cv2.IMREAD_COLOR)

    def detect_faces(self, img):
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60))
        return gray, faces

    def save_face_images(self, user_id, images_b64):
        user_dir = os.path.join(self.faces_path, user_id)
        os.makedirs(user_dir, exist_ok=True)
        saved = 0
        for i, b64 in enumerate(images_b64):
            img = self.b64_to_cv2(b64)
            if img is None:
                continue
            gray, faces = self.detect_faces(img)
            if len(faces) == 0:
                continue
            x, y, w, h = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)[0]
            roi = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
            cv2.imwrite(os.path.join(user_dir, f'face_{i:03d}.jpg'), roi)
            saved += 1

        if saved < 5:
            return {'success': False, 'message': f'Only {saved} valid face(s) detected (need ≥5).'}

        if user_id not in self.user_labels:
            self.user_labels[user_id] = len(self.user_labels) + 1
            self._save_labels()

        return {'success': True, 'count': saved}

    def train_recognizer(self):
        faces, labels = [], []
        for uid, lbl in self.user_labels.items():
            d = os.path.join(self.faces_path, uid)
            if not os.path.exists(d):
                continue
            for f in os.listdir(d):
                img = cv2.imread(os.path.join(d, f), cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    faces.append(cv2.resize(img, (200, 200)))
                    labels.append(lbl)
        if not faces:
            return False
        self.recognizer.train(faces, np.array(labels))
        os.makedirs(os.path.dirname(self.trainer_path), exist_ok=True)
        self.recognizer.save(self.trainer_path)
        self._model_loaded = True
        return True

    def verify_face(self, user_id, b64_img):
        if not self._model_loaded:
            return {'success': False, 'message': 'Face model not trained yet.'}
        img = self.b64_to_cv2(b64_img)
        if img is None:
            return {'success': False, 'message': 'Invalid image data'}
        gray, faces = self.detect_faces(img)
        if len(faces) == 0:
            return {'success': False, 'message': 'No face detected.'}
        x, y, w, h = sorted(faces, key=lambda f: f[2]*f[3], reverse=True)[0]
        roi = cv2.resize(gray[y:y+h, x:x+w], (200, 200))
        expected = self.user_labels.get(user_id)
        if expected is None:
            return {'success': False, 'message': 'User face data not enrolled.'}
        pred_label, dist = self.recognizer.predict(roi)
        confidence = max(0, round(100 - dist, 1))
        if pred_label == expected and dist < 75:
            return {'success': True, 'confidence': confidence, 'message': f'Face verified ✓ ({confidence}% match)'}
        return {'success': False, 'confidence': confidence, 'message': 'Face mismatch!'}

    def get_face_preview(self, b64_img):
        img = self.b64_to_cv2(b64_img)
        if img is None:
            return None, False
        gray, faces = self.detect_faces(img)
        detected = len(faces) > 0
        for (x, y, w, h) in faces:
            cv2.rectangle(img, (x, y), (x+w, y+h), (0, 255, 100), 2)
        _, buf = cv2.imencode('.jpg', img, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        b64 = 'data:image/jpeg;base64,' + base64.b64encode(buf).decode()
        return b64, detected