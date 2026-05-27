import cv2
import time
import numpy as np
import imutils
import os
import pickle
import logging
import mysql.connector
from mtcnn import MTCNN
#from keras_facenet import FaceNet
# ---------- FORCE CPU (fix cudart64 error) ----------
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
import tensorflow as tf

# ---------- DATABASE ----------
mydb = mysql.connector.connect(
    host="localhost",
    user="root",
    passwd="",
    database="face_ticket",
    charset="utf8"
)

# ===================================================
class VideoCamera:
    def __init__(self):
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # ---------- STATES ----------
        self.prev_eye_y = None
        self.prev_eyes_open = True
        self.blink_count = 0
        self.blink_done = False
        self.face_verified = False
        self.last_blink_time = 0
        self.last_fake_time = 0
        self.id_written = False
        self.hallticket_confirmed = False
        self.confirm_time = None
        self.process_done = False

        # ---------- MODELS ----------
        self.mtcnn = MTCNN()

        try:
            
            self.recognizer = cv2.face.LBPHFaceRecognizer_create()
            self.recognizer.read("trainer/trainer.yml")

            # Face detector (for liveness)
            proto = "face_detector/deploy.prototxt"
            model = "face_detector/res10_300x300_ssd_iter_140000.caffemodel"
            self.detector_net = cv2.dnn.readNetFromCaffe(proto, model)

            # Liveness CNN
            self.liveness_model = tf.keras.models.load_model("liveness.model")
            with open("label_encoder.pickle", "rb") as f:
                self.le = pickle.load(f)

            print("[INFO] Models loaded successfully")

        except Exception as e:
            logging.exception("Model load failed")
            raise RuntimeError(e)

    def __del__(self):
        self.cap.release()

    # -------------------------------------------------
    # Eye blink detection (MTCNN landmarks)
    # -------------------------------------------------
    def eyes_open(self, kp, threshold=3):
        curr_y = kp['left_eye'][1]

        if self.prev_eye_y is None:
            self.prev_eye_y = curr_y
            return True

        diff = abs(curr_y - self.prev_eye_y)
        self.prev_eye_y = curr_y

        return diff < threshold  # False = eye closed

    # -------------------------------------------------
    # CNN Liveness
    # -------------------------------------------------
    def detect_liveness_only(self, frame):
        frame = imutils.resize(frame, width=600)
        h, w = frame.shape[:2]

        blob = cv2.dnn.blobFromImage(
            cv2.resize(frame, (300, 300)),
            1.0, (300, 300),
            (104.0, 177.0, 123.0)
        )

        self.detector_net.setInput(blob)
        detections = self.detector_net.forward()

        for i in range(detections.shape[2]):
            conf = detections[0, 0, i, 2]
            if conf < 0.8:
                continue

            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            x1, y1, x2, y2 = box.astype(int)

            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)

            face = frame[y1:y2, x1:x2]
            if face.size == 0:
                continue

            face = cv2.resize(face, (32, 32))
            face = face.astype("float32") / 255.0
            face = np.expand_dims(face, axis=0)

            preds = self.liveness_model.predict(face, verbose=0)[0]
            label = self.le.classes_[np.argmax(preds)]

            return label == "real"

        return False

    #FaceNet
    def load_user_embeddings(self, user_id):
        cur = self.db.cursor()
        cur.execute("SELECT vface FROM fe_face WHERE vid=%s", (user_id,))
        rows = cur.fetchall()

        embeddings = []

        for row in rows:
            filename = row[0]  # e.g., User.1.2.jpg
            path = os.path.join("dataset", f"user{user_id}", filename)
            if os.path.exists(path):
                img = cv2.imread(path)
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                img = cv2.resize(img, (160,160))
                img = img.astype("float32") / 255.0
                emb = self.embedder.embeddings([img])[0]
                embeddings.append(emb)
            else:
                print(f"WARNING: {path} not found!")

        return embeddings
    def face_match(self, user_id):
        # ------------------ FACE MATCH ------------------
        if getattr(self, 'face_captured', False) and getattr(self, 'blink_verified', False) \
                and (time.time() - self.capture_time) >= 3 and not getattr(self, 'comparison_shown', False):

            cur = self.db.cursor()
            cur.execute("SELECT fimg FROM fe_register WHERE id=%s", (self.user_id,))
            row = cur.fetchone()
            db_face_path = f"dataset/user{self.user_id}/{row[0]}" if row else None

            if db_face_path and os.path.exists(db_face_path):
                db_img = cv2.imread(db_face_path)
                db_img = cv2.cvtColor(db_img, cv2.COLOR_BGR2RGB)
                db_img_resized = cv2.resize(db_img, (160, 160)).astype("float32") / 255.0
                emb_live = self.embedder.embeddings([self.captured_face])[0]
                emb_db = self.embedder.embeddings([db_img_resized])[0]
                distance = np.linalg.norm(emb_live - emb_db)
            else:
                distance = 1.0
        
    # -------------------------------------------------
    def recognize_lbph(self, gray, x, y, w, h):
        roi = gray[y:y+h, x:x+w]
        label_id, confidence = self.recognizer.predict(roi)

        cursor = mydb.cursor()
        cursor.execute("SELECT name FROM fe_register WHERE id=%s", (label_id,))
        row = cursor.fetchone()

        name = row[0] if row else "Unknown"
        print(name)
        print(confidence)

        if confidence < 70:
            if not self.id_written:
                with open("static/cam1.txt", "w") as f:
                    f.write(str(label_id))
                self.id_written = True

            return True, name, round(100 - confidence)

        return False, "Unknown", round(100 - confidence)

    # -------------------------------------------------
    def get_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            return None

        display = frame.copy()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        faces = self.mtcnn.detect_faces(rgb)

        if len(faces) == 1:
            face = faces[0]
            x, y, w, h = face['box']
            kp = face['keypoints']

            # ---------- Spider Lines ----------
            pts = [
                kp['left_eye'], kp['right_eye'],
                kp['nose'], kp['mouth_left'], kp['mouth_right']
            ]

            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    cv2.line(display, pts[i], pts[j], (0, 255, 255), 2)
            for p in pts:
                cv2.circle(display, p, 4, (0, 0, 255), -1)

            # ---------- Blink Logic ----------
            if not self.process_done:

                eyes_open_now = self.eyes_open(kp)

                if self.blink_count < 2 and self.prev_eyes_open and not eyes_open_now:
                    if time.time() - self.last_blink_time > 0.4:
                        self.blink_count += 1
                        self.last_blink_time = time.time()

                self.prev_eyes_open = eyes_open_now

                cv2.putText(display, f"Blinks: {self.blink_count}/2",
                            (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                            (255, 255, 0), 2)
            '''eyes_open_now = self.eyes_open(kp)
            if self.blink_count < 2 and self.prev_eyes_open and not eyes_open_now:
                if self.prev_eyes_open and not eyes_open_now:
                    if time.time() - self.last_blink_time > 0.4:
                        self.blink_count += 1
                        self.last_blink_time = time.time()

            self.prev_eyes_open = eyes_open_now

            if self.blink_count >= 2:
                self.blink_done = True

            cv2.putText(
                display, f"Blinks: {self.blink_count}/2",
                (x, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                (255, 255, 0), 2
            )'''

            # ---------- LIVENESS + MATCH ----------
            if self.blink_count >= 2 and not self.process_done:

                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                matched, name, _ = self.recognize_lbph(gray, x, y, w, h)

                if matched:
                    cv2.rectangle(display, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(display, "HALLTICKET CONFIRMED",
                                (100, 200),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                1, (0, 255, 0), 3)

                    self.process_done = True

                else:
                    cv2.rectangle(display, (x, y), (x+w, y+h), (0, 0, 255), 2)
                    cv2.putText(display, "Face Not Matched",
                                (100, 200),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                1, (0, 0, 255), 3)

                    # Reset blink if not matched
                    self.blink_count = 0
            '''if self.blink_done and not self.face_verified:
                if self.detect_liveness_only(frame):
                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                    matched, name, _ = self.recognize_lbph(gray, x, y, w, h)

                    color = (0, 255, 0) if matched else (0, 0, 255)
                    cv2.rectangle(display, (x, y), (x+w, y+h), color, 2)
                    cv2.putText(display, name, (x, y - 30),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

                    self.face_verified = matched
                else:
                    if time.time() - self.last_fake_time > 2:
                        self.last_fake_time = time.time()
                        cv2.putText(display, "FAKE FACE",
                                    (20, 80),
                                    cv2.FONT_HERSHEY_SIMPLEX,
                                    1, (0, 0, 255), 3)'''

        _, jpeg = cv2.imencode(".jpg", display)
        return jpeg.tobytes()
