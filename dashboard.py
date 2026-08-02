# dashboard.py - Complete with RTL and translation support

import customtkinter as ctk
from datetime import datetime
import threading
import json
import os
import cv2
from config import COLORS, APP_TITLE, IMAGES_PATH, CAMERA_INDEX
from utils import show_toast, get_display_date, get_display_time
from calendar_utils import format_full_date, format_display_time
from student import StudentManagement
from attendance import AttendanceModule
from face_recognition_module import face_recognizer
from palm_recognition_module import palm_recognizer
from iris_recognition_module import IrisRecognizer
from db import db
from fingerprint_module import fingerprint_module
from tkinter import messagebox
from languages import tr, trd, lang
from base_page import BasePage
from rtl_widgets import RTLTextHandler


class Dashboard(BasePage):
    """Main dashboard interface with full RTL and translation support"""

    def __init__(self, parent, user_data, on_logout):
        super().__init__(parent, fg_color=COLORS['bg_light'])
        self.parent = parent
        self.user_data = user_data
        self.user_role = user_data.get("role", "admin")
        self.on_logout = on_logout
        self.current_frame = None

        # Attendance control flags
        self.fingerprint_running = False
        self.face_recognition_running = False
        self.fingerprint_stop_event = threading.Event()
        self.face_stop_event = threading.Event()
        
        self.iris_recognizer= IrisRecognizer()
        
        # Track current view for language refresh
        self._current_view = None
        self.stats_cards = []
        
        # Store navigation buttons for language refresh
        self.nav_buttons = []
        self.logout_button = None
        self.role_label = None
        self.welcome_label = None
        self.dashboard_title = None
        self.graph_title = None

        self.create_ui()
        self.show_home()
        self.update_clock()

    def register_translatable_widgets(self):
        """Register all widgets that need translation"""
        pass

    def create_ui(self):
        """Create dashboard UI with RTL support"""
        # Determine RTL orientation for sidebar
        sidebar_side = "left" if not RTLTextHandler.is_rtl() else "right"
        
        # Sidebar
        self.sidebar = ctk.CTkFrame(
            self,
            fg_color=COLORS['dark'],
            width=250,
            corner_radius=0
        )
        self.sidebar.pack(side=sidebar_side, fill="y")
        self.sidebar.pack_propagate(False)

        # Logo/Title
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color=COLORS['primary'], height=100)
        logo_frame.pack(fill="x", padx=10, pady=(10, 20))

        ctk.CTkLabel(
            logo_frame,
            text="🎓",
            font=("Roboto", 40)
        ).pack(pady=(10, 0))

        self.app_title_label = ctk.CTkLabel(
            logo_frame,
            text=trd("app_title"),
            font=("Roboto", 14, "bold"),
            text_color="white",
            justify="right" if RTLTextHandler.is_rtl() else "left"
        )

        self.app_title_label.pack(pady=(0, 10))

        # User info
        user_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        user_frame.pack(
            fill="x",
            padx=15,
            pady=(0, 30),
            anchor="e" if RTLTextHandler.is_rtl() else "w"
        )

        self.welcome_label = ctk.CTkLabel(
            user_frame,
            text=trd("welcome") + ",",
            font=("Roboto", 11),
            text_color="gray"
        )
        self.welcome_label.pack(
            fill="x",
            anchor="e" if RTLTextHandler.is_rtl() else "w"
        )

        self.user_name_label = ctk.CTkLabel(
            user_frame,
            text=self.user_data['name'],
            font=("Roboto", 15, "bold"),
            text_color="white",
            justify="right" if RTLTextHandler.is_rtl() else "left"
        )

        self.user_name_label.pack(
            fill="x",
            anchor="e" if RTLTextHandler.is_rtl() else "w"
        )

        role_text = trd("role_super_admin") if self.user_role == "super_admin" else trd("role_admin")

        self.role_label = ctk.CTkLabel(
            user_frame,
            text=f"{trd('role')}: {role_text}",
            font=("Roboto", 12, "bold"),
            text_color="#fbbf24" if self.user_role == "super_admin" else "#93c5fd"
        )
        self.role_label.pack(
            fill="x",
            anchor="e" if RTLTextHandler.is_rtl() else "w",
            pady=(4, 0)
        )
        # Navigation buttons with translated text
        nav_items = [
            ("🏠", "dashboard", self.show_home, COLORS['primary']),
            ("👥", "student_management", self.show_students, COLORS['primary']),
            ("📸", "mark_attendance", self.open_attendance_menu, COLORS['primary']),
            ("📊", "attendance_report", self.show_attendance, COLORS['primary']),
        ]

        if self.user_role == "super_admin":
            nav_items.extend([
                ("🛡️", "manage_admins", self.show_manage_admins, COLORS['primary']),
                ("⚙️", "system_overview", self.show_system_overview, COLORS['primary']),
            ])
        # Scrollable menu area
        self.menu_scroll = ctk.CTkScrollableFrame(
            self.sidebar,
            fg_color="transparent",
            width=220
        )
        self.menu_scroll.pack(fill="both", expand=True, padx=5, pady=(0, 10))

        self.nav_buttons = []
        for icon, key, command, color in nav_items:
            btn = ctk.CTkButton(
                self.menu_scroll,
                text=f"{trd(key)}  {icon}" if RTLTextHandler.is_rtl() else f"{icon} {trd(key)}",
                font=("Roboto", 14, "bold"),
                fg_color=color,
                hover_color=COLORS['primary'],
                height=50,
                anchor="e" if RTLTextHandler.is_rtl() else "w",
                compound="right" if RTLTextHandler.is_rtl() else "left",
                corner_radius=8,
                command=command
            )
            btn.pack(fill="x", padx=10, pady=5)
            btn._translation_key = key
            self.nav_buttons.append(btn)

        # Logout button
        self.logout_button = ctk.CTkButton(
            self.sidebar,
            text=f"{trd('logout')} 🚪" if RTLTextHandler.is_rtl() else f"🚪 {trd('logout')}",
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            height=45,
            corner_radius=8,
            command=self.logout
        )
        self.logout_button.pack(fill="x", padx=15, pady=15)

        # Main content area
        self.content_area = ctk.CTkFrame(self, fg_color=COLORS['bg_light'])
        self.content_area.pack(side="right" if not RTLTextHandler.is_rtl() else "left", fill="both", expand=True)

    def refresh_language(self):
        """
        In-place language refresh for the Dashboard.
        1. Flip sidebar position (RTL ↔ LTR)
        2. Retranslate all sidebar widgets (labels, nav buttons, logout)
        3. Rebuild the current sub-view so every label and column header is correct
        Called by main.py instead of show_dashboard(), so the user stays on the
        same sub-page and does not lose their current context.
        """
        from translation_helper import WidgetRegistry
        is_rtl = RTLTextHandler.is_rtl()

        # ── 1. Flip sidebar / content-area sides ────────────────────────────
        self.sidebar.pack_forget()
        self.sidebar.pack(side="right" if is_rtl else "left", fill="y")
        self.sidebar.pack_propagate(False)

        self.content_area.pack_forget()
        self.content_area.pack(
            side="left" if is_rtl else "right",
            fill="both", expand=True
        )

        # ── 2. Sidebar labels ───────────────────────────────────────────────
        anchor = "e" if is_rtl else "w"
        justify = "right" if is_rtl else "left"

        if hasattr(self, "app_title_label") and self.app_title_label:
            self.app_title_label.configure(
                text=trd("app_title"), justify=justify, anchor=anchor
            )

        if hasattr(self, "welcome_label") and self.welcome_label:
            self.welcome_label.configure(
                text=trd("welcome") + ",", justify=justify, anchor=anchor
            )

        if hasattr(self, "user_name_label") and self.user_name_label:
            self.user_name_label.configure(justify=justify, anchor=anchor)

        if hasattr(self, "role_label") and self.role_label:
            role_text = (
                trd("role_super_admin")
                if self.user_role == "super_admin"
                else trd("role_admin")
            )
            self.role_label.configure(
                text=f"{trd('role')}: {role_text}",
                justify=justify, anchor=anchor
            )

        # ── 3. Navigation buttons ───────────────────────────────────────────
        nav_keys = [
            "dashboard", "student_management",
            "mark_attendance", "attendance_report"
        ]
        if self.user_role == "super_admin":
            nav_keys.extend(["manage_admins", "system_overview"])
        icons = ["🏠", "👥", "📸", "📊", "🛡️", "⚙️"]

        for i, btn in enumerate(self.nav_buttons):
            if i < len(nav_keys):
                key  = nav_keys[i]
                icon = icons[i]
                if is_rtl:
                    btn.configure(
                        text=f"{trd(key)}  {icon}",
                        anchor="e", compound="right"
                    )
                else:
                    btn.configure(
                        text=f"{icon} {trd(key)}",
                        anchor="w", compound="left"
                    )

        # ── 4. Logout button ────────────────────────────────────────────────
        if hasattr(self, "logout_button") and self.logout_button:
            if is_rtl:
                self.logout_button.configure(
                    text=f"{trd('logout')} 🚪", anchor="e", compound="right"
                )
            else:
                self.logout_button.configure(
                    text=f"🚪 {trd('logout')}", anchor="w", compound="left"
                )

        # ── 5. Rebuild current sub-view (guarantees correct RTL layout) ─────
        view = self._current_view
        if view == "home":
            self.show_home()
        elif view == "students":
            self.show_students()
        elif view == "attendance":
            self.show_attendance()
        elif view == "manage_admins":
            self.show_manage_admins()
        elif view == "system_overview":
            self.show_system_overview()

        # ── 6. WidgetRegistry for any remaining plain widgets ───────────────
        WidgetRegistry.refresh_all()
        self.update_idletasks()

    def clear_content(self):
        """Completely clear the current content page."""

        # Destroy every widget inside the content area.
        # This also removes old canvases and scrollbars created by
        # CTkScrollableFrame during a language refresh.
        if hasattr(self, "content_area") and self.content_area.winfo_exists():
            for widget in self.content_area.winfo_children():
                try:
                    widget.destroy()
                except Exception:
                    pass

        self.current_frame = None

        # Process pending widget-destruction operations before rebuilding.
        self.update_idletasks()
            
    def show_home(self):
        """Show the scrollable home/dashboard page."""
        self._current_view = 'home'
        self.clear_content()

        # Scrollable frame used only for the dashboard page
        self.current_frame = ctk.CTkScrollableFrame(
            self.content_area,
            fg_color="transparent",
            orientation="vertical",
            scrollbar_button_color=COLORS['primary']
        )
        self.current_frame.pack(fill="both", expand=True)

        # Header
        header = ctk.CTkFrame(
            self.current_frame,
            fg_color=COLORS['primary'],
            height=120,
            corner_radius=0
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        header_content = ctk.CTkFrame(
            header,
            fg_color="transparent"
        )
        header_content.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=25
        )

        # Title and date
        left_frame = ctk.CTkFrame(
            header_content,
            fg_color="transparent"
        )
        left_frame.pack(side="left", fill="y")

        self.dashboard_title = ctk.CTkLabel(
            left_frame,
            text=trd("dashboard"),
            font=("Roboto", 28, "bold"),
            text_color="white"
        )
        self.dashboard_title.pack(
            anchor="w" if not RTLTextHandler.is_rtl() else "e"
        )

        self.date_label = ctk.CTkLabel(
            left_frame,
            text=format_full_date(),
            font=("Roboto", 14),
            text_color="white"
        )
        self.date_label.pack(
            anchor="w" if not RTLTextHandler.is_rtl() else "e",
            pady=(5, 0)
        )

        # Clock
        self.clock_label = ctk.CTkLabel(
            header_content,
            text=format_display_time(),
            font=("Roboto", 32, "bold"),
            text_color="white"
        )
        self.clock_label.pack(side="right")

        # Statistics cards
        stats_container = ctk.CTkFrame(
            self.current_frame,
            fg_color="transparent"
        )
        stats_container.pack(
            fill="x",
            padx=30,
            pady=30
        )

        stats = db.get_attendance_stats()

        stats_data = [
            (
                "total_students",
                stats['total_students'],
                COLORS['primary']
            ),
            (
                "present_today",
                stats['present_today'],
                COLORS['success']
            ),
            (
                "absent_today",
                stats['absent_today'],
                COLORS['danger']
            )
        ]

        self.stats_cards = []

        for key, value, color in stats_data:
            card = ctk.CTkFrame(
                stats_container,
                fg_color="white",
                corner_radius=15,
                border_width=2,
                border_color=color
            )
            card.pack(
                side="left",
                fill="both",
                expand=True,
                padx=10
            )

            card_content = ctk.CTkFrame(
                card,
                fg_color="transparent"
            )
            card_content.pack(
                padx=30,
                pady=30
            )

            title_label = ctk.CTkLabel(
                card_content,
                text=trd(key),
                font=("Roboto", 16, "bold"),
                text_color="gray"
            )
            title_label.pack()

            value_label = ctk.CTkLabel(
                card_content,
                text=str(value),
                font=("Roboto", 48, "bold"),
                text_color=color
            )
            value_label.pack(pady=(10, 0))

            self.stats_cards.append({
                'key': key,
                'title_label': title_label,
                'value_label': value_label,
                'current_value': value
            })

        # Attendance graph section
        graph_frame = ctk.CTkFrame(
            self.current_frame,
            fg_color="transparent"
        )
        graph_frame.pack(
            fill="x",
            expand=False,
            padx=30,
            pady=(0, 30)
        )

        self.graph_title = ctk.CTkLabel(
            graph_frame,
            text=trd("attendance_trend"),
            font=("Roboto", 20, "bold"),
            text_color=COLORS['dark']
        )
        self.graph_title.pack(
            anchor="w" if not RTLTextHandler.is_rtl() else "e",
            pady=(0, 20)
        )

        self.create_attendance_graph(graph_frame)
        
        # Always open the dashboard at the top after creation or language change
        def reset_dashboard_scroll():
            try:
                if (
                    self.current_frame is not None
                    and self.current_frame.winfo_exists()
                    and hasattr(self.current_frame, "_parent_canvas")
                ):
                    self.current_frame._parent_canvas.yview_moveto(0)
            except Exception:
                pass

            self.after_idle(reset_dashboard_scroll)
    def show_manage_admins(self):
        """Show safe super-admin admin-management page."""
        self._current_view = 'manage_admins'
        self.clear_content()

        if self.user_role != "super_admin":
            show_toast(self, "Access denied", "error")
            return

        self.current_frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.current_frame.pack(fill="both", expand=True, padx=20, pady=20)

        title_label = ctk.CTkLabel(
            self.current_frame,
            text=f"🛡️ {trd('manage_admins')}",
            font=("Roboto", 24, "bold"),
            text_color=COLORS['dark']
        )
        title_label.pack(anchor="w" if not RTLTextHandler.is_rtl() else "e", pady=(0, 8))

        ctk.CTkLabel(
            self.current_frame,
            text=trd("admin_management_desc"),
            font=("Roboto", 13),
            text_color="gray"
        ).pack(anchor="w" if not RTLTextHandler.is_rtl() else "e", pady=(0, 20))

        top_bar = ctk.CTkFrame(self.current_frame, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 15))

        ctk.CTkButton(
            top_bar,
            text=f"➕ {trd('add_new_admin')}",
            font=("Roboto", 13, "bold"),
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self.open_create_admin
        ).pack(side="left")

        ctk.CTkButton(
            top_bar,
            text=f"🔄 {trd('refresh')}",
            font=("Roboto", 13, "bold"),
            fg_color=COLORS['info'],
            command=self.show_manage_admins
        ).pack(side="left", padx=(10, 0))

        table_frame = ctk.CTkFrame(
            self.current_frame,
            fg_color="white",
            corner_radius=15,
            border_width=2,
            border_color="#7c3aed"
        )
        table_frame.pack(fill="both", expand=True)

        header = ctk.CTkFrame(table_frame, fg_color="#f3e8ff", corner_radius=10)
        header.pack(fill="x", padx=15, pady=(15, 5))

        headers = [
            (trd("admin_name"), 180),
            (trd("admin_username"), 150),
            (trd("role"), 130),
            (trd("Created"), 160),
            (trd("delete_record"), 120),
        ]
        for text, width in headers:
            ctk.CTkLabel(
                header,
                text=text,
                width=width,
                font=("Roboto", 13, "bold"),
                text_color=COLORS['dark'],
                anchor="w" if not RTLTextHandler.is_rtl() else "e"
            ).pack(side="left", padx=8, pady=10)

        admins = db.get_admin_users() or []

        if not admins:
            ctk.CTkLabel(
                table_frame,
                text=trd("no_admins_found"),
                font=("Roboto", 14),
                text_color="gray"
            ).pack(pady=40)
            return

        current_user_id = self.user_data.get("id")

        for admin in admins:
            row = ctk.CTkFrame(table_frame, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=5)

            role_label = trd("role_super_admin") if admin.get("role") == "super_admin" else trd("role_admin")
            created_at = str(admin.get("created_at", ""))[:19]

            values = [
                (admin.get("name", ""), 180),
                (admin.get("username", ""), 150),
                (role_label, 130),
                (created_at, 160),
            ]

            for value, width in values:
                ctk.CTkLabel(
                    row,
                    text=str(value),
                    width=width,
                    font=("Roboto", 13),
                    text_color=COLORS['dark'],
                    anchor="w" if not RTLTextHandler.is_rtl() else "e"
                ).pack(side="left", padx=8, pady=8)

            if int(admin["id"]) == int(current_user_id):
                ctk.CTkLabel(
                    row,
                    text=trd("current_user"),
                    width=120,
                    font=("Roboto", 12, "bold"),
                    text_color=COLORS['success'],
                    anchor="center"
                ).pack(side="left", padx=8, pady=8)
        else:
            action_frame = ctk.CTkFrame(row, fg_color="transparent")
            action_frame.pack(side="left", padx=8, pady=8)

            # EDIT BUTTON
            ctk.CTkButton(
                action_frame,
                text="✏️ Edit",
                width=70,
                fg_color="#f59e0b",
                hover_color="#d97706",
                command=lambda a=admin: self.edit_admin_popup(a)
            ).pack(side="left", padx=(0, 5))

            # DELETE BUTTON
            ctk.CTkButton(
                action_frame,
                text=trd("delete_record"),
                width=80,
                fg_color=COLORS['danger'],
                hover_color="#dc2626",
                command=lambda admin_id=admin["id"], admin_name=admin.get("name", ""):
                    self.confirm_delete_admin(admin_id, admin_name)
            ).pack(side="left")
    def edit_admin_popup(self, admin):
        edit_window = ctk.CTkToplevel(self)
        edit_window.title("Edit Admin")
        edit_window.geometry("420x420")
        edit_window.grab_set()

        name_var = ctk.StringVar(value=admin.get("name", ""))
        username_var = ctk.StringVar(value=admin.get("username", ""))
        role_var = ctk.StringVar(value=admin.get("role", ""))
        password_var = ctk.StringVar()  # empty for security

        frame = ctk.CTkFrame(edit_window)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(frame, text="Name").pack(anchor="w")
        ctk.CTkEntry(frame, textvariable=name_var).pack(fill="x", pady=5)

        ctk.CTkLabel(frame, text="Username").pack(anchor="w")
        ctk.CTkEntry(frame, textvariable=username_var).pack(fill="x", pady=5)

        ctk.CTkLabel(frame, text="Role").pack(anchor="w")
        ctk.CTkEntry(frame, textvariable=role_var).pack(fill="x", pady=5)

        # ✅ NEW PASSWORD FIELD
        ctk.CTkLabel(frame, text="New Password (leave empty if no change)").pack(anchor="w")
        ctk.CTkEntry(frame, textvariable=password_var, show="*").pack(fill="x", pady=5)

        def update():
            password = password_var.get().strip()

            success = db.update_admin(
                admin["id"],
                name_var.get(),
                username_var.get(),
                role_var.get(),
                password if password else None
            )

            if success:
                show_toast(self, "Admin updated", "success")
                edit_window.destroy()
                self.show_manage_admins()

        ctk.CTkButton(
            frame,
            text="Update",
            fg_color="green",
            command=update
        ).pack(pady=15)
    def open_attendance_menu(self):
        """Open menu for selecting attendance method"""
        import customtkinter as ctk

        menu = ctk.CTkToplevel(self)
        menu.title(trd("select_attendance_method"))
        menu.geometry("400x380")
        menu.grab_set()

        frame = ctk.CTkFrame(menu)
        frame.pack(expand=True, fill="both", padx=20, pady=20)

        ctk.CTkLabel(frame, text=trd("choose_method"), font=("Roboto", 18, "bold")).pack(pady=10)

        # Face button
        ctk.CTkButton(
            frame,
            text=f"📸 {trd('face_recognition')}",
            command=lambda: [menu.destroy(), self.start_face_recognition()]
        ).pack(fill="x", pady=5)

        # Fingerprint button
        ctk.CTkButton(
            frame,
            text=f"🔑 {trd('fingerprint')}",
            command=lambda: [menu.destroy(), self.start_fingerprint_attendance()]
        ).pack(fill="x", pady=5)

        # Palm (test only)
        ctk.CTkButton(
            frame,
            text=f"🖐 {trd('palm_test')}",
            command=lambda: [menu.destroy(), self.start_palm_test()]
        ).pack(fill="x", pady=5)

        # Iris (test only)
        ctk.CTkButton(
            frame,
            text=f"👁 {trd('iris_test')}",
            command=lambda: [menu.destroy(), self.start_iris_test()]
        ).pack(fill="x", pady=5)
        
        # Stop button
        ctk.CTkButton(
            frame,
            text=f"🛑 {trd('stop_attendance')}",
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=lambda: [self.stop_all_attendance(), menu.destroy()]
        ).pack(fill="x", pady=(15, 5))

    def stop_all_attendance(self):
        """Stop face and fingerprint attendance processes independently."""

        stopped_any_process = False

        if self.fingerprint_running:
            stopped_any_process = True
            self.fingerprint_stop_event.set()
            self.fingerprint_running = False

            if hasattr(self, "fingerprint_control_window"):
                try:
                    if (
                        self.fingerprint_control_window is not None
                        and self.fingerprint_control_window.winfo_exists()
                    ):
                        self.fingerprint_control_window.destroy()
                except Exception:
                    pass

            self.fingerprint_control_window = None

        if self.face_recognition_running:
            stopped_any_process = True
            self.face_stop_event.set()
            self.face_recognition_running = False

            if hasattr(self, "face_control_window"):
                try:
                    if (
                        self.face_control_window is not None
                        and self.face_control_window.winfo_exists()
                    ):
                        self.face_control_window.destroy()
                except Exception:
                    pass

            self.face_control_window = None

        if stopped_any_process:
            show_toast(
                self,
                trd("attendance_stopped"),
                "info"
            )
        else:
            show_toast(
                self,
                trd("no_process_running"),
                "warning"
            )
            
    def refresh_dashboard_stats(self):
        """Refresh dashboard cards without rebuilding the current page."""

        if self._current_view != "home":
            return

        try:
            stats = db.get_attendance_stats()

            values = {
                "total_students": stats["total_students"],
                "present_today": stats["present_today"],
                "absent_today": stats["absent_today"]
            }

            for card in self.stats_cards:
                key = card["key"]

                if key in values:
                    new_value = values[key]
                    card["value_label"].configure(
                        text=str(new_value)
                    )
                    card["current_value"] = new_value

        except Exception as error:
            print(f"Dashboard statistics refresh error: {error}")

    def start_fingerprint_attendance(self):
        """Start fingerprint attendance independently in a background thread."""

        if self.fingerprint_running:
            show_toast(
                self,
                trd("fingerprint_already_running"),
                "warning"
            )
            return

        self.fingerprint_stop_event.clear()
        self.fingerprint_running = True

        # Tkinter window must be created on the main UI thread
        self.show_fingerprint_control_window()

        fingerprint_thread = threading.Thread(
            target=self.run_fingerprint_attendance,
            daemon=True,
            name="FingerprintAttendanceThread"
        )
        fingerprint_thread.start()

    def show_fingerprint_control_window(self):
        """Show small window with stop button for fingerprint attendance"""
        control_window = ctk.CTkToplevel(self)
        control_window.title(trd("fingerprint_attendance"))
        control_window.geometry("300x150")
        control_window.resizable(False, False)
        control_window.grab_set()
        control_window.transient(self)
        
        self.fingerprint_control_window = control_window
        
        frame = ctk.CTkFrame(control_window, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(
            frame,
            text=f"🔑 {trd('fingerprint_attendance')}",
            font=("Roboto", 18, "bold"),
            text_color=COLORS['success']
        ).pack(pady=(0, 10))
        
        ctk.CTkLabel(
            frame,
            text=trd("waiting_fingerprint"),
            font=("Roboto", 12),
            text_color="gray"
        ).pack(pady=(0, 20))
        
        def stop_and_close():
            self.fingerprint_running = False
            self.fingerprint_stop_event.set()
            control_window.destroy()
            show_toast(self, trd("fingerprint_stopped"), "info")
        
        ctk.CTkButton(
            frame,
            text=f"🛑 {trd('stop')}",
            width=200,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=stop_and_close
        ).pack()
        
        def on_close():
            self.fingerprint_running = False
            self.fingerprint_stop_event.set()
            control_window.destroy()
        
        control_window.protocol("WM_DELETE_WINDOW", on_close)

    def run_fingerprint_attendance(self):
        """Continuously scan fingerprints and mark attendance"""
        self.after(0, lambda: show_toast(self, trd("fingerprint_started"), "info"))

        while self.fingerprint_running:
            if self.fingerprint_stop_event.is_set():
                break
                
            try:
                fingerprint_id = fingerprint_module.read_fingerprint_id()

                if fingerprint_id is None:
                    continue

                students = db.get_all_students()
                matched_student = None

                for student in students:
                    if student.get("fingerprint_id") == fingerprint_id:
                        matched_student = student
                        break

                if not matched_student:
                    self.after(
                        0,
                        lambda fid=fingerprint_id: show_toast(
                            self,
                            f"{trd('no_student_for_fingerprint')} {fid}",
                            "error"
                        )
                    )
                    continue

                admin_id, admin_name = self.get_logged_in_admin_info()
                success, msg = db.mark_attendance(
                    matched_student["student_id"],
                    matched_student["name"],
                    matched_student["department"],
                    datetime.now().date(),
                    datetime.now().time(),
                    method="Fingerprint",
                    admin_id=admin_id,
                    admin_name=admin_name,
                    attendance_image_path=None
                )

                if success:
                    self.after(
                        0,
                        lambda name=matched_student["name"]: show_toast(
                            self,
                            f"{trd('attendance_marked_for')} {name}",
                            "success"
                        )
                    )

                    if hasattr(self.current_frame, "load_attendance"):
                        self.after(0, self.current_frame.load_attendance)

                    self.after(0, self.refresh_dashboard_stats)
                else:
                    self.after(
                        0,
                        lambda message=msg: show_toast(self, message, "warning")
                    )

            except Exception as e:
                self.after(
                    0,
                    lambda err=str(e): show_toast(
                        self,
                        f"{trd('fingerprint_error')}: {err}",
                        "error"
                    )
                )
                self.fingerprint_running = False
                break
        
        if hasattr(self, 'fingerprint_control_window'):
            try:
                self.fingerprint_control_window.destroy()
            except:
                pass
        
        self.fingerprint_running = False
        self.after(0, lambda: show_toast(self, trd("fingerprint_stopped"), "info"))

    def show_face_control_window(self):
        """Show a non-modal control window for face recognition."""

        # Do not create another control window if one already exists
        if (
            hasattr(self, "face_control_window")
            and self.face_control_window is not None
        ):
            try:
                if self.face_control_window.winfo_exists():
                    self.face_control_window.lift()
                    return
            except Exception:
                pass

        control_window = ctk.CTkToplevel(self)
        control_window.title(trd("face_recognition"))
        control_window.geometry("320x170")
        control_window.resizable(False, False)
        control_window.transient(self)

        # IMPORTANT:
        # Do not use grab_set().
        # The dashboard must remain clickable so fingerprint can start too.

        self.face_control_window = control_window

        frame = ctk.CTkFrame(
            control_window,
            fg_color=COLORS["bg_light"]
        )
        frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=20
        )

        ctk.CTkLabel(
            frame,
            text=f"📸 {trd('face_recognition')}",
            font=("Roboto", 18, "bold"),
            text_color=COLORS["success"]
        ).pack(pady=(0, 10))

        ctk.CTkLabel(
            frame,
            text=trd("camera_active"),
            font=("Roboto", 12),
            text_color="gray"
        ).pack(pady=(0, 20))

        def stop_and_close():
            self.face_stop_event.set()
            self.face_recognition_running = False

            try:
                control_window.destroy()
            except Exception:
                pass

            self.face_control_window = None
            show_toast(self, trd("face_stopped"), "info")

        ctk.CTkButton(
            frame,
            text=f"🛑 {trd('stop')}",
            width=200,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS["danger"],
            hover_color="#dc2626",
            command=stop_and_close
        ).pack()

        control_window.protocol("WM_DELETE_WINDOW", stop_and_close)


    def create_attendance_graph(self, parent):
        """Attendance graph with horizontal scrolling and full height."""

        import customtkinter as ctk
        import tkinter as tk
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        from matplotlib.figure import Figure
        from calendar_utils import (
            format_short_date,
            shape_for_matplotlib,
            matplotlib_font_family,
            to_eastern_digits,
        )

        trend_data = db.get_attendance_trend(days=7)

        if not trend_data:
            ctk.CTkLabel(
                parent,
                text=trd("no_attendance_data"),
                font=("Roboto", 14),
                text_color="gray"
            ).pack(pady=50)
            return

        dates = [item["date"] for item in trend_data]
        counts = [item["count"] for item in trend_data]
        percentages = [item["percentage"] for item in trend_data]

        is_rtl = RTLTextHandler.is_rtl()
        fam = matplotlib_font_family()

        n = len(dates)

        # ==========================================
        # OUTER FRAME
        # ==========================================
        outer_frame = ctk.CTkFrame(
            parent,
            fg_color="white",
            corner_radius=15,
            border_width=2,
            border_color=COLORS["primary"],
            height=700
        )
        outer_frame.pack(
            fill="x",
            expand=False,
            padx=10,
            pady=10
        )

        outer_frame.pack_propagate(False)

        # ==========================================
        # CHART HOLDER
        # ==========================================
        chart_holder = ctk.CTkFrame(
            outer_frame,
            fg_color="white"
        )
        chart_holder.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        # ==========================================
        # CANVAS
        # ==========================================
        scroll_canvas = tk.Canvas(
            chart_holder,
            bg="white",
            highlightthickness=0,
            height=620
        )

        scroll_canvas.pack(
            fill="both",
            expand=True,
            side="top"
        )

        h_scrollbar = ctk.CTkScrollbar(
            chart_holder,
            orientation="horizontal",
            command=scroll_canvas.xview
        )

        h_scrollbar.pack(
            fill="x",
            side="bottom"
        )

        scroll_canvas.configure(
            xscrollcommand=h_scrollbar.set
        )

        # ==========================================
        # FIGURE
        # ==========================================
        width_in = max(10, n * 1.5)

        fig = Figure(
            figsize=(width_in, 6.5),
            dpi=100
        )

        ax = fig.add_subplot(111)

        x = list(range(n))

        ax.plot(
            x,
            counts,
            marker="o",
            linewidth=3,
            markersize=8,
            color="#22C55E"
        )

        ax.fill_between(
            x,
            counts,
            alpha=0.2,
            color="#22C55E"
        )

        # ==========================================
        # LABELS ON POINTS
        # ==========================================
        for xi, count, pct in zip(x, counts, percentages):

            label = f"{count}\n({pct}%)"

            if is_rtl:
                label = to_eastern_digits(label)

            ax.annotate(
                label,
                (xi, count),
                xytext=(0, 10),
                textcoords="offset points",
                ha="center",
                fontsize=9,
                fontfamily=fam
            )

        # ==========================================
        # TITLES
        # ==========================================
        ax.set_title(
            shape_for_matplotlib(
                tr("daily_attendance_tracking")
            ),
            fontsize=16,
            fontweight="bold",
            pad=20,
            fontfamily=fam
        )

        ax.set_xlabel(
            shape_for_matplotlib(
                tr("date")
            ),
            fontsize=11,
            fontfamily=fam
        )

        ax.set_ylabel(
            shape_for_matplotlib(
                tr("students_present")
            ),
            fontsize=11,
            fontfamily=fam
        )

        # ==========================================
        # X AXIS LABELS
        # ==========================================
        ax.set_xticks(x)

        ax.set_xticklabels(
            [
                shape_for_matplotlib(
                    format_short_date(d)
                )
                for d in dates
            ],
            rotation=45,
            ha="right",
            fontsize=10,
            fontfamily=fam
        )

        # ==========================================
        # GRID
        # ==========================================
        ax.grid(
            True,
            axis="y",
            linestyle="--",
            alpha=0.3
        )

        ax.set_ylim(bottom=0)

        fig.subplots_adjust(
            left=0.10,
            right=0.98,
            bottom=0.20,
            top=0.90
        )

        # ==========================================
        # EMBED FIGURE
        # ==========================================
        chart_canvas = FigureCanvasTkAgg(
            fig,
            master=scroll_canvas
        )

        chart_canvas.draw()

        chart_widget = chart_canvas.get_tk_widget()

        chart_widget.configure(
            height=650
        )

        scroll_canvas.create_window(
            (0, 0),
            window=chart_widget,
            anchor="nw"
        )

        # ==========================================
        # UPDATE SCROLL REGION
        # ==========================================
        def update_scroll_region(event=None):
            scroll_canvas.configure(
                scrollregion=scroll_canvas.bbox("all")
            )

        chart_widget.bind(
            "<Configure>",
            update_scroll_region
        )

        self.after(
            100,
            update_scroll_region
        )

        # ==========================================
        # AUTO SCROLL TO END
        # ==========================================
        self.after(
            200,
            lambda: scroll_canvas.xview_moveto(1.0)
        )

        # ==========================================
        # SHIFT + MOUSEWHEEL = HORIZONTAL SCROLL
        # ==========================================
        def on_shift_mousewheel(event):
            scroll_canvas.xview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

        scroll_canvas.bind(
            "<Enter>",
            lambda e: scroll_canvas.bind_all(
                "<Shift-MouseWheel>",
                on_shift_mousewheel
            )
        )

        scroll_canvas.bind(
            "<Leave>",
            lambda e: scroll_canvas.unbind_all(
                "<Shift-MouseWheel>"
            )
        )
    def update_clock(self):
        """Update clock every second"""
        try:
            if hasattr(self, 'clock_label') and self.clock_label.winfo_exists():
                #self.clock_label.configure(text=get_display_time())
                self.clock_label.configure(text=format_display_time())
            if hasattr(self, 'date_label') and self.date_label.winfo_exists():
                #self.date_label.configure(text=get_display_date())
                self.date_label.configure(text=format_full_date())
            self.after(1000, self.update_clock)
        except:
            pass

    def show_students(self):
        """Show student management"""
        self._current_view = 'students'
        self.clear_content()
        self.current_frame = StudentManagement(self.content_area)
        self.current_frame.pack(fill="both", expand=True)

    def show_attendance(self):
        """Show attendance records"""
        self._current_view = 'attendance'
        self.clear_content()
        self.current_frame = AttendanceModule(self.content_area, self.user_data)
        self.current_frame.pack(fill="both", expand=True)

    def get_logged_in_admin_info(self):
        """Return current admin id and display name for reports"""
        admin_id = self.user_data.get("id")
        admin_name = self.user_data.get("name") or self.user_data.get("username") or "Unknown Admin"
        return admin_id, admin_name

    def save_attendance_image(self, student_id, frame):
        """Save live camera image captured at attendance time"""
        if frame is None:
            return None

        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            folder = os.path.join(IMAGES_PATH, "attendance", str(student_id))
            os.makedirs(folder, exist_ok=True)
            image_path = os.path.join(folder, f"{timestamp}.jpg")
            cv2.imwrite(image_path, frame)
            return image_path
        except Exception as e:
            print(f"Attendance image save error: {e}")
            return None

    def start_face_recognition(self):
        """Confirm and start face recognition independently."""

        if self.face_recognition_running:
            show_toast(
                self,
                trd("face_already_running"),
                "warning"
            )

            if hasattr(self, "face_control_window"):
                try:
                    if (
                        self.face_control_window is not None
                        and self.face_control_window.winfo_exists()
                    ):
                        self.face_control_window.lift()
                        self.face_control_window.focus_force()
                except Exception:
                    pass

            return

        confirm_window = ctk.CTkToplevel(self)
        confirm_window.title(trd("mark_attendance"))
        confirm_window.geometry("450x200")
        confirm_window.resizable(False, False)
        confirm_window.grab_set()
        confirm_window.transient(self)

        confirm_window.update_idletasks()

        width = confirm_window.winfo_width()
        height = confirm_window.winfo_height()

        x = (
            confirm_window.winfo_screenwidth() // 2
        ) - (width // 2)

        y = (
            confirm_window.winfo_screenheight() // 2
        ) - (height // 2)

        confirm_window.geometry(
            f"{width}x{height}+{x}+{y}"
        )

        frame = ctk.CTkFrame(
            confirm_window,
            fg_color=COLORS["bg_light"]
        )
        frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=20
        )

        ctk.CTkLabel(
            frame,
            text=f"📸 {trd('start_face_recognition')}?",
            font=("Roboto", 20, "bold"),
            text_color=COLORS["primary"]
        ).pack(pady=(10, 15))

        ctk.CTkLabel(
            frame,
            text=trd("camera_will_open"),
            font=("Roboto", 13),
            text_color="gray",
            wraplength=400
        ).pack(pady=(0, 20))

        button_frame = ctk.CTkFrame(
            frame,
            fg_color="transparent"
        )
        button_frame.pack()

        def start_recognition():
            try:
                self._display_size = (
                    self.winfo_screenwidth() // 2,
                    self.winfo_screenheight() // 2
                )
            except Exception:
                self._display_size = None

            try:
                confirm_window.grab_release()
            except Exception:
                pass

            confirm_window.destroy()

            self.face_stop_event.clear()
            self.face_recognition_running = True

            # Open exactly one face control window
            self.show_face_control_window()

            face_thread = threading.Thread(
                target=self.run_face_recognition,
                daemon=True,
                name="FaceAttendanceThread"
            )
            face_thread.start()

        def cancel_recognition():
            try:
                confirm_window.grab_release()
            except Exception:
                pass

            confirm_window.destroy()

        ctk.CTkButton(
            button_frame,
            text=f"✅ {trd('start')}",
            width=150,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS["success"],
            hover_color=COLORS["info"],
            command=start_recognition
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_frame,
            text=f"❌ {trd('cancel')}",
            width=150,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS["danger"],
            hover_color="#dc2626",
            command=cancel_recognition
        ).pack(side="left")

        confirm_window.protocol(
            "WM_DELETE_WINDOW",
            cancel_recognition
        )

    def run_face_recognition(self):
        """Run face recognition in its own background thread."""

        try:
            database_students = db.get_all_student_embeddings_advanced()

            if not database_students:
                self.after(
                    0,
                    lambda: show_toast(
                        self,
                        trd("no_students_registered"),
                        "warning"
                    )
                )
                return

            def mark_attendance_callback(student_id, frame=None):
                if self.face_stop_event.is_set():
                    return False

                student_data = database_students.get(student_id)

                if not student_data:
                    return False

                admin_id, admin_name = self.get_logged_in_admin_info()

                attendance_image_path = self.save_attendance_image(
                    student_id,
                    frame
                )

                success, message = db.mark_attendance(
                    student_id,
                    student_data["name"],
                    student_data["department"],
                    datetime.now().date(),
                    datetime.now().time(),
                    method="Face",
                    admin_id=admin_id,
                    admin_name=admin_name,
                    attendance_image_path=attendance_image_path
                )

                if success:
                    student_name = student_data["name"]

                    self.after(
                        0,
                        lambda name=student_name: show_toast(
                            self,
                            f"{trd('attendance_marked_for')} {name}",
                            "success"
                        )
                    )

                    return True

                self.after(
                    0,
                    lambda msg=message: show_toast(
                        self,
                        msg,
                        "warning"
                    )
                )

                return False

            marked_count = (
                face_recognizer.detect_and_mark_attendance_with_stop(
                    database_students,
                    mark_attendance_callback,
                    lambda: self.face_stop_event.is_set(),
                    display_size=getattr(
                        self,
                        "_display_size",
                        None
                    )
                )
            )

            if not self.face_stop_event.is_set():
                self.after(
                    0,
                    lambda count=marked_count: show_toast(
                        self,
                        f"{trd('attendance_completed')} {count}",
                        "info"
                    )
                )

        except Exception as error:
            error_message = str(error)

            self.after(
                0,
                lambda msg=error_message: show_toast(
                    self,
                    f"{trd('recognition_error')}: {msg}",
                    "error"
                )
            )

        finally:
            self.face_recognition_running = False
            self.face_stop_event.set()

            def close_face_control():
                if hasattr(self, "face_control_window"):
                    try:
                        if (
                            self.face_control_window is not None
                            and self.face_control_window.winfo_exists()
                        ):
                            self.face_control_window.destroy()
                    except Exception:
                        pass

                self.face_control_window = None

            self.after(0, close_face_control)

    def start_palm_test(self):
        """Open confirmation and start palm recognition in test mode"""
        confirm_window = ctk.CTkToplevel(self)
        confirm_window.title(trd("test_palm"))
        confirm_window.geometry("450x200")
        confirm_window.resizable(False, False)
        confirm_window.grab_set()
        confirm_window.transient(self)

        confirm_window.update_idletasks()
        width = confirm_window.winfo_width()
        height = confirm_window.winfo_height()
        x = (confirm_window.winfo_screenwidth() // 2) - (width // 2)
        y = (confirm_window.winfo_screenheight() // 2) - (height // 2)
        confirm_window.geometry(f"{width}x{height}+{x}+{y}")

        frame = ctk.CTkFrame(confirm_window, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)
    
        ctk.CTkLabel(
            frame,
            text=f"🖐 {trd('start_palm_test')}?",
            font=("Roboto", 20, "bold"),
            text_color="#f59e0b"
        ).pack(pady=(10, 15))

        ctk.CTkLabel(
            frame,
            text=trd("palm_test_description"),
            font=("Roboto", 13),
            text_color="gray",
            wraplength=400
        ).pack(pady=(0, 20))

        button_frame = ctk.CTkFrame(frame, fg_color="transparent")
        button_frame.pack()

        def start_test():
            confirm_window.destroy()
            threading.Thread(target=self.run_palm_test, daemon=True).start()

        ctk.CTkButton(
            button_frame,
            text=f"✅ {trd('start')}",
            width=150,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['success'],
            hover_color=COLORS['info'],
            command=start_test
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_frame,
            text=f"❌ {trd('cancel')}",
            width=150,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=confirm_window.destroy
        ).pack(side="left")

    def run_palm_test(self):
        """Run palm recognition in test mode only"""
        try:
            students = db.get_all_students()

            stored_embeddings = []
            for student in students:
                palm_embedding = student.get("palm_embedding")
                if palm_embedding:
                    try:
                        if isinstance(palm_embedding, str):
                            palm_embedding = json.loads(palm_embedding)

                        stored_embeddings.append({
                            "id": student["student_id"],
                            "name": student["name"],
                            "embedding": palm_embedding
                        })
                    except Exception as e:
                        print("Palm embedding parse error:", e)

            if not stored_embeddings:
                self.after(0, lambda: show_toast(self, trd("no_palm_data"), "warning"))
                return

            match = palm_recognizer.recognize_palm(stored_embeddings)

            if match:
                name = match.get("name", "Unknown")
                self.after(0, lambda: show_toast(self, f"{trd('palm_matched')}: {name}", "success"))
            else:
                self.after(0, lambda: show_toast(self, trd("no_palm_match"), "warning"))

        except Exception as e:
            error_message = str(e)
            self.after(0, lambda msg=error_message: show_toast(self, f"{trd('palm_error')}: {msg}", "error"))

    def start_iris_test(self):
        """Open confirmation and start iris recognition in test mode"""
        confirm_window = ctk.CTkToplevel(self)
        confirm_window.title(trd("test_iris"))
        confirm_window.geometry("450x200")
        confirm_window.resizable(False, False)
        confirm_window.grab_set()
        confirm_window.transient(self)

        confirm_window.update_idletasks()
        width = confirm_window.winfo_width()
        height = confirm_window.winfo_height()
        x = (confirm_window.winfo_screenwidth() // 2) - (width // 2)
        y = (confirm_window.winfo_screenheight() // 2) - (height // 2)
        confirm_window.geometry(f"{width}x{height}+{x}+{y}")

        frame = ctk.CTkFrame(confirm_window, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            frame,
            text=f"👁 {trd('start_iris_test')}?",
            font=("Roboto", 20, "bold"),
            text_color="#8b5cf6"
        ).pack(pady=(10, 15))

        ctk.CTkLabel(
            frame,
            text=trd("iris_test_description"),
            font=("Roboto", 13),
            text_color="gray",
            wraplength=400
        ).pack(pady=(0, 20))

        button_frame = ctk.CTkFrame(frame, fg_color="transparent")
        button_frame.pack()

        def start_test():
            confirm_window.destroy()
            threading.Thread(target=self.run_iris_test, daemon=True).start()

        ctk.CTkButton(
            button_frame,
            text=f"✅ {trd('start')}",
            width=150,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['success'],
            hover_color=COLORS['info'],
            command=start_test
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_frame,
            text=f"❌ {trd('cancel')}",
            width=150,
            height=40,
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=confirm_window.destroy
        ).pack(side="left")
    def run_iris_test(self):
        """Run iris recognition in test mode only."""
        try:
            students = db.get_all_students()

            stored_embeddings = []

            for student in students:
                iris_embedding = student.get("iris_embedding")

                if not iris_embedding:
                    continue

                try:
                    # Database may return the embedding as JSON text
                    if isinstance(iris_embedding, str):
                        iris_embedding = json.loads(iris_embedding)

                    # Ignore invalid or empty embeddings
                    if not isinstance(iris_embedding, (list, tuple)):
                        print(
                            f"Invalid iris embedding for student "
                            f"{student.get('student_id')}"
                        )
                        continue

                    stored_embeddings.append({
                        "id": student["student_id"],
                        "name": student["name"],
                        "embedding": iris_embedding
                    })

                except (json.JSONDecodeError, TypeError, ValueError) as error:
                    print(
                        f"Iris embedding parse error for student "
                        f"{student.get('student_id')}: {error}"
                    )

            if not stored_embeddings:
                self.after(
                    0,
                    lambda: show_toast(
                        self,
                        trd("no_iris_data"),
                        "warning"
                    )
                )
                return

            # Start camera-based iris recognition
            match = self.iris_recognizer.recognize_iris(
                stored_embeddings
            )

            if match:
                name = match.get("name", "Unknown")

                self.after(
                    0,
                    lambda matched_name=name: show_toast(
                        self,
                        f"{trd('iris_matched')}: {matched_name}",
                        "success"
                    )
                )
            else:
                self.after(
                    0,
                    lambda: show_toast(
                        self,
                        trd("no_iris_match"),
                        "warning"
                    )
                )

        except Exception as error:
            error_message = str(error)
            print(f"Iris test error: {error_message}")

            self.after(
                0,
                lambda message=error_message: show_toast(
                    self,
                    f"{trd('iris_error')}: {message}",
                    "error"
                )
            )

    def confirm_delete_admin(self, admin_id, admin_name):
        """Ask confirmation before deleting an admin account."""
        if self.user_role != "super_admin":
            show_toast(self, "Access denied", "error")
            return

        allowed, message = db.can_delete_user(admin_id, self.user_data.get("id"))
        if not allowed:
            show_toast(self, message, "error")
            return

        confirm = ctk.CTkToplevel(self)
        confirm.title(trd("confirm_delete"))
        confirm.geometry("430x220")
        confirm.resizable(False, False)
        confirm.grab_set()
        confirm.transient(self)

        frame = ctk.CTkFrame(confirm, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            frame,
            text=f"⚠️ {trd('confirm_delete')}",
            font=("Roboto", 20, "bold"),
            text_color=COLORS['danger']
        ).pack(pady=(0, 12))

        ctk.CTkLabel(
            frame,
            text=f"{trd('delete_admin_confirmation')} {admin_name}?",
            font=("Roboto", 14),
            text_color=COLORS['dark']
        ).pack(pady=(0, 8))

        ctk.CTkLabel(
            frame,
            text=trd("this_action_cannot_be_undone"),
            font=("Roboto", 12),
            text_color="gray"
        ).pack(pady=(0, 18))

        btn_frame = ctk.CTkFrame(frame, fg_color="transparent")
        btn_frame.pack()

        ctk.CTkButton(
            btn_frame,
            text=trd("yes"),
            width=130,
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=lambda: self.delete_admin(admin_id, confirm)
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame,
            text=trd("no"),
            width=130,
            fg_color="gray",
            command=confirm.destroy
        ).pack(side="left")

    def delete_admin(self, admin_id, confirm_window=None):
        """Delete an admin account safely, including fingerprint template from sensor."""
        if self.user_role != "super_admin":
            show_toast(self, "Access denied", "error")
            return

        allowed, message = db.can_delete_user(admin_id, self.user_data.get("id"))
        if not allowed:
            show_toast(self, message, "error")
            return

        admin_record = db.get_user_by_id(admin_id)
        fingerprint_id = admin_record.get("fingerprint_id") if admin_record else None

        if not fingerprint_module.is_connected():
            show_toast(self, trd("fingerprint_sensor_not_connected"), "error")
            return

        if fingerprint_id is not None:
            deleted_from_sensor = fingerprint_module.delete_fingerprint(fingerprint_id)
            if not deleted_from_sensor:
                show_toast(self, trd("fingerprint_delete_failed"), "error")
                return

        success = db.delete_user_by_id(admin_id, current_user_id=self.user_data.get("id"))

        if success:
            if confirm_window is not None:
                confirm_window.destroy()
            show_toast(self, trd("admin_deleted_successfully"), "success")
            self.show_manage_admins()
        else:
            show_toast(self, trd("delete_failed"), "error")

    def open_create_admin(self):
        """Open register page for super admin to create another admin"""
        if self.user_role != "super_admin":
            show_toast(self, "Access denied", "error")
            return

        self.parent.show_register(return_to_dashboard=True)

    def show_system_overview(self):
        """Show super admin system overview"""
        self._current_view = 'system_overview'
        import config
        from tkinter import messagebox

        self.clear_content()

        # IMPORTANT: current_frame is a normal frame; the scrollable area lives
        # INSIDE it. A CTkScrollableFrame keeps its scrollbar in a separate outer
        # frame, so if current_frame itself were the scrollable frame, destroying
        # it (on every language change) would leave the old scrollbar behind and
        # stack a new one each time. Nesting it here means clear_content() removes
        # everything cleanly.
        self.current_frame = ctk.CTkFrame(self.content_area, fg_color="transparent")
        self.current_frame.pack(fill="both", expand=True, padx=20, pady=20)

        scroll = ctk.CTkScrollableFrame(self.current_frame, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        title_label = ctk.CTkLabel(
            scroll,
            text=f"⚙️ {trd('system_overview')}",
            font=("Roboto", 28, "bold"),
            text_color=COLORS['dark']
        )
        title_label.pack(anchor="w" if not RTLTextHandler.is_rtl() else "e", pady=(0, 20))

        stats = db.get_attendance_stats()
        users = db.get_admin_users()

        cards = [
            (trd("total_students"), stats["total_students"], COLORS["primary"]),
            (trd("present_today"), stats["present_today"], COLORS["success"]),
            (trd("absent_today"), stats["absent_today"], COLORS["danger"]),
            (trd("total_admins"), len(users), "#7c3aed"),
        ]

        cards_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        cards_frame.pack(fill="x")

        for title, value, color in cards:
            card = ctk.CTkFrame(
                cards_frame,
                fg_color="white",
                corner_radius=15,
                border_width=2,
                border_color=color
            )
            card.pack(side="left", fill="both", expand=True, padx=10)

            ctk.CTkLabel(
                card,
                text=title,
                font=("Roboto", 15, "bold"),
                text_color="gray"
            ).pack(pady=(20, 8))

            ctk.CTkLabel(
                card,
                text=str(value),
                font=("Roboto", 34, "bold"),
                text_color=color
            ).pack(pady=(0, 20))

        settings_frame = ctk.CTkFrame(
            scroll,
            fg_color="white",
            corner_radius=15,
            border_width=2,
            border_color="#d1d5db"
        )
        settings_frame.pack(fill="x", padx=10, pady=30)

        # ---- Multi-camera management (handles ALL camera types) ----
        # Super admin can connect USB webcams, RTSP/HTTP IP cameras, phone
        # cameras and video files, then activate/test/edit/delete each one.
        self._build_camera_section(settings_frame)

        # ---- Recognition tuning (super admin only) ----
        # Lets the super admin choose how strict/fast face recognition is by
        # setting MIN_CONFIRMATIONS and RECOGNITION_BUFFER_SIZE. Values are saved
        # to disk and applied the next time recognition is started.
        recognition_frame = ctk.CTkFrame(
            scroll,
            fg_color="white",
            corner_radius=15,
            border_width=2,
            border_color="#d1d5db"
        )
        recognition_frame.pack(fill="x", padx=10, pady=(0, 30))
        self._build_recognition_section(recognition_frame)

    def _build_recognition_section(self, parent):
        """Build the recognition tuning inputs (super admin System Settings).

        Two number inputs let the super admin pick how many confirmations are
        needed and how large the rolling buffer is. Saving validates the values
        and writes them to disk via config.save_recognition_settings().
        """
        import config

        inner = ctk.CTkFrame(parent, fg_color="transparent")
        inner.pack(fill="x", padx=25, pady=25)

        anchor_side = "w" if not RTLTextHandler.is_rtl() else "e"

        title = ctk.CTkLabel(
            inner,
            text=trd('recognition_settings_title'),
            font=("Roboto", 20, "bold"),
            text_color=COLORS['dark']
        )
        title.pack(anchor=anchor_side, pady=(0, 4))

        hint = ctk.CTkLabel(
            inner,
            text=trd("recognition_help"),
            font=("Roboto", 12),
            text_color="gray",
            justify="left",
            wraplength=700
        )
        hint.pack(anchor=anchor_side, pady=(0, 15))

        # Min confirmations input
        ctk.CTkLabel(
            inner,
            text=trd("min_confirmations_label"),
            font=("Roboto", 13, "bold")
        ).pack(anchor=anchor_side, pady=(0, 4))

        min_entry = ctk.CTkEntry(inner, width=120, height=38, font=("Roboto", 13))
        min_entry.insert(0, str(config.MIN_CONFIRMATIONS))
        min_entry.pack(anchor=anchor_side, pady=(0, 12))

        # Recognition buffer size input
        ctk.CTkLabel(
            inner,
            text=trd("buffer_size_label"),
            font=("Roboto", 13, "bold")
        ).pack(anchor=anchor_side, pady=(0, 4))

        buffer_entry = ctk.CTkEntry(inner, width=120, height=38, font=("Roboto", 13))
        buffer_entry.insert(0, str(config.RECOGNITION_BUFFER_SIZE))
        buffer_entry.pack(anchor=anchor_side, pady=(0, 18))

        def do_save():
            mc_raw = min_entry.get().strip()
            bf_raw = buffer_entry.get().strip()

            # Validate here so messages can be translated; config.save_recognition_settings
            # re-validates as a safety net.
            if not mc_raw.isdigit() or not bf_raw.isdigit():
                show_toast(self, trd("recognition_whole_numbers"), "error")
                return

            mc = int(mc_raw)
            bf = int(bf_raw)

            if mc < 1 or bf < 1:
                show_toast(self, trd("recognition_min_one"), "error")
                return

            if mc > bf:
                show_toast(self, trd("recognition_min_le_buffer"), "error")
                return

            try:
                config.save_recognition_settings(mc, bf)
            except ValueError:
                show_toast(self, trd("recognition_min_le_buffer"), "error")
                return

            show_toast(self, trd("recognition_saved"), "success")

        ctk.CTkButton(
            inner,
            text=trd("save_settings"),
            width=160,
            height=42,
            font=("Roboto", 14, "bold"),
            fg_color="#10b981",
            hover_color="#059669",
            text_color="white",
            command=do_save
        ).pack(anchor=anchor_side)

    def _mask_source(self, src):
        """Return a display-friendly source string with any password masked."""
        s = str(src)
        if "://" in s and "@" in s:
            try:
                scheme, rest = s.split("://", 1)
                creds, host = rest.split("@", 1)
                if ":" in creds:
                    user = creds.split(":", 1)[0]
                    creds = f"{user}:****"
                return f"{scheme}://{creds}@{host}"
            except Exception:
                return s
        return s

    def _build_camera_section(self, parent):
        """Build the multi-camera management UI (handles ALL camera types)."""
        is_rtl = RTLTextHandler.is_rtl()

        header = ctk.CTkFrame(parent, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))

        ctk.CTkLabel(
            header,
            text=f"📷 {trd('connected_cameras')}",
            font=("Roboto", 22, "bold"),
            text_color="black"
        ).pack(side="right" if is_rtl else "left")

        ctk.CTkButton(
            header,
            text=f"➕ {trd('add_camera')}",
            command=lambda: self._open_camera_dialog(),
            width=170,
            height=40,
            fg_color="#10b981",
            hover_color="#059669",
            text_color="white",
            font=("Roboto", 14, "bold")
        ).pack(side="left" if is_rtl else "right")

        self._camera_list_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._camera_list_frame.pack(fill="x", padx=20, pady=(0, 20))

        self._refresh_camera_panel()

    def _refresh_camera_panel(self):
        """(Re)draw the list of configured cameras."""
        import camera_manager

        if not hasattr(self, "_camera_list_frame") or self._camera_list_frame is None:
            return
        try:
            if not self._camera_list_frame.winfo_exists():
                return
        except Exception:
            return

        is_rtl = RTLTextHandler.is_rtl()

        for child in self._camera_list_frame.winfo_children():
            child.destroy()

        cameras = camera_manager.load_cameras()

        if not cameras:
            ctk.CTkLabel(
                self._camera_list_frame,
                text=trd("no_cameras"),
                font=("Roboto", 14),
                text_color="gray",
                wraplength=600,
                justify="right" if is_rtl else "left"
            ).pack(anchor="e" if is_rtl else "w", pady=10)
            return

        type_labels = {
            camera_manager.TYPE_USB:   trd("cam_type_usb"),
            camera_manager.TYPE_RTSP:  trd("cam_type_rtsp"),
            camera_manager.TYPE_HTTP:  trd("cam_type_http"),
            camera_manager.TYPE_PHONE: trd("cam_type_phone"),
            camera_manager.TYPE_FILE:  trd("cam_type_file"),
        }

        for cam in cameras:
            active = bool(cam.get("active"))
            row = ctk.CTkFrame(
                self._camera_list_frame,
                fg_color="#f8fafc",
                corner_radius=10,
                border_width=2,
                border_color="#10b981" if active else "#e2e8f0"
            )
            row.pack(fill="x", pady=6)

            info = ctk.CTkFrame(row, fg_color="transparent")
            info.pack(side="right" if is_rtl else "left", fill="x", expand=True, padx=15, pady=12)

            name = cam.get("name") or trd("camera_settings")
            if active:
                name = f"✅ {name}   •   {trd('active')}"
            ctk.CTkLabel(
                info,
                text=name,
                font=("Roboto", 15, "bold"),
                text_color="black",
                anchor="e" if is_rtl else "w",
                justify="right" if is_rtl else "left"
            ).pack(anchor="e" if is_rtl else "w", fill="x")

            src_preview = self._mask_source(camera_manager.resolve_source(cam))
            type_label = type_labels.get(cam.get("type"), cam.get("type", ""))
            ctk.CTkLabel(
                info,
                text=f"{type_label}   —   {src_preview}",
                font=("Roboto", 12),
                text_color="gray",
                anchor="e" if is_rtl else "w",
                justify="right" if is_rtl else "left"
            ).pack(anchor="e" if is_rtl else "w", fill="x")

            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.pack(side="left" if is_rtl else "right", padx=15, pady=12)

            if not active:
                ctk.CTkButton(
                    btns,
                    text=trd("activate"),
                    width=92, height=34,
                    fg_color="#2563eb", hover_color="#1d4ed8",
                    text_color="white", font=("Roboto", 13, "bold"),
                    command=lambda cid=cam["id"]: self._activate_camera(cid)
                ).pack(side="left", padx=4)

            ctk.CTkButton(
                btns,
                text=trd("test_camera"),
                width=84, height=34,
                fg_color="#06b6d4", hover_color="#0891b2",
                text_color="white", font=("Roboto", 13, "bold"),
                command=lambda c=dict(cam): self._test_camera(c)
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                btns,
                text=trd("edit"),
                width=84, height=34,
                fg_color="#f59e0b", hover_color="#d97706",
                text_color="white", font=("Roboto", 13, "bold"),
                command=lambda c=dict(cam): self._open_camera_dialog(c)
            ).pack(side="left", padx=4)

            ctk.CTkButton(
                btns,
                text=trd("delete"),
                width=84, height=34,
                fg_color="#ef4444", hover_color="#dc2626",
                text_color="white", font=("Roboto", 13, "bold"),
                command=lambda cid=cam["id"]: self._delete_camera(cid)
            ).pack(side="left", padx=4)

    def _activate_camera(self, cam_id):
        """Make the chosen camera the active one for recognition."""
        import camera_manager
        import config
        camera_manager.set_active(cam_id)
        config.get_camera_source()  # keep config.CAMERA_INDEX current
        self._refresh_camera_panel()
        messagebox.showinfo(trd("success"), trd("camera_activated"))

    def _delete_camera(self, cam_id):
        """Delete a camera after confirmation."""
        import camera_manager
        import config
        if not messagebox.askyesno(trd("delete"), trd("confirm_delete_camera")):
            return
        camera_manager.delete_camera(cam_id)
        config.get_camera_source()
        self._refresh_camera_panel()
        messagebox.showinfo(trd("success"), trd("camera_deleted"))

    def _test_camera(self, cam):
        """Test connectivity to a camera without freezing the UI."""
        import camera_manager
        import threading

        popup = ctk.CTkToplevel(self)
        popup.title(trd("test_camera"))
        popup.geometry("340x130")
        popup.resizable(False, False)
        popup.transient(self)
        try:
            popup.update_idletasks()
            x = (popup.winfo_screenwidth() // 2) - 170
            y = (popup.winfo_screenheight() // 2) - 65
            popup.geometry(f"340x130+{x}+{y}")
        except Exception:
            pass
        ctk.CTkLabel(
            popup,
            text=f"⏳ {trd('testing_camera')}",
            font=("Roboto", 14),
            wraplength=300,
            justify="center"
        ).pack(expand=True, padx=20, pady=20)

        def worker():
            ok, msg = camera_manager.test_camera(cam)

            def report():
                try:
                    popup.destroy()
                except Exception:
                    pass
                if ok:
                    messagebox.showinfo(trd("success"), trd("camera_test_success"))
                else:
                    messagebox.showerror(
                        trd("error"),
                        f"{trd('camera_test_failed')}\n\n{msg}"
                    )

            try:
                self.after(0, report)
            except Exception:
                report()

        threading.Thread(target=worker, daemon=True).start()

    def _open_camera_dialog(self, cam=None):
        """Add a new camera or edit an existing one (any camera type)."""
        import camera_manager
        import config
        from tkinter import filedialog

        is_rtl = RTLTextHandler.is_rtl()
        label_side = "right" if is_rtl else "left"
        anchor = "e" if is_rtl else "w"
        editing = cam is not None
        cam = cam or {}

        dialog = ctk.CTkToplevel(self)
        dialog.title(trd("edit_camera") if editing else trd("add_camera"))
        dialog.geometry("560x640")
        dialog.resizable(False, False)
        dialog.transient(self)
        try:
            dialog.grab_set()
        except Exception:
            pass
        try:
            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() // 2) - 280
            y = (dialog.winfo_screenheight() // 2) - 320
            dialog.geometry(f"560x640+{x}+{y}")
        except Exception:
            pass

        container = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            container,
            text=trd("edit_camera") if editing else trd("add_camera"),
            font=("Roboto", 20, "bold"),
            text_color="black"
        ).pack(anchor=anchor, pady=(0, 15))

        type_options = [
            (camera_manager.TYPE_USB,   trd("cam_type_usb")),
            (camera_manager.TYPE_RTSP,  trd("cam_type_rtsp")),
            (camera_manager.TYPE_HTTP,  trd("cam_type_http")),
            (camera_manager.TYPE_PHONE, trd("cam_type_phone")),
            (camera_manager.TYPE_FILE,  trd("cam_type_file")),
        ]
        display_to_type = {disp: t for t, disp in type_options}
        type_to_display = {t: disp for t, disp in type_options}
        displays = [disp for _, disp in type_options]

        current_type = cam.get("type", camera_manager.TYPE_USB)

        name_var = ctk.StringVar(value=cam.get("name", ""))
        type_var = ctk.StringVar(value=type_to_display.get(current_type, displays[0]))
        v = {
            "device_index": ctk.StringVar(value=str(cam.get("device_index", "0"))),
            "ip":       ctk.StringVar(value=cam.get("ip", "")),
            "port":     ctk.StringVar(value=str(cam.get("port", ""))),
            "username": ctk.StringVar(value=cam.get("username", "")),
            "password": ctk.StringVar(value=cam.get("password", "")),
            "path":     ctk.StringVar(value=cam.get("path", "")),
            "url":      ctk.StringVar(value=cam.get("url", "")),
        }

        def mk_row(parent, label_text, var, show=None, placeholder="", with_browse=False):
            rowf = ctk.CTkFrame(parent, fg_color="transparent")
            rowf.pack(fill="x", pady=6)
            ctk.CTkLabel(
                rowf,
                text=f"{label_text}:",
                font=("Roboto", 13),
                text_color="black",
                width=140,
                anchor=anchor
            ).pack(side=label_side, padx=(0, 10))
            entry = ctk.CTkEntry(
                rowf,
                textvariable=var,
                height=36,
                fg_color="white",
                text_color="black",
                border_width=2,
                border_color="#2563eb",
                placeholder_text=placeholder
            )
            if show:
                entry.configure(show=show)
            entry.pack(side=label_side, fill="x", expand=True)
            if with_browse:
                def browse():
                    p = filedialog.askopenfilename(
                        title=trd("file_path"),
                        filetypes=[
                            ("Video", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
                            ("All files", "*.*"),
                        ]
                    )
                    if p:
                        var.set(p)
                ctk.CTkButton(
                    rowf, text=trd("browse"), width=90, height=36,
                    command=browse, fg_color="#64748b", hover_color="#475569",
                    text_color="white", font=("Roboto", 13)
                ).pack(side=label_side, padx=(8, 0))
            return rowf

        mk_row(container, trd("camera_name"), name_var, placeholder=trd("camera_name"))

        type_row = ctk.CTkFrame(container, fg_color="transparent")
        type_row.pack(fill="x", pady=6)
        ctk.CTkLabel(
            type_row, text=f"{trd('camera_type')}:",
            font=("Roboto", 13), text_color="black",
            width=140, anchor=anchor
        ).pack(side=label_side, padx=(0, 10))
        type_menu = ctk.CTkOptionMenu(
            type_row, values=displays, variable=type_var,
            height=36, fg_color="#2563eb", button_color="#1d4ed8",
            button_hover_color="#1e40af", text_color="white"
        )
        type_menu.pack(side=label_side, fill="x", expand=True)

        fields_holder = ctk.CTkFrame(container, fg_color="transparent")
        fields_holder.pack(fill="x", pady=(4, 0))

        default_ports = {
            camera_manager.TYPE_RTSP:  "554",
            camera_manager.TYPE_HTTP:  "8080",
            camera_manager.TYPE_PHONE: "8080",
        }
        path_placeholder = {
            camera_manager.TYPE_RTSP:  "/Streaming/Channels/101",
            camera_manager.TYPE_HTTP:  "/video",
            camera_manager.TYPE_PHONE: "/video",
        }

        def render_fields(ctype):
            for c in fields_holder.winfo_children():
                c.destroy()

            if ctype == camera_manager.TYPE_USB:
                mk_row(fields_holder, trd("device_index"), v["device_index"],
                       placeholder="0")
                ctk.CTkLabel(
                    fields_holder,
                    text="0 = " + trd("cam_type_usb"),
                    font=("Roboto", 11), text_color="gray",
                    anchor=anchor
                ).pack(anchor=anchor, padx=4)

            elif ctype == camera_manager.TYPE_FILE:
                mk_row(fields_holder, trd("file_path"), v["path"],
                       placeholder="/path/to/video.mp4", with_browse=True)

            else:  # rtsp / http / phone -> URL based
                if not editing and not v["port"].get():
                    v["port"].set(default_ports.get(ctype, ""))
                mk_row(fields_holder, trd("ip_address"), v["ip"],
                       placeholder="192.168.1.50")
                mk_row(fields_holder, trd("port"), v["port"],
                       placeholder=default_ports.get(ctype, ""))
                mk_row(fields_holder, trd("username"), v["username"],
                       placeholder=trd("username"))
                mk_row(fields_holder, trd("password"), v["password"],
                       show="\u2022", placeholder=trd("password"))
                mk_row(fields_holder, trd("stream_path"), v["path"],
                       placeholder=path_placeholder.get(ctype, "/stream"))
                ctk.CTkLabel(
                    fields_holder,
                    text="\u2014 " + trd("or") + " \u2014",
                    font=("Roboto", 12, "bold"), text_color="gray"
                ).pack(pady=(8, 2))
                mk_row(fields_holder, trd("full_url"), v["url"],
                       placeholder="rtsp://user:pass@192.168.1.50:554/stream")

        render_fields(current_type)

        def on_type_change(choice):
            render_fields(display_to_type.get(choice, camera_manager.TYPE_USB))

        type_menu.configure(command=on_type_change)

        def collect():
            ctype = display_to_type.get(type_var.get(), camera_manager.TYPE_USB)
            data = {
                "name": name_var.get().strip(),
                "type": ctype,
                "device_index": 0,
                "ip": "", "port": "", "username": "",
                "password": "", "path": "", "url": "",
            }
            if ctype == camera_manager.TYPE_USB:
                data["device_index"] = v["device_index"].get().strip() or "0"
            elif ctype == camera_manager.TYPE_FILE:
                data["path"] = v["path"].get().strip()
            else:
                data["ip"] = v["ip"].get().strip()
                data["port"] = v["port"].get().strip()
                data["username"] = v["username"].get().strip()
                data["password"] = v["password"].get()
                data["path"] = v["path"].get().strip()
                data["url"] = v["url"].get().strip()
            return data

        def validate(data):
            if not data["name"]:
                messagebox.showerror(trd("error"), trd("enter_camera_name"))
                return False
            ctype = data["type"]
            if ctype == camera_manager.TYPE_USB:
                try:
                    int(data["device_index"])
                except (TypeError, ValueError):
                    messagebox.showerror(trd("error"), trd("enter_valid_number"))
                    return False
            elif ctype == camera_manager.TYPE_FILE:
                if not data["path"]:
                    messagebox.showerror(trd("error"), trd("fill_required_fields"))
                    return False
            else:
                if not data["url"] and not data["ip"]:
                    messagebox.showerror(trd("error"), trd("fill_required_fields"))
                    return False
            return True

        btn_row = ctk.CTkFrame(container, fg_color="transparent")
        btn_row.pack(fill="x", pady=(20, 0))

        def do_test():
            data = collect()
            if not validate(data):
                return
            self._test_camera(data)

        def do_save():
            data = collect()
            if not validate(data):
                return
            if data["type"] == camera_manager.TYPE_USB:
                data["device_index"] = int(data["device_index"])
            if editing and cam.get("id"):
                camera_manager.update_camera(cam["id"], data)
            else:
                camera_manager.add_camera(data)
            config.get_camera_source()
            try:
                dialog.grab_release()
            except Exception:
                pass
            dialog.destroy()
            self._refresh_camera_panel()
            messagebox.showinfo(trd("success"), trd("camera_saved"))

        def do_cancel():
            try:
                dialog.grab_release()
            except Exception:
                pass
            dialog.destroy()

        ctk.CTkButton(
            btn_row, text=f"\U0001f50c {trd('test_camera')}", command=do_test,
            width=130, height=42, fg_color="#06b6d4", hover_color="#0891b2",
            text_color="white", font=("Roboto", 14, "bold")
        ).pack(side=label_side, padx=(0, 8))

        ctk.CTkButton(
            btn_row, text=trd("save_settings"), command=do_save,
            width=130, height=42, fg_color="#10b981", hover_color="#059669",
            text_color="white", font=("Roboto", 14, "bold")
        ).pack(side=label_side, padx=8)

        ctk.CTkButton(
            btn_row, text=trd("cancel"), command=do_cancel,
            width=110, height=42, fg_color="#94a3b8", hover_color="#64748b",
            text_color="white", font=("Roboto", 14, "bold")
        ).pack(side=label_side, padx=8)

    def logout(self):
        """Logout user"""
        confirm_window = ctk.CTkToplevel(self)
        confirm_window.title(trd("logout"))
        confirm_window.geometry("350x170")
        confirm_window.resizable(False, False)
        confirm_window.grab_set()
        confirm_window.transient(self)

        confirm_window.update_idletasks()
        width = confirm_window.winfo_width()
        height = confirm_window.winfo_height()
        x = (confirm_window.winfo_screenwidth() // 2) - (width // 2)
        y = (confirm_window.winfo_screenheight() // 2) - (height // 2)
        confirm_window.geometry(f"{width}x{height}+{x}+{y}")

        frame = ctk.CTkFrame(confirm_window, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            frame,
            text=f"🚪 {trd('logout')}",
            font=("Roboto", 18, "bold"),
            text_color=COLORS['danger']
        ).pack(pady=(5, 10))

        ctk.CTkLabel(
            frame,
            text=trd("logout_confirmation"),
            font=("Roboto", 12)
        ).pack(pady=(0, 20))

        button_frame = ctk.CTkFrame(frame, fg_color="transparent")
        button_frame.pack()

        ctk.CTkButton(
            button_frame,
            text=f"✅ {trd('yes')}",
            width=120,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=lambda: (confirm_window.destroy(), self.on_logout())
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_frame,
            text=f"❌ {trd('no')}",
            width=120,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color="gray",
            hover_color="#6b7280",
            command=confirm_window.destroy
        ).pack(side="left")