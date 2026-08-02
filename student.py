import customtkinter as ctk
from tkinter import ttk
import threading
import json
import os
from PIL import Image

from config import COLORS, IMAGES_PATH, NUM_FACE_SAMPLES
from utils import show_toast, generate_student_id, validate_email, validate_phone, validate_name, validate_roll_no
from face_recognition_module import face_recognizer
from db import db
from palm_recognition_module import palm_recognizer
from iris_recognition_module import IrisRecognizer
from fingerprint_module import fingerprint_module
from languages import tr, trd


class StudentManagement(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS['bg_light'])
        self.parent = parent
        self.students = []

        self.face_embedding = None
        self.face_embeddings_list = None
        self.face_captured = False
        self.face_image_paths = []

        self.palm_embedding = None
        self.palm_captured = False

        self.iris_embedding = None
        self.iris_captured = False
        self.iris_recognizer = IrisRecognizer()

        self.fingerprint_id = None

        self.create_ui()
        self.load_students()

    def generate_unique_student_id(self):
        """Generate student ID and avoid duplicate if possible."""
        for _ in range(10):
            new_id = generate_student_id()

            if hasattr(db, "is_student_id_taken"):
                if not db.is_student_id_taken(new_id):
                    return new_id
            else:
                existing_students = db.get_all_students() or []
                if not any(s.get("student_id") == new_id for s in existing_students):
                    return new_id

        return generate_student_id()

    def create_ui(self):
        header_frame = ctk.CTkFrame(self, fg_color=COLORS['primary'], height=80)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)

        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(fill="both", expand=True, padx=30, pady=20)

        ctk.CTkLabel(
            header_content,
            text=trd("student_management_title"),
            font=("Roboto", 24, "bold"),
            text_color="white"
        ).pack(side="left")

        add_btn = ctk.CTkButton(
            header_content,
            text=trd("add_new_student"),
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['success'],
            hover_color=COLORS['info'],
            height=40,
            corner_radius=8,
            command=self.show_add_student_form
        )
        add_btn.pack(side="right")

        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)

        search_frame = ctk.CTkFrame(content_frame, fg_color="white", corner_radius=10)
        search_frame.pack(fill="x", pady=(0, 15))

        search_inner = ctk.CTkFrame(search_frame, fg_color="transparent")
        search_inner.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(
            search_inner,
            text=trd("search_label"),
            font=("Roboto", 13, "bold")
        ).pack(side="left", padx=(0, 10))

        self.search_entry = ctk.CTkEntry(
            search_inner,
            width=250,
            height=35,
            placeholder_text=trd("search_placeholder"),
            font=("Roboto", 13)
        )
        self.search_entry.pack(side="left", padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", lambda e: self.search_students())

        refresh_btn = ctk.CTkButton(
            search_inner,
            text=trd("refresh"),
            width=100,
            height=35,
            font=("Roboto", 13, "bold"),
            fg_color=COLORS['info'],
            command=self.load_students
        )
        refresh_btn.pack(side="left")

        table_frame = ctk.CTkFrame(content_frame, fg_color="white", corner_radius=10)
        table_frame.pack(fill="both", expand=True)

        action_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
        action_frame.pack(fill="x", padx=10, pady=10)

        edit_btn = ctk.CTkButton(
            action_frame,
            text=trd("edit"),
            width=120,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color=COLORS['warning'],
            command=self.edit_student
        )
        edit_btn.pack(side="left", padx=(0, 10))

        delete_btn = ctk.CTkButton(
            action_frame,
            text=trd("delete"),
            width=120,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color=COLORS['danger'],
            command=self.delete_student
        )
        delete_btn.pack(side="left")

        self.stats_label = ctk.CTkLabel(
            action_frame,
            text=trd("total_students_count"),
            font=("Roboto", 13, "bold"),
            text_color=COLORS['primary']
        )
        self.stats_label.pack(side="right")


        tree_container = ctk.CTkFrame(table_frame, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        columns = (
            "id",
            "student_id",
            "name",
            "roll_no",
            "department",
            "year",
            "email",
            "phone"
        )
        
        
        self._col_keys = {
            "id": "att_id",
            "student_id": "att_student_id",
            "name": "att_name",
            "roll_no": "att_roll_no",
            "department": "department",
            "year": "year",
            "email": "email",
            "phone": "phone"
        }

        self._col_fields = self._col_keys.copy()
        self.tree = ttk.Treeview(
            tree_container,
            columns=columns,
            show="headings",
            height=15
        )

        self.sort_state = {}

        for col in columns:
            self.tree.heading(
                col,
                text=trd(self._col_keys.get(col, col)),
                anchor="center",
                command=lambda c=col: self.sort_tree(c)
            )

        self.tree.column("id", width=50, anchor="center")
        self.tree.column("student_id", width=120, anchor="center")
        self.tree.column("name", width=180, anchor="w")
        self.tree.column("roll_no", width=100, anchor="center")
        self.tree.column("department", width=150, anchor="center")
        self.tree.column("year", width=80, anchor="center")
        self.tree.column("email", width=200, anchor="w")
        self.tree.column("phone", width=120, anchor="center")

        vsb = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", lambda event: self.show_student_details())
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)
        
    def sort_tree(self, col):
        reverse = self.sort_state.get(col, False)
        self.sort_state[col] = not reverse

        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]

        def convert(value):
            try:
                return float(value)
            except:
                return str(value).lower()

        data.sort(key=lambda t: convert(t[0]), reverse=reverse)

        for index, (val, k) in enumerate(data):
            self.tree.move(k, "", index)

        # reset headers
        for c in self.tree["columns"]:
            self.tree.heading(c, text=trd(self._col_keys.get(c, c)))

        # show arrow on active column
        arrow = "⬆" if not reverse else "⬇"
        self.tree.heading(col, text=f"{trd(self._col_keys.get(col, col))} {arrow}")
    def load_students(self):
        self.students = db.get_all_students() or []
        self.display_students(self.students)
        
        
    def show_student_details(self):
        selected = self.tree.selection()

        if not selected:
            show_toast(self, "Select a student first", "warning")
            return

        values = self.tree.item(selected[0])["values"]

        student_db_id = values[0]
        student_public_id = values[1]
        name = values[2]
        roll_no = values[3]
        department = values[4]
        year = values[5]
        email = values[6]
        phone = values[7]

        details_window = ctk.CTkToplevel(self)
        details_window.title("Student Details")
        details_window.geometry("500x650")
        details_window.resizable(False, False)
        details_window.grab_set()

        main_frame = ctk.CTkScrollableFrame(details_window, fg_color=COLORS["bg_light"])
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            main_frame,
            text=trd("student_details"),
            font=("Roboto", 22, "bold"),
            text_color=COLORS["primary"]
        ).pack(pady=(0, 20))

        image_path = os.path.join(IMAGES_PATH, "students", str(student_public_id), "sample_1.jpg")

        if os.path.exists(image_path):
            try:
                pil_image = Image.open(image_path)
                pil_image = pil_image.resize((180, 180))

                student_image = ctk.CTkImage(
                    light_image=pil_image,
                    dark_image=pil_image,
                    size=(180, 180)
                )

                image_label = ctk.CTkLabel(
                    main_frame,
                    image=student_image,
                    text=""
                )
                image_label.image = student_image
                image_label.pack(pady=(0, 20))

            except Exception as e:
                print("Image load error:", e)
                ctk.CTkLabel(
                    main_frame,
                    text=trd("image_load_error"),
                    font=("Roboto", 13),
                    text_color=COLORS["danger"]
                ).pack(pady=(0, 20))
        else:
            ctk.CTkLabel(
                main_frame,
                text=trd("no_student_image"),
                font=("Roboto", 13),
                text_color=COLORS["danger"]
            ).pack(pady=(0, 20))

        info_frame = ctk.CTkFrame(main_frame, fg_color="white", corner_radius=10)
        info_frame.pack(fill="x", padx=10, pady=10)

        info_inner = ctk.CTkFrame(info_frame, fg_color="transparent")
        info_inner.pack(fill="x", padx=25, pady=25)

        info_items = [
            ("Database ID", student_db_id),
            ("Student ID", student_public_id),
            ("Name", name),
            ("Roll Number", roll_no),
            ("Department", department),
            ("Year", year),
            ("Email", email),
            ("Phone", phone),
        ]

        for label, value in info_items:
            row = ctk.CTkFrame(info_inner, fg_color="transparent")
            row.pack(fill="x", pady=5)

            ctk.CTkLabel(
                row,
                text=f"{label}:",
                width=130,
                anchor="w",
                font=("Roboto", 13, "bold"),
                text_color=COLORS["primary"]
            ).pack(side="left")

            ctk.CTkLabel(
                row,
                text=str(value),
                anchor="w",
                font=("Roboto", 13)
            ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            main_frame,
            text=trd("close"),
            width=180,
            height=40,
            fg_color=COLORS["danger"],
            command=details_window.destroy
        ).pack(pady=20)

    def display_students(self, students):
        for item in self.tree.get_children():
            self.tree.delete(item)

        for idx, s in enumerate(students):
            tag = "evenrow" if idx % 2 == 0 else "oddrow"
            self.tree.insert(
                "",
                "end",
                values=(
                    s['id'],
                    s['student_id'],
                    s['name'],
                    s['roll_no'],
                    s['department'],
                    s['year'],
                    s['email'] or "N/A",
                    s['phone'] or "N/A"
                ),
                tags=(tag,)
            )

        self.stats_label.configure(text=f'{trd("total_students_label")} {len(students)}')

    def search_students(self):
        term = self.search_entry.get().strip()

        if not term:
            self.load_students()
        else:
            results = db.search_students(term) or []
            self.display_students(results)

    def show_add_student_form(self):
        self.form_window = ctk.CTkToplevel(self)
        self.form_window.title("Add Student")
        self.form_window.geometry("550x750")
        self.form_window.resizable(False, False)
        self.form_window.grab_set()
        self.create_add_form()

    def create_add_form(self):
        self.face_captured = False
        self.face_embedding = None
        self.face_embeddings_list = None
        self.face_image_paths = []

        self.palm_captured = False
        self.palm_embedding = None

        self.iris_captured = False
        self.iris_embedding = None

        self.fingerprint_id = None

        main_frame = ctk.CTkScrollableFrame(self.form_window, fg_color=COLORS['bg_light'])
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            main_frame,
            text=trd("add_new_student"),
            font=("Roboto", 22, "bold"),
            text_color=COLORS['primary']
        ).pack(pady=(0, 20))

        form_frame = ctk.CTkFrame(main_frame, fg_color="white", corner_radius=10)
        form_frame.pack(fill="x")

        form_inner = ctk.CTkFrame(form_frame, fg_color="transparent")
        form_inner.pack(padx=30, pady=30)

        self.student_id_var = ctk.StringVar(value=self.generate_unique_student_id())

        ctk.CTkLabel(form_inner, text=trd("student_id_auto"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=450, height=35, textvariable=self.student_id_var, state="disabled").pack(pady=(0, 15))

        self.name_var = ctk.StringVar()
        ctk.CTkLabel(form_inner, text=trd("full_name"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=450, height=35, textvariable=self.name_var).pack(pady=(0, 15))

        self.roll_no_var = ctk.StringVar()
        ctk.CTkLabel(form_inner, text=trd("roll_number"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=450, height=35, textvariable=self.roll_no_var).pack(pady=(0, 15))

        self.department_var = ctk.StringVar(value="Computer Science")
        ctk.CTkLabel(form_inner, text=trd("department"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkComboBox(
            form_inner,
            width=450,
            height=35,
            variable=self.department_var,
            values=["Computer Science", "Information Technology", "Electronics", "Mechanical", "Civil", "Electrical"]
        ).pack(pady=(0, 15))

        self.year_var = ctk.StringVar(value="1st Year")
        ctk.CTkLabel(form_inner, text=trd("year"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkComboBox(
            form_inner,
            width=450,
            height=35,
            variable=self.year_var,
            values=["1st Year", "2nd Year", "3rd Year", "4th Year"]
        ).pack(pady=(0, 15))

        self.email_var = ctk.StringVar()
        ctk.CTkLabel(form_inner, text=trd("email"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=450, height=35, textvariable=self.email_var).pack(pady=(0, 15))

        self.phone_var = ctk.StringVar()
        ctk.CTkLabel(form_inner, text=trd("phone"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=450, height=35, textvariable=self.phone_var).pack(pady=(0, 15))

        self.capture_btn = ctk.CTkButton(
            form_inner,
            text=trd("capture_face"),
            width=450,
            height=40,
            font=("Roboto", 13, "bold"),
            fg_color=COLORS['info'],
            command=self.capture_student_faces_thread
        )
        self.capture_btn.pack(pady=(0, 10))

        self.capture_status = ctk.CTkLabel(form_inner, text="", font=("Roboto", 11))
        self.capture_status.pack(pady=(0, 15))

        self.palm_btn = ctk.CTkButton(
            form_inner,
            text=trd("capture_palm"),
            width=450,
            height=40,
            font=("Roboto", 13, "bold"),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self.capture_palm_thread
        )
        self.palm_btn.pack(pady=(0, 10))

        self.palm_status = ctk.CTkLabel(form_inner, text="", font=("Roboto", 11))
        self.palm_status.pack(pady=(0, 15))

        self.iris_btn = ctk.CTkButton(
            form_inner,
            text=trd("capture_iris"),
            width=450,
            height=40,
            font=("Roboto", 13, "bold"),
            fg_color="#0ea5e9",
            hover_color="#0284c7",
            command=self.capture_iris_thread
        )
        self.iris_btn.pack(pady=(0, 10))

        self.iris_status = ctk.CTkLabel(form_inner, text="", font=("Roboto", 11))
        self.iris_status.pack(pady=(0, 15))

        self.fingerprint_btn = ctk.CTkButton(
            form_inner,
            text=trd("enroll_fingerprint"),
            width=450,
            height=40,
            font=("Roboto", 13, "bold"),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self.enroll_student_fingerprint
        )
        self.fingerprint_btn.pack(pady=(0, 10))

        self.fingerprint_status = ctk.CTkLabel(
            form_inner,
            text=trd("fingerprint_not_enrolled"),
            font=("Roboto", 11),
            text_color="gray"
        )
        self.fingerprint_status.pack(pady=(0, 15))

        btn_frame = ctk.CTkFrame(form_inner, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))

        ctk.CTkButton(
            btn_frame,
            text=trd("save"),
            width=220,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['success'],
            command=self.save_student
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text=trd("cancel_btn"),
            width=220,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            command=self.form_window.destroy
        ).pack(side="left")

    def capture_student_faces_thread(self):
        self.capture_btn.configure(state="disabled", text=trd("opening_camera"))
        threading.Thread(target=self.capture_student_faces, daemon=True).start()

    def capture_student_faces(self):
        try:
            student_id = self.student_id_var.get().strip()
            save_dir = os.path.join(IMAGES_PATH, "students", student_id)

            try:
                result = face_recognizer.capture_multiple_faces(
                    num_samples=NUM_FACE_SAMPLES,
                    save_dir=save_dir
                )
            except TypeError:
                result = face_recognizer.capture_multiple_faces(num_samples=NUM_FACE_SAMPLES)

            if len(result) == 3:
                avg_emb, all_embs, image_paths = result
            else:
                avg_emb, all_embs = result
                image_paths = []

            if avg_emb is not None and all_embs:
                self.face_embedding = avg_emb
                self.face_embeddings_list = all_embs
                self.face_image_paths = image_paths
                self.face_captured = True

                self.form_window.after(
                    0,
                    self.update_capture_status,
                    True,
                    f"{len(all_embs)} face samples captured successfully!"
                )
            else:
                self.form_window.after(
                    0,
                    self.update_capture_status,
                    False,
                    "Face capture cancelled or no face detected"
                )

        except Exception as e:
            print("capture_student_faces error:", e)
            self.form_window.after(
                0,
                self.update_capture_status,
                False,
                f"Error: {e}"
            )

    def update_capture_status(self, success, msg):
        if success:
            self.capture_btn.configure(text=trd("face_captured"), fg_color=COLORS['success'], state="disabled")
            self.capture_status.configure(text=msg, text_color=COLORS['success'])
        else:
            self.capture_btn.configure(text=trd("capture_face"), state="normal")
            self.capture_status.configure(text=f"Error: {msg}", text_color=COLORS['danger'])

    def capture_palm_thread(self):
        self.palm_btn.configure(state="disabled", text=trd("opening_camera"))
        threading.Thread(target=self.capture_palm, daemon=True).start()

    def capture_palm(self):
        try:
            palm_embedding = palm_recognizer.capture_palm()

            if palm_embedding is not None:
                self.palm_embedding = palm_embedding
                self.palm_captured = True
                self.form_window.after(0, self.update_palm_status, True, "Palm captured successfully!")
            else:
                self.form_window.after(0, self.update_palm_status, False, "Palm capture cancelled or no palm detected")

        except Exception as e:
            print("capture_palm error:", e)
            self.form_window.after(0, self.update_palm_status, False, f"Error: {e}")

    def update_palm_status(self, success, msg):
        if success:
            self.palm_btn.configure(text="✅ Palm Captured", fg_color=COLORS['success'], state="disabled")
            self.palm_status.configure(text=msg, text_color=COLORS['success'])
        else:
            self.palm_btn.configure(text=trd("capture_palm"), state="normal")
            self.palm_status.configure(text=f"Error: {msg}", text_color=COLORS['danger'])

    def capture_iris_thread(self):
        self.iris_btn.configure(state="disabled", text=trd("opening_camera"))
        threading.Thread(target=self.capture_iris, daemon=True).start()

    def capture_iris(self):
        try:
            iris_embedding = self.iris_recognizer.capture_iris_samples(num_samples=3)

            if iris_embedding is not None:
                self.iris_embedding = iris_embedding
                self.iris_captured = True
                self.form_window.after(0, self.update_iris_status, True, "Iris captured successfully!")
            else:
                self.form_window.after(0, self.update_iris_status, False, "Iris capture cancelled or no eye detected")

        except Exception as e:
            print("capture_iris error:", e)
            self.form_window.after(0, self.update_iris_status, False, f"Error: {e}")

    def update_iris_status(self, success, msg):
        if success:
            self.iris_btn.configure(text="✅ Iris Captured", fg_color=COLORS['success'], state="disabled")
            self.iris_status.configure(text=msg, text_color=COLORS['success'])
        else:
            self.iris_btn.configure(text=trd("capture_iris"), state="normal")
            self.iris_status.configure(text=f"Error: {msg}", text_color=COLORS['danger'])

    def enroll_student_fingerprint(self):
        threading.Thread(target=self._enroll_student_fingerprint_thread, daemon=True).start()

    def _enroll_student_fingerprint_thread(self):
        try:
            self.form_window.after(0, lambda: self.fingerprint_btn.configure(
                state="disabled",
                text=trd("enrolling_fingerprint")
            ))

            self.form_window.after(0, lambda: self.fingerprint_status.configure(
                text=trd("starting_fingerprint_enrollment"),
                text_color="orange"
            ))

            fingerprint_id = db.get_next_fingerprint_id()

            def enrollment_callback(message):
                if message == "ENROLL_START":
                    self.form_window.after(0, lambda: show_toast(
                        self.form_window,
                        "Fingerprint enrollment started",
                        "info"
                    ))
                elif message == "Place finger":
                    self.form_window.after(0, lambda: show_toast(
                        self.form_window,
                        "Place finger on sensor",
                        "info"
                    ))
                elif message == "Remove finger":
                    self.form_window.after(0, lambda: show_toast(
                        self.form_window,
                        "Remove finger",
                        "warning"
                    ))
                elif message == "Place same finger again":
                    self.form_window.after(0, lambda: show_toast(
                        self.form_window,
                        "Place the same finger again",
                        "info"
                    ))

            success = fingerprint_module.enroll_fingerprint(
                fingerprint_id,
                callback=enrollment_callback
            )

            if success:
                self.fingerprint_id = fingerprint_id

                self.form_window.after(0, lambda: self.fingerprint_status.configure(
                    text=f"Fingerprint: Enrolled (ID {fingerprint_id})",
                    text_color="green"
                ))

                self.form_window.after(0, lambda: self.fingerprint_btn.configure(
                    state="disabled",
                    text=trd("fingerprint_enrolled")
                ))

                self.form_window.after(0, lambda: show_toast(
                    self.form_window,
                    f"Fingerprint enrolled successfully! ID: {fingerprint_id}",
                    "success"
                ))
            else:
                self.form_window.after(0, lambda: self.fingerprint_btn.configure(
                    state="normal",
                    text=trd("enroll_fingerprint")
                ))

                self.form_window.after(0, lambda: self.fingerprint_status.configure(
                    text=trd("fingerprint_enrollment_failed"),
                    text_color="red"
                ))

                self.form_window.after(0, lambda: show_toast(
                    self.form_window,
                    "Fingerprint enrollment failed",
                    "error"
                ))

        except Exception as e:
            self.form_window.after(0, lambda: self.fingerprint_btn.configure(
                state="normal",
                text=trd("enroll_fingerprint")
            ))

            self.form_window.after(0, lambda: show_toast(
                self.form_window,
                f"Fingerprint enrollment failed: {e}",
                "error"
            ))

    def save_student(self):
        name = self.name_var.get().strip()
        roll_no = self.roll_no_var.get().strip()
        department = self.department_var.get().strip()
        year = self.year_var.get().strip()
        email = self.email_var.get().strip()
        phone = self.phone_var.get().strip()
        student_id = self.student_id_var.get().strip()

        if not name or not roll_no or not department or not year:
            show_toast(self.form_window, "Please fill all required fields", "error")
            return

        if not validate_name(name):
            show_toast(self.form_window, tr("name_letters_only"), "error")
            return

        if not validate_roll_no(roll_no):
            show_toast(self.form_window, tr("roll_no_invalid"), "error")
            return

        if email and not validate_email(email):
            show_toast(self.form_window, "Invalid email", "error")
            return

        if phone and not validate_phone(phone):
            show_toast(self.form_window, "Phone must be 10 digits", "error")
            return

        if not self.face_captured:
            show_toast(self.form_window, "Please capture face first", "error")
            return

        if hasattr(db, "is_student_id_taken") and db.is_student_id_taken(student_id):
            show_toast(self.form_window, "Student ID already exists. Please reopen the form.", "error")
            return

        if hasattr(db, "is_roll_no_taken") and db.is_roll_no_taken(roll_no):
            show_toast(self.form_window, "Roll number already exists", "error")
            return

        if self.fingerprint_id is not None:
            if hasattr(db, "is_fingerprint_id_taken") and db.is_fingerprint_id_taken(self.fingerprint_id):
                show_toast(self.form_window, "Fingerprint ID already exists", "error")
                return

        dup = db.check_duplicate_face_student(self.face_embedding)
        if dup:
            show_toast(self.form_window, f"Face already registered to {dup['name']}", "error")
            return

        photo_path = self.face_image_paths[0] if self.face_image_paths else f"{IMAGES_PATH}{student_id}.jpg"

        face_embedding_to_save = (
            self.face_embedding.tolist()
            if self.face_embedding is not None and hasattr(self.face_embedding, "tolist")
            else self.face_embedding
        )

        palm_embedding_to_save = (
            self.palm_embedding.tolist()
            if self.palm_embedding is not None and hasattr(self.palm_embedding, "tolist")
            else self.palm_embedding
        )

        iris_embedding_to_save = (
            self.iris_embedding.tolist()
            if self.iris_embedding is not None and hasattr(self.iris_embedding, "tolist")
            else self.iris_embedding
        )

        success = db.add_student(
            student_id=student_id,
            name=name,
            roll_no=roll_no,
            department=department,
            year=year,
            email=email,
            phone=phone,
            photo_path=photo_path,
            face_embedding=face_embedding_to_save,
            palm_embedding=palm_embedding_to_save,
            iris_embedding=iris_embedding_to_save,
            fingerprint_id=self.fingerprint_id
        )

        if success:
            if self.face_embeddings_list and len(self.face_embeddings_list) > 1:
                db.add_multiple_face_embeddings(student_id, self.face_embeddings_list)

            show_toast(self.form_window, f"Student {name} added!", "success")
            self.form_window.after(2000, self.form_window.destroy)
            self.load_students()
        else:
            show_toast(self.form_window, "Student ID or Roll No already exists", "error")

    def edit_student(self):
        selected = self.tree.selection()

        if not selected:
            show_toast(self, "Select a student to edit", "warning")
            return

        values = self.tree.item(selected[0])['values']
        student_id_db = values[0]

        edit_window = ctk.CTkToplevel(self)
        edit_window.title("Edit Student")
        edit_window.geometry("500x650")
        edit_window.resizable(False, False)
        edit_window.grab_set()

        main_frame = ctk.CTkScrollableFrame(edit_window, fg_color=COLORS['bg_light'])
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            main_frame,
            text="✏️ Edit Student",
            font=("Roboto", 22, "bold"),
            text_color=COLORS['primary']
        ).pack(pady=(0, 20))

        form_frame = ctk.CTkFrame(main_frame, fg_color="white", corner_radius=10)
        form_frame.pack(fill="x")

        form_inner = ctk.CTkFrame(form_frame, fg_color="transparent")
        form_inner.pack(padx=30, pady=30)

        name_var = ctk.StringVar(value=values[2])
        roll_var = ctk.StringVar(value=values[3])
        dept_var = ctk.StringVar(value=values[4])
        year_var = ctk.StringVar(value=values[5])
        email_var = ctk.StringVar(value=values[6] if values[6] != "N/A" else "")
        phone_var = ctk.StringVar(value=values[7] if values[7] != "N/A" else "")

        for label, var in [("Full Name *", name_var), ("Roll Number *", roll_var)]:
            ctk.CTkLabel(form_inner, text=label, font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
            ctk.CTkEntry(form_inner, width=420, height=35, textvariable=var).pack(pady=(0, 15))

        ctk.CTkLabel(form_inner, text=trd("department"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkComboBox(
            form_inner,
            width=420,
            height=35,
            variable=dept_var,
            values=["Computer Science", "Information Technology", "Electronics", "Mechanical", "Civil", "Electrical"]
        ).pack(pady=(0, 15))

        ctk.CTkLabel(form_inner, text=trd("year"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkComboBox(
            form_inner,
            width=420,
            height=35,
            variable=year_var,
            values=["1st Year", "2nd Year", "3rd Year", "4th Year"]
        ).pack(pady=(0, 15))

        ctk.CTkLabel(form_inner, text=trd("email"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=420, height=35, textvariable=email_var).pack(pady=(0, 15))

        ctk.CTkLabel(form_inner, text=trd("phone"), font=("Roboto", 12, "bold")).pack(anchor="w", pady=(0, 5))
        ctk.CTkEntry(form_inner, width=420, height=35, textvariable=phone_var).pack(pady=(0, 15))

        def update():
            name = name_var.get().strip()
            roll_no = roll_var.get().strip()
            department = dept_var.get().strip()
            year = year_var.get().strip()
            email = email_var.get().strip()
            phone = phone_var.get().strip()

            if not name or not roll_no or not department or not year:
                show_toast(edit_window, "Name, roll number, department, and year are required", "error")
                return

            if not validate_name(name):
                show_toast(edit_window, tr("name_letters_only"), "error")
                return

            if not validate_roll_no(roll_no):
                show_toast(edit_window, tr("roll_no_invalid"), "error")
                return

            if email and not validate_email(email):
                show_toast(edit_window, "Invalid email", "error")
                return

            if phone and not validate_phone(phone):
                show_toast(edit_window, "Phone must be 10 digits", "error")
                return

            if hasattr(db, "is_roll_no_taken") and db.is_roll_no_taken(roll_no, exclude_id=student_id_db):
                show_toast(edit_window, "Roll number already exists", "error")
                return

            success = db.update_student(
                student_id_db,
                name,
                roll_no,
                department,
                year,
                email,
                phone
            )

            if success:
                show_toast(edit_window, "Updated!", "success")
                edit_window.after(1500, edit_window.destroy)
                self.load_students()
            else:
                show_toast(edit_window, "Update failed", "error")

        btn_frame = ctk.CTkFrame(form_inner, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(20, 0))

        ctk.CTkButton(
            btn_frame,
            text="✅ Update",
            width=200,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['success'],
            command=update
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text=trd("cancel_btn"),
            width=200,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            command=edit_window.destroy
        ).pack(side="left")

    def delete_student(self):
        selected = self.tree.selection()

        if not selected:
            show_toast(self, "Select a student to delete", "warning")
            return

        values = self.tree.item(selected[0])['values']
        student_id_db = values[0]
        name = values[2]

        confirm = ctk.CTkToplevel(self)
        confirm.title("Confirm Delete")
        confirm.geometry("400x200")
        confirm.resizable(False, False)
        confirm.grab_set()
        confirm.transient(self)

        frame = ctk.CTkFrame(confirm, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            frame,
            text="⚠️ Confirm Delete",
            font=("Roboto", 18, "bold"),
            text_color=COLORS['danger']
        ).pack(pady=(0, 15))

        ctk.CTkLabel(
            frame,
            text=f"Delete {name}?",
            font=("Roboto", 14)
        ).pack()

        def do_delete():
            student_public_id = values[1]
            student_image_folder = os.path.join(IMAGES_PATH, "students", str(student_public_id))

            student_record = None
            if hasattr(db, "get_student_by_db_id"):
                student_record = db.get_student_by_db_id(student_id_db)

            fingerprint_id = None
            if student_record:
                fingerprint_id = student_record.get("fingerprint_id")

            if not fingerprint_module.is_connected():
                # Block deletion and show the message on the MAIN screen,
                # not on this confirmation popup.
                confirm.destroy()
                show_toast(self, tr("fingerprint_not_connected_delete"), "error")
                return

            if fingerprint_id is not None:
                deleted_from_sensor = fingerprint_module.delete_fingerprint(fingerprint_id)
                if not deleted_from_sensor:
                    confirm.destroy()
                    show_toast(self, tr("fingerprint_sensor_delete_failed"), "error")
                    return

            if db.delete_student(student_id_db):
                try:
                    if os.path.exists(student_image_folder):
                        import shutil
                        shutil.rmtree(student_image_folder)
                except Exception as e:
                    print(f"Could not delete student image folder: {e}")

                confirm.destroy()
                show_toast(self, f"{name} deleted", "success")
                self.load_students()
            else:
                confirm.destroy()
                show_toast(self, tr("delete_failed"), "error")

        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack(pady=(20, 0))

        ctk.CTkButton(
            btn_frame,
            text=trd("yes"),
            width=120,
            height=35,
            fg_color=COLORS['danger'],
            command=do_delete
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text=trd("no"),
            width=120,
            height=35,
            fg_color="gray",
            command=confirm.destroy
        ).pack(side="left")