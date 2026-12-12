"""Offline LBPH face model training and recognition."""

from pathlib import Path

import cv2
import numpy as np


class OfflineFaceRecognizer:
    def __init__(self, dataset_dir: Path, confidence_threshold: float = 70.0) -> None:
        self.dataset_dir = dataset_dir
        self.confidence_threshold = confidence_threshold
        self.face_detector = cv2.CascadeClassifier(
            str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
        )
        self.model = None
        self.labels: dict[int, str] = {}
        self._train()

    def _train(self) -> None:
        face_module = getattr(cv2, "face", None)
        if face_module is None or not hasattr(face_module, "LBPHFaceRecognizer_create"):
            return

        samples, ids = [], []
        for label, person_dir in enumerate(sorted(self.dataset_dir.iterdir()) if self.dataset_dir.is_dir() else []):
            if not person_dir.is_dir():
                continue
            self.labels[label] = person_dir.name
            for image_path in sorted(person_dir.iterdir()):
                if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                    continue
                image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)
                if image is None:
                    continue
                faces = self.face_detector.detectMultiScale(
                    image, scaleFactor=1.1, minNeighbors=4, minSize=(40, 40)
                )
                if len(faces) == 0:
                    continue
                x, y, width, height = max(faces, key=lambda face: face[2] * face[3])
                samples.append(cv2.resize(image[y:y + height, x:x + width], (200, 200)))
                ids.append(label)
        if samples:
            self.model = face_module.LBPHFaceRecognizer_create()
            self.model.train(samples, np.array(ids, dtype="int32"))

    def recognize(self, frame):
        if self.face_detector.empty():
            return []
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_detector.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(60, 60)
        )
        results = []
        for x, y, width, height in faces:
            name, confidence = "Unknown", None
            if self.model is not None:
                roi = cv2.resize(gray[y:y + height, x:x + width], (200, 200))
                label, confidence = self.model.predict(roi)
                if confidence <= self.confidence_threshold:
                    name = self.labels.get(label, "Unknown")
            results.append((x, y, width, height, name, confidence))
        return results
