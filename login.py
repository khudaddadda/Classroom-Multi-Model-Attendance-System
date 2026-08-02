import customtkinter as ctk
import hashlib
import threading
import json
from config import COLORS, APP_TITLE
import config
from utils import show_toast, center_window
from face_recognition_module import face_recognizer
from db import db
from fingerprint_module import fingerprint_module
from languages import tr, trd, lang
from base_page import BasePage
from rtl_widgets import (
    RTLTextHandler, 
    CTkEntryRTL, 
    CTkLabelRTL, 
    CTkButtonRTL, 
    CTkFrameRTL,
    fix_all_children_rtl,
    refresh_all_widgets_alignment
)


class LoginPage(BasePage):
    """Login page with manual and face login options"""

    def __init__(self, parent, on_success, on_register):
        super().__init__(parent, fg_color=COLORS['bg_light'])
        self.parent = parent
        self.on_success = on_success
        self.on_register = on_register
        
        # Store references to labels that need dynamic alignment
        self.username_label = None
        self.password_label = None
        self.login_type_label = None
        self.dont_have_label = None
        self.register_link = None
        self.title_label = None
        self.subtitle_label = None
        self.or_label = None
        
        self.create_ui()
        self.apply_rtl_to_all_widgets()

    def register_translatable_widgets(self):
        """Register widgets that need translation"""
        pass

    def apply_rtl_to_all_widgets(self):
        """Apply RTL styling to all existing widgets"""
        if RTLTextHandler.is_rtl():
            fix_all_children_rtl(self)

    def create_ui(self):
        """Create login UI - Fully responsive with RTL support"""
        is_rtl = RTLTextHandler.is_rtl()
        
        # Create a scrollable frame to handle content
        self.main_scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.main_scroll.pack(fill="both", expand=True)
        
        # Main container with relative positioning inside scrollable frame
        main_container = CTkFrameRTL(self.main_scroll, fg_color="transparent")
        main_container.pack(pady=40)

        # Title
        self.title_label = CTkLabelRTL(
            main_container,
            text=trd("login_title"),
            font=("Roboto", 36, "bold"),
            text_color=COLORS['primary']
        )
        self.title_label.pack(pady=(0, 10))
        self.add_translatable_widget(self.title_label, "login_title")

        # Subtitle
        self.subtitle_label = CTkLabelRTL(
            main_container,
            text=trd("app_subtitle"),
            font=("Roboto", 14),
            text_color="gray"
        )
        self.subtitle_label.pack(pady=(0, 30))
        self.add_translatable_widget(self.subtitle_label, "app_subtitle")

        # Login form frame
        form_frame = CTkFrameRTL(
            main_container,
            fg_color="white",
            corner_radius=15,
            border_width=2,
            border_color=COLORS['primary']
        )
        form_frame.pack(padx=40, pady=20)

        form_inner = CTkFrameRTL(form_frame, fg_color="transparent")
        form_inner.pack(padx=50, pady=40)

        # Login type label
        self.login_type_label = CTkLabelRTL(
            form_inner,
            text=trd("login_to_account"),
            font=("Roboto", 18, "bold"),
            text_color=COLORS['dark']
        )
        self.login_type_label.pack(pady=(0, 20))
        self.add_translatable_widget(self.login_type_label, "login_to_account")

        # Username field
        self.username_label = CTkLabelRTL(
            form_inner,
            text=trd("username"),
            font=("Roboto", 13, "bold")
        )
        if is_rtl:
            self.username_label.pack(anchor='e', pady=(0, 5))
        else:
            self.username_label.pack(anchor='w', pady=(0, 5))
        self.add_translatable_widget(self.username_label, "username")

        self.username_entry = CTkEntryRTL(
            form_inner,
            width=350,
            height=40,
            placeholder_text=trd("enter_username"),
            font=("Roboto", 13),
            corner_radius=8
        )
        self.username_entry.pack(pady=(0, 15))

        # Password field
        self.password_label = CTkLabelRTL(
            form_inner,
            text=trd("password"),
            font=("Roboto", 13, "bold")
        )
        if is_rtl:
            self.password_label.pack(anchor='e', pady=(0, 5))
        else:
            self.password_label.pack(anchor='w', pady=(0, 5))
        self.add_translatable_widget(self.password_label, "password")

        self.password_entry = CTkEntryRTL(
            form_inner,
            width=350,
            height=40,
            placeholder_text=trd("enter_password"),
            font=("Roboto", 13),
            show="*",
            corner_radius=8
        )
        self.password_entry.pack(pady=(0, 25))

        # Bind Enter key
        self.password_entry.bind("<Return>", lambda e: self.manual_login())

        # Manual login button
        self.login_btn = CTkButtonRTL(
            form_inner,
            text=trd("login"),
            width=350,
            height=45,
            font=("Roboto", 15, "bold"),
            fg_color=COLORS['primary'],
            hover_color=COLORS['secondary'],
            corner_radius=8,
            command=self.manual_login
        )
        self.login_btn.pack(pady=(0, 15))
        self.add_translatable_widget(self.login_btn, "login", is_button=True)

        # Divider with centered "OR"
        divider_frame = CTkFrameRTL(form_inner, fg_color="transparent")
        divider_frame.pack(fill="x", pady=15)

        # Create a container for centered OR
        or_container = CTkFrameRTL(divider_frame, fg_color="transparent")
        or_container.pack(fill="x", pady=5)

        # Left line
        left_line = ctk.CTkFrame(or_container, height=1, fg_color="lightgray")
        left_line.pack(side="left", fill="x", expand=True, padx=(0, 10))

        # OR label
        self.or_label = CTkLabelRTL(
            or_container, 
            text=trd("or"), 
            font=("Roboto", 12, "bold"), 
            text_color="gray"
        )
        self.or_label.pack(side="left", padx=5)
        self.add_translatable_widget(self.or_label, "or")

        # Right line
        right_line = ctk.CTkFrame(or_container, height=1, fg_color="lightgray")
        right_line.pack(side="left", fill="x", expand=True, padx=(10, 0))

        # Face login button
        self.face_login_btn = CTkButtonRTL(
            form_inner,
            text=trd("login_with_face"),
            width=350,
            height=45,
            font=("Roboto", 15, "bold"),
            fg_color=COLORS['success'],
            hover_color=COLORS['info'],
            corner_radius=8,
            command=self.face_login_thread
        )
        self.face_login_btn.pack(pady=(5, 5))
        self.add_translatable_widget(self.face_login_btn, "login_with_face", is_button=True)
        
        # Fingerprint login button
        self.fingerprint_login_btn = CTkButtonRTL(
            form_inner,
            text=trd("login_with_fingerprint"),
            width=350,
            height=45,
            font=("Roboto", 15, "bold"),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            corner_radius=8,
            command=self.fingerprint_login_thread
        )
        self.fingerprint_login_btn.pack(pady=(5, 0))
        self.add_translatable_widget(self.fingerprint_login_btn, "login_with_fingerprint", is_button=True)

        # Register link
        register_frame = CTkFrameRTL(main_container, fg_color="transparent")
        register_frame.pack(pady=(20, 30))

        self.dont_have_label = CTkLabelRTL(
            register_frame,
            text=trd("dont_have_account"),
            font=("Roboto", 12),
            text_color="gray"
        )
        self.dont_have_label.pack(side="left", padx=(0, 5))
        self.add_translatable_widget(self.dont_have_label, "dont_have_account")

        self.register_link = CTkLabelRTL(
            register_frame,
            text=trd("register_here"),
            font=("Roboto", 12, "bold"),
            text_color=COLORS['primary'],
            cursor="hand2"
        )
        self.register_link.pack(side="left")
        self.add_translatable_widget(self.register_link, "register_here")
        self.register_link.bind("<Button-1>", lambda e: self.on_register())

    def refresh_language(self):
        """Refresh all translatable text when language changes - with dynamic alignment"""
        is_rtl = RTLTextHandler.is_rtl()
        
        # Update text for all translatable widgets
        for item in self.translatable_widgets:
            widget = item['widget']
            text_key = item['text_key']
            
            if widget.winfo_exists():
                try:
                    new_text = trd(text_key)
                    widget.configure(text=new_text)
                except Exception as e:
                    print(f"Translation error for {text_key}: {e}")
        
        # Update label anchors for proper alignment
        if self.username_label:
            if is_rtl:
                self.username_label.pack_configure(anchor='e')
            else:
                self.username_label.pack_configure(anchor='w')
        
        if self.password_label:
            if is_rtl:
                self.password_label.pack_configure(anchor='e')
            else:
                self.password_label.pack_configure(anchor='w')
        
        # CRITICAL: Force refresh alignment for ALL widgets
        refresh_all_widgets_alignment(self)
        
        # Update entry placeholders
        if hasattrd(self, 'username_entry'):
            try:
                self.username_entry.configure(placeholder_text=trd("enter_username"))
            except:
                pass
        
        if hasattrd(self, 'password_entry'):
            try:
                self.password_entry.configure(placeholder_text=trd("enter_password"))
            except:
                pass
        
        # Force UI update
        self.update_idletasks()

    def manual_login(self):
        """Handle manual login with username and password"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            show_toast(self, trd("enter_username") + " / " + trd("enter_password"), "error")
            return

        # Hash password
        hashed_password = hashlib.sha256(password.encode()).hexdigest()

        # Verify credentials
        user = db.verify_user(username, hashed_password)

        if user:
            show_toast(self, f"{trd('welcome')}, {user['name']}!", "success")
            self.after(1500, lambda: self.on_success(user))
        else:
            show_toast(self, trd("error"), "error")

    def face_login_thread(self):
        """Start face login in separate thread"""
        self.face_login_btn.configure(state="disabled", text=trd("loading"))
        self.login_btn.configure(state="disabled")
        threading.Thread(target=self.face_login, daemon=True).start()

    def face_login(self):
        """Handle face-based login"""
        try:
            users = db.get_all_users()

            if not users:
                self.after(0, self.update_face_login_status, False, trd("error"))
                return

            database_embeddings = {}
            for user in users:
                if user['face_embedding']:
                    try:
                        embedding = json.loads(user['face_embedding'])
                        database_embeddings[user['username']] = embedding
                    except:
                        pass

            if not database_embeddings:
                self.after(0, self.update_face_login_status, False, trd("face_not_detected"))
                return

            import cv2
            cap = config.open_camera()
            
            if not cap.isOpened():
                self.after(0, self.update_face_login_status, False, trd("error"))
                return
            
            self.after(0, self.update_face_login_status, False, trd("looking_at_camera"))
            
            ret = False
            frame = None
            import time
            for _ in range(10):
                ret, frame = cap.read()
                if ret:
                    break
                time.sleep(0.1)

            cap.release()
            
            if not ret or frame is None:
                self.after(0, self.update_face_login_status, False, trd("error"))
                return
            
            embedding = face_recognizer.generate_embedding(frame)
            
            if embedding is None:
                self.after(0, self.update_face_login_status, False, trd("face_not_detected"))
                return
            
            matched_username, distance = face_recognizer.find_matching_face(embedding, database_embeddings)

            if matched_username:
                user = next((u for u in users if u['username'] == matched_username), None)
                if user:
                    self.after(0, self.update_face_login_status, True, f"{trd('welcome')}, {user['name']}!", user)
                else:
                    self.after(0, self.update_face_login_status, False, trd("error"))
            else:
                self.after(0, self.update_face_login_status, False, trd("face_not_recognized"))

        except Exception as e:
            self.after(0, self.update_face_login_status, False, f"{trd('error')}: {strd(e)}")

    def update_face_login_status(self, success, message, user=None):
        """Update face login status"""
        self.face_login_btn.configure(state="normal", text=trd("login_with_face"))
        self.login_btn.configure(state="normal")

        if success and user:
            show_toast(self, message, "success")
            self.after(1500, lambda: self.on_success(user))
        else:
            show_toast(self, message, "error")
            
    def fingerprint_login_thread(self):
        self.fingerprint_login_btn.configure(
            state="disabled",
            text=trd("loading")
        )
        self.login_btn.configure(state="disabled")
        self.face_login_btn.configure(state="disabled")

        threading.Thread(
            target=self.fingerprint_login,
            daemon=True
        ).start()

    def fingerprint_login(self):
        try:
            self.after(
                0,
                lambda: show_toast(
                    self,
                    trd("place_finger"),
                    "info"
                )
            )

            fingerprint_id = fingerprint_module.read_fingerprint_id()

            if fingerprint_id is None:
                self.after(
                    0,
                    lambda: self.update_fingerprint_login_status(
                        False,
                        trd("error")
                    )
                )
                return

            users = db.get_all_users()

            for user in users:
                if user.get("fingerprint_id") == fingerprint_id:
                    self.after(
                        0,
                        lambda u=user: self.update_fingerprint_login_status(
                            True,
                            f"{trd('welcome')}, {u['name']}!",
                            u
                        )
                    )
                    return

            self.after(
                0,
                lambda: self.update_fingerprint_login_status(
                    False,
                    trd("error")
                )
            )

        except Exception as e:
            self.after(
                0,
                lambda err=strd(e): self.update_fingerprint_login_status(
                    False,
                    f"{trd('error')}: {err}"
                )
            )

    def update_fingerprint_login_status(self, success, message, user=None):
        self.fingerprint_login_btn.configure(
            state="normal",
            text=trd("login_with_fingerprint")
        )
        self.login_btn.configure(state="normal")
        self.face_login_btn.configure(state="normal")

        if success and user:
            show_toast(self, message, "success")
            self.after(1500, lambda: self.on_success(user))
        else:
            show_toast(self, message, "error")


def show_login_window(on_success, on_register):
    """Show login window"""
    window = ctk.CTk()
    window.title(f"{APP_TITLE} - {trd('login')}")
    center_window(window, 600, 700)
    window.minsize(500, 650)
    window.resizable(True, True)

    LoginPage(window, on_success, on_register).pack(fill="both", expand=True)

    window.mainloop()