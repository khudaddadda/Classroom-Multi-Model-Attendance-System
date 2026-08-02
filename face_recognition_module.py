import cv2
import numpy as np
import os
import tempfile
import time
import threading
import queue
from deepface import DeepFace
import config

# Load model once
model = DeepFace.build_model("VGG-Face")
from config import (
    DEEPFACE_MODEL, DEEPFACE_DETECTOR, FACE_MATCH_THRESHOLD,
    RECOGNITION_BUFFER_SIZE, MIN_CONFIRMATIONS, CHECK_INTERVAL
)


class FaceRecognitionModule:
    """Face recognition handler using DeepFace - High Accuracy Version"""

    def __init__(self):
        self.model_name = DEEPFACE_MODEL
        self.detector_backend = DEEPFACE_DETECTOR
        self.threshold = FACE_MATCH_THRESHOLD
        #self.url=

        # Lightweight Haar face detector used ONLY to locate the face box on every
        # frame so the green box tracks the face smoothly. Recognition (who it is)
        # still uses the accurate DeepFace/mtcnn pipeline on its own schedule.
        try:
            cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
            self._face_cascade = cv2.CascadeClassifier(cascade_path)
            if self._face_cascade.empty():
                self._face_cascade = None
        except Exception as e:
            print(f"Could not load Haar cascade for tracking: {e}")
            self._face_cascade = None

    def preprocess_face(self, image):
        """Improve image quality before recognition"""
        try:
            if image is None:
                return None
            
            img = image.copy()
            
            # Histogram equalization for better lighting
            if len(img.shape) == 3:
                try:
                    ycrcb = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
                    ycrcb[:, :, 0] = cv2.equalizeHist(ycrcb[:, :, 0])
                    img = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
                except:
                    pass
            
            # Slight blur to reduce noise
            img = cv2.GaussianBlur(img, (3, 3), 0)
            
            return img
        except Exception as e:
            print(f"Preprocess warning: {e}")
            return image

    def capture_face(self, save_path=None):
        """Capture face from webcam and save ONLY the cropped face"""
        cap = config.open_camera()  # FIXED: Changed from 1 to 0
        
        if not cap.isOpened():
            print("Cannot open camera")
            return None

        print("Camera opened. Press SPACE to capture or ESC to cancel")
        captured_face = None

        while True:
            ret, frame = cap.read()
            if not ret:
                break
            # adding 
            #frame = cv2.flip(frame, 1)
            original_frame = frame.copy()
            processed_frame = self.preprocess_face(frame)

            # Draw instructions
            cv2.putText(processed_frame, "Press SPACE to capture, ESC to cancel", 
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            # Try to detect face
            try:
                face_objs = DeepFace.extract_faces(
                    processed_frame,
                    detector_backend=self.detector_backend,
                    enforce_detection=True
                )

                if face_objs and len(face_objs) > 0:
                    for face_obj in face_objs:
                        facial_area = face_obj['facial_area']
                        x, y, w, h = facial_area['x'], facial_area['y'], facial_area['w'], facial_area['h']
                        
                        # Draw rectangle
                        cv2.rectangle(processed_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                        cv2.putText(processed_frame, "Face Detected", (x, y-10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                        
                        # Crop the face only
                        captured_face = frame[y:y+h, x:x+w].copy()
                else:
                    cv2.putText(processed_frame, "No Face Detected", (10, 60), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            except:
                pass

            cv2.imshow('Capture Face', processed_frame)

            key = cv2.waitKey(1) & 0xFF

            if key == 32:  # SPACE key
                if captured_face is not None:
                    print("Face captured!")
                    
                    # Save ONLY the cropped face
                    if save_path:
                        os.makedirs(os.path.dirname(save_path), exist_ok=True)
                        cv2.imwrite(save_path, captured_face)
                        print(f"Cropped face saved to: {save_path}")
                    break
                else:
                    print("No face detected! Please look at camera.")
            elif key == 27:  # ESC key
                print("Capture cancelled")
                break

        cap.release()
        cv2.destroyAllWindows()

        return captured_face

    def generate_embedding(self, image, detector_backend=None, enforce_detection=True):
        """Generate face embedding from image.

        detector_backend / enforce_detection can be overridden so the live
        marking loop can use a faster detector. Numpy frames are passed straight
        to DeepFace (no temporary file on disk), which removes a slow read/write
        round-trip on every single check.
        """
        detector = detector_backend or self.detector_backend
        try:
            # If image is a file path
            if isinstance(image, str):
                embedding_objs = DeepFace.represent(
                    img_path=image,
                    model_name=self.model_name,
                    detector_backend=detector,
                    enforce_detection=enforce_detection
                )
            else:
                # Numpy frame: preprocess once and hand the array directly to
                # DeepFace instead of writing a temp .jpg and reading it back.
                processed_image = self.preprocess_face(image)
                embedding_objs = DeepFace.represent(
                    img_path=processed_image,
                    model_name=self.model_name,
                    detector_backend=detector,
                    enforce_detection=enforce_detection
                )

            if embedding_objs and len(embedding_objs) > 0:
                embedding = embedding_objs[0]['embedding']
                return embedding
            else:
                return None

        except Exception as e:
            # With enforce_detection=False this rarely fires; a "no face" frame
            # simply returns None so the loop keeps moving.
            print(f"Error generating embedding: {e}")
            return None
    def extract_face(self, frame):
        try:
            import tempfile
            import os
            import cv2
            from deepface import DeepFace

            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                temp_path = tmp.name

            cv2.imwrite(temp_path, frame)

            faces = DeepFace.extract_faces(
                img_path=temp_path,
                detector_backend="mtcnn",
                enforce_detection=False
            )

            os.remove(temp_path)

            if not faces:
                return None

            # Choose the largest detected face
            best_face = None
            best_area = 0

            for face_obj in faces:
                facial_area = face_obj.get("facial_area", {})
                w = facial_area.get("w", 0)
                h = facial_area.get("h", 0)
                area = w * h

                if area > best_area:
                    best_area = area
                    best_face = face_obj

            if best_face is None:
                return None

            extracted_face = best_face["face"]

            # DeepFace returns normalized float image sometimes; convert to uint8
            if extracted_face is not None:
                if extracted_face.max() <= 1.0:
                    extracted_face = (extracted_face * 255).astype("uint8")
                else:
                    extracted_face = extracted_face.astype("uint8")

            return extracted_face

        except Exception as e:
            print("extract_face error:", e)
            return None

    def compare_embeddings(self, embedding1, embedding2):
        try:
            emb1 = np.array(embedding1, dtype=np.float64)
            emb2 = np.array(embedding2, dtype=np.float64)
            
            emb1 = emb1 / (np.linalg.norm(emb1) + 1e-8)
            emb2 = emb2 / (np.linalg.norm(emb2) + 1e-8)
            
            cosine_sim = np.dot(emb1, emb2)
            cosine_dist = 1 - cosine_sim
            
            # Use threshold from config
            threshold = self.threshold
            
            is_match = cosine_dist < threshold
            
            return is_match, cosine_dist
        except Exception as e:
            print(f"Error: {e}")
            return False, 1.0
        
    def capture_multiple_faces(self, num_samples=5, save_dir=None):
        import cv2
        import numpy as np
        import time
        import os

        embeddings = []
        saved_image_paths = []

        cap = config.open_camera()

        if not cap.isOpened():
            print("[ERROR] Cannot open camera")
            return None, [], []

        if save_dir:
            os.makedirs(save_dir, exist_ok=True)

        print("[INFO] Camera opened. Press SPACE to capture each sample, ESC to cancel.")

        while len(embeddings) < num_samples:
            ret, frame = cap.read()
            if not ret:
                continue

            #frame = cv2.flip(frame, 1)
            display = frame.copy()

            face_region = self.extract_face(frame)
            rgb_face_to_save = None

            if face_region is not None:
                try:
                    h, w = face_region.shape[:2]

                    center_y, center_x = frame.shape[0] // 2, frame.shape[1] // 2

                    y1 = max(center_y - h // 2, 0)
                    y2 = min(y1 + h, frame.shape[0])

                    x1 = max(center_x - w // 2, 0)
                    x2 = min(x1 + w, frame.shape[1])

                    rgb_face_to_save = frame[y1:y2, x1:x2].copy()

                except Exception as e:
                    print("RGB save crop error:", e)
                    rgb_face_to_save = frame.copy()

            msg = f"Samples: {len(embeddings)}/{num_samples}"
            cv2.putText(display, msg, (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            if face_region is not None:
                cv2.putText(
                    display,
                    "Face detected - Press SPACE",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )
            else:
                cv2.putText(
                    display,
                    "No face detected",
                    (20, 70),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2
                )

            cv2.imshow("Capture Multiple Faces", display)
            key = cv2.waitKey(1) & 0xFF

            if key == 27:
                break

            if key == 32:
                if face_region is not None:
                    emb = self.generate_embedding(face_region)

                    if emb is not None:
                        embeddings.append(emb)
                        sample_number = len(embeddings)

                        if save_dir:
                            image_path = os.path.join(save_dir, f"sample_{sample_number}.jpg")
                            if rgb_face_to_save is not None:
                                cv2.imwrite(image_path, rgb_face_to_save)
                            else:
                                cv2.imwrite(image_path, frame)
                            saved_image_paths.append(image_path)
                            print(f"[INFO] Saved face image: {image_path}")

                        print(f"[INFO] Captured sample {sample_number}/{num_samples}")
                        time.sleep(0.5)

        cap.release()
        cv2.destroyAllWindows()

        if not embeddings:
            return None, [], []

        avg_embedding = np.mean(np.array(embeddings), axis=0).tolist()
        return avg_embedding, embeddings, saved_image_paths
    
    def _resize_for_detection(self, frame, max_width=None):
        """Return a down-scaled copy of the frame for faster face detection.

        Detection time grows with pixel count, so shrinking wide frames to
        max_width (keeping aspect ratio) speeds up every check a lot. Frames that
        are already small are returned unchanged.
        """
        try:
            import config
            if max_width is None:
                max_width = getattr(config, "RECOGNITION_MAX_WIDTH", 640)
            h, w = frame.shape[:2]
            if w <= max_width:
                return frame
            scale = max_width / float(w)
            new_size = (max_width, int(h * scale))
            return cv2.resize(frame, new_size, interpolation=cv2.INTER_AREA)
        except Exception:
            return frame

    def detect_face_boxes(self, frame, max_width=None):
        """Fast face-box detection (Haar) for live tracking.

        Returns a list of (x, y, w, h) in the coordinates of the given frame.
        This is cheap enough to run on every frame so the green box follows the
        face. It only finds where faces are, not who they are.
        """
        try:
            if self._face_cascade is None:
                return []
            import config
            if max_width is None:
                max_width = getattr(config, "RECOGNITION_MAX_WIDTH", 800)

            h, w = frame.shape[:2]
            small = frame
            scale = 1.0
            if w > max_width:
                scale = max_width / float(w)
                small = cv2.resize(frame, (max_width, int(h * scale)), interpolation=cv2.INTER_AREA)

            gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            faces = self._face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(40, 40)
            )

            inv = (1.0 / scale) if scale else 1.0
            return [
                (int(x * inv), int(y * inv), int(fw * inv), int(fh * inv))
                for (x, y, fw, fh) in faces
            ]
        except Exception as e:
            print(f"detect_face_boxes error: {e}")
            return []

    def detect_primary_face(self, frame, detector_backend=None, enforce_detection=False):
        """Return (embedding, (x, y, w, h)) for the most prominent face.

        Returns (None, None) when no real face is found. Some detectors hand back
        the whole frame as a "face" when nothing is detected, so a box that
        covers almost the entire frame is treated as no face.
        """
        detector = detector_backend or self.detector_backend
        try:
            processed = self.preprocess_face(frame)
            objs = DeepFace.represent(
                img_path=processed,
                model_name=self.model_name,
                detector_backend=detector,
                enforce_detection=enforce_detection
            )
            if not objs:
                return None, None

            fh, fw = processed.shape[:2]

            def _area(o):
                a = o.get("facial_area", {}) or {}
                return a.get("w", 0) * a.get("h", 0)

            best = max(objs, key=_area)
            fa = best.get("facial_area", {}) or {}
            x, y, w, h = fa.get("x", 0), fa.get("y", 0), fa.get("w", 0), fa.get("h", 0)

            # No genuine face: zero size, or a box covering nearly the whole frame.
            if w <= 0 or h <= 0 or (w >= fw * 0.97 and h >= fh * 0.97):
                return None, None

            return best.get("embedding"), (int(x), int(y), int(w), int(h))
        except Exception as e:
            print(f"detect_primary_face error: {e}")
            return None, None

    def find_matching_face(self, test_embedding, database_students):
        """Fixed: supports both single embedding and multiple embeddings"""
        
        best_match = None
        best_distance = float('inf')

        for student_id, student_data in database_students.items():

            # ✅ Handle BOTH cases
            if isinstance(student_data, dict):
                embeddings_list = student_data.get('embeddings', [])
            else:
                # 👉 If it's a single embedding (list), wrap it
                embeddings_list = [student_data]

            for stored_embedding in embeddings_list:
                is_match, distance = self.compare_embeddings(test_embedding, stored_embedding)

                if is_match and distance < best_distance:
                    best_distance = distance
                    best_match = student_id

        if best_match:
            print(f"Match found: {best_match} (distance: {best_distance:.4f})")
        else:
            print("No matching face found")

        return best_match, best_distance
    #detect and mark attandance with stop
    def detect_and_mark_attendance_with_stop(self, database_students, mark_callback, stop_check=None, display_size=None):
        """
        Real-time attendance marking.

        The video is displayed smoothly on this (display) thread while a separate
        worker thread does the heavy face recognition on the most recent frame and
        drops the frames it cannot keep up with. This keeps playback fluid instead
        of freezing on every recognition check.

        display_size: optional (width, height) for the camera window.
        """
        import config

        cap = config.open_camera()
        if not cap.isOpened():
            print("ERROR: Cannot open camera.")
            return 0

        print("Attendance marking active. Press ESC to stop")
        print(f"Loaded {len(database_students)} students")

        window_name = 'Attendance Marking'
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        if display_size:
            try:
                cv2.resizeWindow(window_name, int(display_size[0]), int(display_size[1]))
            except Exception:
                pass

        # Pace playback to the video's own frame rate so it looks "originally
        # played". Live cameras usually report a sane fps too; fall back to ~30.
        fps = 0.0
        try:
            fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        except Exception:
            fps = 0.0
        frame_delay = int(1000 / fps) if fps and fps > 1 else 33
        frame_delay = max(1, min(frame_delay, 66))   # clamp to 15-1000 fps range

        buffer_size = config.RECOGNITION_BUFFER_SIZE
        min_confirmations = config.MIN_CONFIRMATIONS
        detector = config.RECOGNITION_DETECTOR
        print(f"Recognition tuning -> min_confirmations={min_confirmations}, buffer_size={buffer_size}")

        marked_students = set()

        # ---- Shared state between display thread and recognition worker ----
        lock = threading.Lock()
        shared = {
            "frame": None,      # latest frame for the worker to process
            "frame_id": 0,      # increments each new frame
            "label": None,      # recognised person's name (for the overlay)
            "center": None,     # (cx, cy) of that person in full-frame coords
            "result_time": 0.0, # time.time() of the last successful recognition
        }
        mark_queue = queue.Queue()      # worker -> display: ids confirmed present
        running = threading.Event()
        running.set()

        def recognition_worker():
            """Runs the heavy DeepFace recognition off the display thread."""
            local_buffer = {sid: [] for sid in database_students.keys()}
            queued = set()
            last_id = -1
            while running.is_set():
                with lock:
                    frame = shared["frame"]
                    fid = shared["frame_id"]
                if frame is None or fid == last_id:
                    time.sleep(0.005)   # nothing new yet
                    continue
                last_id = fid

                try:
                    small = self._resize_for_detection(frame)
                    oh, ow = frame.shape[:2]
                    sh, sw = small.shape[:2]
                    sx = ow / float(sw) if sw else 1.0
                    sy = oh / float(sh) if sh else 1.0

                    embedding, box_small = self.detect_primary_face(
                        small, detector_backend=detector, enforce_detection=False
                    )

                    match_id = None
                    if embedding:
                        match_id, _ = self.find_matching_face(embedding, database_students)

                    if match_id and box_small:
                        bx, by, bw, bh = box_small
                        cx = (bx + bw / 2.0) * sx
                        cy = (by + bh / 2.0) * sy
                        sdata = database_students.get(match_id, {}) or {}
                        with lock:
                            shared["label"] = sdata.get("name", str(match_id))
                            shared["center"] = (cx, cy)
                            shared["result_time"] = time.time()

                    # Temporal confirmation buffer (per recognition pass).
                    for sid in database_students.keys():
                        b = local_buffer[sid]
                        b.append(1 if sid == match_id else 0)
                        if len(b) > buffer_size:
                            b.pop(0)
                        if sum(b) >= min_confirmations and sid not in queued:
                            queued.add(sid)
                            mark_queue.put(sid)
                except Exception as e:
                    print(f"Recognition worker error: {e}")
                    time.sleep(0.01)

        worker = threading.Thread(target=recognition_worker, daemon=True)
        worker.start()

        overlay_ttl = 2.0       # seconds a name stays on screen after last match
        track_box = None
        track_coast = 0
        max_coast = 5

        try:
            while True:
                if stop_check and stop_check():
                    print("Stopped by user")
                    break

                ret, frame = cap.read()
                if not ret:
                    break   # end of video / camera lost

                # Clean copy for recognition + the saved attendance photo. We draw
                # overlays on `frame` only, so the worker never sees our drawings
                # and the video looks like the original (no preprocessing applied
                # to what is shown).
                original_frame = frame.copy()

                # Hand the newest frame to the worker (replaces any unprocessed one).
                with lock:
                    shared["frame"] = original_frame
                    shared["frame_id"] += 1
                    label = shared["label"]
                    center = shared["center"]
                    result_time = shared["result_time"]

                # Apply any confirmed marks (DB write stays on this thread).
                while not mark_queue.empty():
                    try:
                        sid = mark_queue.get_nowait()
                    except queue.Empty:
                        break
                    if sid not in marked_students:
                        try:
                            success = mark_callback(sid, original_frame)
                        except TypeError:
                            success = mark_callback(sid)
                        if success:
                            marked_students.add(sid)
                            print(f"Marked: {sid}")

                # Header text (drawn on the displayed frame).
                cv2.putText(frame, "Attendance - Press ESC to stop",
                            (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(frame, f"Marked: {len(marked_students)}",
                            (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                # ---- Per-frame box tracking (cheap) so the box follows the face ----
                name_is_fresh = label is not None and (time.time() - result_time) <= overlay_ttl
                if name_is_fresh:
                    boxes = self.detect_face_boxes(original_frame)
                    if boxes:
                        if center is not None:
                            lcx, lcy = center
                            chosen = min(
                                boxes,
                                key=lambda b: (b[0] + b[2] / 2.0 - lcx) ** 2 + (b[1] + b[3] / 2.0 - lcy) ** 2
                            )
                        else:
                            chosen = max(boxes, key=lambda b: b[2] * b[3])
                        track_box = chosen
                        track_coast = 0
                        cx, cy, cw, ch = chosen
                        with lock:
                            shared["center"] = (cx + cw / 2.0, cy + ch / 2.0)
                    else:
                        track_coast += 1

                    if track_box is not None and track_coast <= max_coast:
                        bx, by, bw, bh = track_box
                        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (0, 255, 0), 2)
                        label_y = by - 10 if by - 10 > 20 else by + bh + 22
                        cv2.rectangle(
                            frame,
                            (bx, label_y - 20),
                            (bx + max(bw, 120), label_y + 4),
                            (0, 255, 0), -1
                        )
                        cv2.putText(
                            frame, str(label), (bx + 4, label_y),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2
                        )
                else:
                    track_box = None

                cv2.imshow(window_name, frame)

                key = cv2.waitKey(frame_delay) & 0xFF
                if key == 27:
                    break
        finally:
            running.clear()
            worker.join(timeout=1.0)
            cap.release()
            cv2.destroyAllWindows()

        return len(marked_students)

    def detect_and_mark_attendance(self, database_students, mark_callback):
        """
        Detect faces and mark attendance with temporal smoothing
        database_students: dict with student_id as key and embeddings list as value
        mark_callback: function to call when face is recognized
        """
        cap = config.open_camera()  # FIXED: Changed from 1 to 0

        if not cap.isOpened():
            print("ERROR: Cannot open camera. Please check camera connection.")
            return 0

        print("Attendance marking active. Press ESC to stop")
        print(f"Loaded {len(database_students)} students for recognition")

        marked_students = set()
        frame_count = 0
        
        # Temporal smoothing buffer
        recognition_buffer = {}
        
        # Initialize buffer for all students
        for student_id in database_students.keys():
            recognition_buffer[student_id] = []

        # Read the latest tuning values so changes made in System Settings
        # take effect the next time recognition is started (no app restart).
        import config
        buffer_size = config.RECOGNITION_BUFFER_SIZE
        min_confirmations = config.MIN_CONFIRMATIONS
        print(f"Recognition tuning -> min_confirmations={min_confirmations}, buffer_size={buffer_size}")

        while True:
            ret, frame = cap.read()
            if not ret:
                print("ERROR: Failed to capture frame")
                break

            #frame = cv2.flip(frame, 1)
            original_frame = frame.copy()
            processed_frame = self.preprocess_face(frame)

            # Draw UI
            cv2.putText(processed_frame, "Attendance Marking Active - Press ESC to stop", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(processed_frame, f"Marked: {len(marked_students)} students", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

            frame_count += 1

            # Check face periodically
            if frame_count % CHECK_INTERVAL == 0:
                try:
                    embedding = self.generate_embedding(processed_frame)

                    if embedding:
                        match_id, distance = self.find_matching_face(embedding, database_students)

                        # Update buffer for all students
                        for student_id in database_students.keys():
                            is_match_this_frame = (match_id == student_id)
                            recognition_buffer[student_id].append(1 if is_match_this_frame else 0)
                            
                            # Keep only last N frames
                            if len(recognition_buffer[student_id]) > buffer_size:
                                recognition_buffer[student_id].pop(0)
                            
                            # Check for confirmation
                            confirmed_matches = sum(recognition_buffer[student_id])
                            
                            if confirmed_matches >= min_confirmations and student_id not in marked_students:
                                try:
                                    success = mark_callback(student_id, original_frame)
                                except TypeError:
                                    success = mark_callback(student_id)
                                if success:
                                    marked_students.add(student_id)
                                    print(f"Confirmed attendance for: {student_id}")
                                    
                                    # Show success on frame
                                    cv2.putText(processed_frame, f"Marked: {student_id}", 
                                               (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                                    cv2.imshow('Attendance Marking', processed_frame)
                                    cv2.waitKey(1000)

                except Exception as e:
                    print(f"Frame processing error: {e}")

            cv2.imshow('Attendance Marking', processed_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break

        cap.release()
        cv2.destroyAllWindows()

        print(f"Attendance marking completed. Total marked: {len(marked_students)}")
        return len(marked_students)


# Global face recognition instance
face_recognizer = FaceRecognitionModule()