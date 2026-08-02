import hashlib
import threading
import customtkinter as ctk
from tkinter import messagebox

from config import APP_TITLE, COLORS
from db import db
from utils import center_window, show_toast, validate_name, validate_username
from face_recognition_module import face_recognizer
from fingerprint_module import fingerprint_module
from languages import tr, trd
from base_page import BasePage


class RegisterPage(BasePage):
    """Registration page for creating the first Super Admin and later Admin accounts."""

    def __init__(self, parent, on_success):
        super().__init__(parent, fg_color=COLORS["bg_light"])

        # Parent/app references
        self.parent = parent
        self.master = parent
        self.on_success = on_success

        # Biometric state
        self.face_embedding = None
        self.palm_embedding = None
        self.iris_embedding = None
        self.fingerprint_id = None

        # Track whether face has been captured successfully
        self.captured = False

        # Build UI
        self.create_ui()

    def create_ui(self):
        """Create registration UI"""
        # Scrollable frame container
        scrollable = ctk.CTkScrollableFrame(self, fg_color="transparent", width=600, height=680)
        scrollable.pack(expand=True, fill="both", padx=20, pady=20)

        main_container = ctk.CTkFrame(scrollable, fg_color="transparent")
        main_container.pack(expand=True, fill="both")

        # Title
        title_label = ctk.CTkLabel(
            main_container,
            text=trd("create_admin"),
            font=("Roboto", 32, "bold"),
            text_color=COLORS['primary']
        )
        title_label.pack(pady=(0, 10))
        self.add_translatable_widget(title_label, "create_admin")

        # Subtitle
        subtitle_label = ctk.CTkLabel(
            main_container,
            text=trd("app_subtitle"),
            font=("Roboto", 14),
            text_color="gray"
        )
        subtitle_label.pack(pady=(0, 10))
        self.add_translatable_widget(subtitle_label, "app_subtitle")

        # Form frame
        form_frame = ctk.CTkFrame(
            main_container,
            fg_color="white",
            corner_radius=15,
            border_width=2,
            border_color=COLORS['primary']
        )
        form_frame.pack(padx=40, pady=20)

        form_inner = ctk.CTkFrame(form_frame, fg_color="transparent")
        form_inner.pack(padx=40, pady=40)

        # Name field
        name_label = ctk.CTkLabel(
            form_inner,
            text=trd("admin_name"),
            font=("Roboto", 13, "bold"),
            anchor="w"
        )
        name_label.pack(anchor="w", pady=(0, 5))
        self.add_translatable_widget(name_label, "admin_name")

        self.name_entry = ctk.CTkEntry(
            form_inner,
            width=350,
            height=40,
            placeholder_text=trd("full_name"),
            font=("Roboto", 13),
            corner_radius=8
        )
        self.name_entry.pack(pady=(0, 15))

        # Username field
        username_label = ctk.CTkLabel(
            form_inner,
            text=trd("admin_username"),
            font=("Roboto", 13, "bold"),
            anchor="w"
        )
        username_label.pack(anchor="w", pady=(0, 5))
        self.add_translatable_widget(username_label, "admin_username")

        self.username_entry = ctk.CTkEntry(
            form_inner,
            width=350,
            height=40,
            placeholder_text=trd("enter_username"),
            font=("Roboto", 13),
            corner_radius=8
        )
        self.username_entry.pack(pady=(0, 15))

        # Password field
        password_label = ctk.CTkLabel(
            form_inner,
            text=trd("admin_password"),
            font=("Roboto", 13, "bold"),
            anchor="w"
        )
        password_label.pack(anchor="w", pady=(0, 5))
        self.add_translatable_widget(password_label, "admin_password")

        self.password_entry = ctk.CTkEntry(
            form_inner,
            width=350,
            height=40,
            placeholder_text=trd("enter_password"),
            font=("Roboto", 13),
            show="*",
            corner_radius=8
        )
        self.password_entry.pack(pady=(0, 15))

        # Confirm password field
        confirm_label = ctk.CTkLabel(
            form_inner,
            text=trd("confirm_password"),
            font=("Roboto", 13, "bold"),
            anchor="w"
        )
        confirm_label.pack(anchor="w", pady=(0, 5))
        self.add_translatable_widget(confirm_label, "confirm_password")

        self.confirm_password_entry = ctk.CTkEntry(
            form_inner,
            width=350,
            height=40,
            placeholder_text=trd("confirm_password"),
            font=("Roboto", 13),
            show="*",
            corner_radius=8
        )
        self.confirm_password_entry.pack(pady=(0, 20))

        # Capture face button
        self.capture_btn = ctk.CTkButton(
            form_inner,
            text=trd("capture_admin_face"),
            width=350,
            height=45,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['info'],
            hover_color=COLORS['secondary'],
            corner_radius=8,
            command=self.start_face_capture
        )
        self.capture_btn.pack(pady=(0, 10))
        self.add_translatable_widget(self.capture_btn, "capture_admin_face", is_button=True)

        # Face status label
        self.status_label = ctk.CTkLabel(
            form_inner,
            text="",
            font=("Roboto", 12),
            text_color=COLORS['success']
        )
        self.status_label.pack(pady=(0, 15))

        # Fingerprint button
        self.fingerprint_btn = ctk.CTkButton(
            form_inner,
            text=trd("enroll_fingerprint"),
            width=350,
            height=45,
            font=("Roboto", 14, "bold"),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            corner_radius=8,
            command=self.enroll_fingerprint
        )
        self.fingerprint_btn.pack(pady=(0, 10))
        self.add_translatable_widget(self.fingerprint_btn, "enroll_fingerprint", is_button=True)

        # Fingerprint status label
        self.fingerprint_status = ctk.CTkLabel(
            form_inner,
            text="",
            font=("Roboto", 12),
            text_color="gray"
        )
        self.fingerprint_status.pack(pady=(0, 15))

        # Register button
        self.register_btn = ctk.CTkButton(
            form_inner,
            text=trd("register"),
            width=350,
            height=45,
            font=("Roboto", 15, "bold"),
            fg_color=COLORS['primary'],
            hover_color=COLORS['secondary'],
            corner_radius=8,
            command=self.register_user
        )
        self.register_btn.pack()
        self.add_translatable_widget(self.register_btn, "register", is_button=True)

        # Cancel button - returns to the previous screen (dashboard or login)
        self.cancel_btn = ctk.CTkButton(
            form_inner,
            text=trd("cancel_btn"),
            width=350,
            height=45,
            font=("Roboto", 15, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#b91c1c",
            corner_radius=8,
            command=self.cancel_registration
        )
        self.cancel_btn.pack(pady=(10, 0))
        self.add_translatable_widget(self.cancel_btn, "cancel_btn", is_button=True)

        # Already have account label
        login_frame = ctk.CTkFrame(main_container, fg_color="transparent")
        login_frame.pack(pady=(10, 0))

        have_account_label = ctk.CTkLabel(
            login_frame,
            text=trd("already_have_account"),
            font=("Roboto", 12),
            text_color="gray"
        )
        have_account_label.pack(side="left")
        self.add_translatable_widget(have_account_label, "already_have_account")

        login_link = ctk.CTkLabel(
            login_frame,
            text=trd("login_here"),
            font=("Roboto", 12, "bold"),
            text_color=COLORS['primary'],
            cursor="hand2"
        )
        login_link.pack(side="left")
        self.add_translatable_widget(login_link, "login_here")
        login_link.bind("<Button-1>", lambda e: self.on_success())

    # ============================================================
    # Face capture
    # ============================================================

    def start_face_capture(self):
        """Start face capture in a separate thread to avoid freezing the UI."""
        self.capture_btn.configure(state="disabled", text=trd("loading"))
        self.status_label.configure(text=trd("processing"), text_color="orange")

        threading.Thread(target=self.capture_face, daemon=True).start()

    def capture_face(self):
        """Capture face using the existing face recognition module."""
        try:
            face_img = face_recognizer.capture_face()

            if face_img is None:
                self.after(0, self.update_capture_status, False, tr("error"))
                return

            embedding = face_recognizer.generate_embedding(face_img)

            if embedding is None:
                self.after(0, self.update_capture_status, False, tr("face_not_detected"))
                return

            self.face_embedding = embedding
            self.captured = True

            self.after(0, self.update_capture_status, True, tr("face_captured"))

        except Exception as e:
            self.after(0, self.update_capture_status, False, f"{tr('error')}: {e}")

    def update_capture_status(self, success, message):
        """Update face capture status in the UI."""
        if success:
            self.status_label.configure(text=message, text_color="green")
            self.capture_btn.configure(state="normal", text=trd("capture_admin_face"))
            show_toast(self, message, "success")
        else:
            self.status_label.configure(text=message, text_color="red")
            self.capture_btn.configure(state="normal", text=trd("capture_admin_face"))
            show_toast(self, message, "error")

    # ============================================================
    # Fingerprint enrollment
    # ============================================================

    def enroll_fingerprint(self):
        """Start fingerprint enrollment in background thread"""
        threading.Thread(
            target=self._enroll_fingerprint_thread,
            daemon=True
        ).start()

    def _enroll_fingerprint_thread(self):
        try:
            self.after(
                0,
                lambda: self.fingerprint_btn.configure(
                    state="disabled",
                    text=trd("loading")
                )
            )

            self.after(
                0,
                lambda: self.fingerprint_status.configure(
                    text=trd("processing"),
                    text_color="orange"
                )
            )

            fingerprint_id = db.get_next_fingerprint_id()

            def enrollment_callback(message):
                if message == "ENROLL_START":
                    self.after(0, lambda: show_toast(self, tr("enroll_fingerprint"), "info"))
                elif message == "Place finger":
                    self.after(0, lambda: show_toast(self, tr("place_finger"), "info"))
                elif message == "Remove finger":
                    self.after(0, lambda: show_toast(self, tr("remove_finger"), "warning"))
                elif message == "Place same finger again":
                    self.after(0, lambda: show_toast(self, tr("place_finger_again"), "info"))

            success = fingerprint_module.enroll_fingerprint(
                fingerprint_id,
                callback=enrollment_callback
            )

            if success:
                self.fingerprint_id = fingerprint_id

                self.after(
                    0,
                    lambda: self.fingerprint_status.configure(
                        text=f"{trd('fingerprint_enrolled')} (ID {fingerprint_id})",
                        text_color="green"
                    )
                )

                self.after(
                    0,
                    lambda: self.fingerprint_btn.configure(
                        state="disabled",
                        text=trd("fingerprint_enrolled")
                    )
                )

                self.after(
                    0,
                    lambda: show_toast(
                        self,
                        f"{tr('fingerprint_enrolled')}! ID: {fingerprint_id}",
                        "success"
                    )
                )

            else:
                self.after(
                    0,
                    lambda: self.fingerprint_btn.configure(
                        state="normal",
                        text=trd("enroll_fingerprint")
                    )
                )

                self.after(
                    0,
                    lambda: self.fingerprint_status.configure(
                        text=trd("error"),
                        text_color="red"
                    )
                )

                self.after(
                    0,
                    lambda: show_toast(
                        self,
                        tr("error"),
                        "error"
                    )
                )

        except Exception as e:
            self.after(
                0,
                lambda: self.fingerprint_btn.configure(
                    state="normal",
                    text=trd("enroll_fingerprint")
                )
            )

            self.after(
                0,
                lambda: show_toast(
                    self,
                    f"{tr('error')}: {e}",
                    "error"
                )
            )

    # ============================================================
    # Registration logic
    # ============================================================

    def register_user(self):
        """Validate form and register a new user/admin."""
        name = self.name_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        confirm_password = self.confirm_password_entry.get().strip()

        if not name:
            show_toast(self, tr("full_name"), "error")
            return

        if not validate_name(name):
            show_toast(self, tr("name_letters_only"), "error")
            return

        if not username:
            show_toast(self, tr("username"), "error")
            return

        if len(username) < 4:
            show_toast(self, tr("username_length"), "error")
            return

        if not validate_username(username):
            show_toast(self, tr("username_invalid"), "error")
            return

        if not password:
            show_toast(self, tr("password"), "error")
            return

        if len(password) < 8:
            show_toast(self, tr("password_length"), "error")
            return

        if not any(ch.isalpha() for ch in password) or not any(ch.isdigit() for ch in password):
            show_toast(self, tr("password_complexity"), "error")
            return

        if password != confirm_password:
            show_toast(self, tr("password_mismatch"), "error")
            return

        if not self.captured or self.face_embedding is None:
            show_toast(self, tr("face_required"), "error")
            return

        user_count = db.get_user_count()

        if user_count > 0:
            current_user = getattr(self.master, "current_user", None)
            if not current_user or current_user.get("role") != "super_admin":
                messagebox.showerror(
                    tr("error"),
                    tr("super_admin_only")
                )
                return

        if db.check_user_exists(username):
            show_toast(self, tr("username_exists"), "error")
            return

        if self.fingerprint_id is not None and hasattr(db, "is_fingerprint_id_taken"):
            if db.is_fingerprint_id_taken(self.fingerprint_id):
                show_toast(self, tr("fingerprint_exists"), "error")
                return

        duplicate = db.check_duplicate_face_user(self.face_embedding)
        if duplicate:
            show_toast(
                self,
                f"{tr('face_duplicate')} '{duplicate['name']}'",
                "error"
            )
            return

        hashed_password = hashlib.sha256(password.encode()).hexdigest()

        if user_count == 0:
            role = "super_admin"
        else:
            role = "admin"

        success = db.register_user(
            username=username,
            password=hashed_password,
            name=name,
            role=role,
            face_embedding=self.face_embedding,
            palm_embedding=self.palm_embedding,
            iris_embedding=self.iris_embedding,
            fingerprint_id=self.fingerprint_id
        )

        if success:
            if role == "super_admin":
                show_toast(self, tr("super_admin_registered"), "success")
            else:
                show_toast(self, tr("admin_registered"), "success")

            self.after(1500, self.go_to_login)
        else:
            show_toast(self, tr("error"), "error")

    # ============================================================
    # Navigation
    # ============================================================

    def go_to_login(self):
        """Close registration view and return to login."""
        self.destroy()
        self.on_success()

    def cancel_registration(self):
        """Cancel admin registration and return to the previous screen.

        on_success navigates back to the dashboard when a super admin opened
        this page from there, or to the login screen otherwise.
        """
        self.destroy()
        self.on_success()


def show_register_window(on_success):
    """Show registration window."""
    window = ctk.CTk()
    window.title(f"{APP_TITLE} - {trd('create_admin')}")
    center_window(window, 600, 750)
    window.resizable(False, False)

    RegisterPage(window, on_success).pack(fill="both", expand=True)

    window.mainloop()