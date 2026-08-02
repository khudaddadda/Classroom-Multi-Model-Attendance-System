# main.py - Updated version with FULL RTL + live language switching support

import customtkinter as ctk
import sys

from config import (
    APP_TITLE,
    MIN_WINDOW_WIDTH,
    MIN_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    DEFAULT_WINDOW_HEIGHT
)

from utils import ensure_directories, center_window
from db import db
from register import RegisterPage
from login import LoginPage
from dashboard import Dashboard
from languages import lang, tr
from language_selector import LanguageSelector
from translation_helper import WidgetRegistry
from rtl_widgets import RTLTextHandler


class AttendanceApp(ctk.CTk):
    """Main application window - Entry point of the system"""

    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)

        # Get screen size
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        # Responsive size
        init_width = min(int(screen_width * 0.8), DEFAULT_WINDOW_WIDTH)
        init_height = min(int(screen_height * 0.8), DEFAULT_WINDOW_HEIGHT)

        init_width = max(init_width, MIN_WINDOW_WIDTH)
        init_height = max(init_height, MIN_WINDOW_HEIGHT)

        self.geometry(f"{init_width}x{init_height}")
        self.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        # Theme
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        # Create folders
        ensure_directories()

        # Center window
        center_window(self, init_width, init_height)

        # References
        self.current_frame = None
        self.current_user = None
        self.language_selector = None

        # Create top bar
        self.create_top_bar()

        # Open login/register
        if db.get_user_count() == 0:
            print("No users found. Showing registration page...")
            self.show_register()
        else:
            print("Users found. Showing login page...")
            self.show_login()

    def create_top_bar(self):
        """Create top bar with dynamic RTL support"""

        self.top_bar = ctk.CTkFrame(
            self,
            fg_color="#f0f0f0",
            height=50,
            corner_radius=0
        )

        self.top_bar.pack(fill="x", side="top")
        self.top_bar.pack_propagate(False)

        # Language selector
        self.language_selector = LanguageSelector(
            self.top_bar,
            on_change_callback=self.refresh_all_ui
        )

        self.language_selector.pack(
            side="left" if RTLTextHandler.is_rtl() else "right",
            padx=15,
            pady=5
        )

    def refresh_all_ui(self):
        """
        Refresh the entire UI after a language switch.
        Strategy: always REBUILD the current page so that pack(side=) layout
        (sidebar position, icon order, etc.) flips cleanly for RTL/LTR.
        WidgetRegistry.refresh_all() updates any widget that isn\'t rebuilt.
        """
        from translation_helper import WidgetRegistry

        # 1. Update window title
        self.title(tr("app_title"))

        # 2. Re-position the language selector itself (RTL ↔ LTR)
        if hasattr(self, "language_selector") and self.language_selector:
            self.language_selector.refresh_text()
            self.language_selector.pack_forget()
            self.language_selector.pack(
                side="left" if RTLTextHandler.is_rtl() else "right",
                padx=15, pady=5,
            )

        # 3. Rebuild the current page so RTL layout is pixel-perfect
        if self.current_frame is not None:
            frame_cls = self.current_frame.__class__.__name__

            if frame_cls == "LoginPage":
                self.show_login()

            elif frame_cls == "RegisterPage":
                if self.current_user and self.current_user.get("role") == "super_admin":
                    self.show_register(return_to_dashboard=True)
                else:
                    self.show_register()

            elif frame_cls == "Dashboard":
                # Call refresh_language() — Dashboard stays on the current sub-view,
                # flips sidebar RTL/LTR, rebuilds the sub-view, and retranslates text.
                # Never call show_dashboard() here — that destroys the frame entirely.
                self.current_frame.refresh_language()

            else:
                # Generic fallback: update text in-place
                WidgetRegistry.refresh_all()
                if hasattr(self.current_frame, "refresh_language"):
                    self.current_frame.refresh_language()

        # 4. Force Tk to process all pending geometry changes
        self.update_idletasks()

    def clear_frame(self):
        """Destroy current frame"""

        if self.current_frame:
            self.current_frame.destroy()
            self.current_frame = None

    def show_register(self, return_to_dashboard=False):
        """Show register page"""

        if db.get_user_count() > 0:

            if (
                not self.current_user
                or self.current_user.get("role") != "super_admin"
            ):

                self.show_login()
                return

        self.clear_frame()

        if return_to_dashboard:

            self.current_frame = RegisterPage(
                self,
                lambda: self.show_dashboard(self.current_user)
            )

        else:

            self.current_frame = RegisterPage(
                self,
                self.show_login
            )

        self.current_frame.pack(fill="both", expand=True)

    def show_login(self):
        """Show login page"""

        self.current_user = None

        self.clear_frame()

        self.current_frame = LoginPage(
            self,
            self.show_dashboard,
            self.show_register
        )

        self.current_frame.pack(fill="both", expand=True)

    def show_dashboard(self, user_data):
        """Show dashboard"""

        self.current_user = user_data

        self.clear_frame()

        self.current_frame = Dashboard(
            self,
            user_data,
            self.show_login
        )

        self.current_frame.pack(fill="both", expand=True)

    def on_closing(self):
        """Handle closing"""

        db.close()

        self.destroy()

        sys.exit(0)


def main():
    """Main entry point"""

    print("=" * 60)
    print("Face Recognition-Based Student Attendance System")
    print("Powered by Python, CustomTkinter, OpenCV, and DeepFace")
    print("=" * 60)
    print()

    try:

        app = AttendanceApp()

        app.protocol("WM_DELETE_WINDOW", app.on_closing)

        app.mainloop()

    except KeyboardInterrupt:

        print("\n\nApplication interrupted by user")

        db.close()

        sys.exit(0)

    except Exception as e:

        print(f"Application error: {e}")

        db.close()


if __name__ == "__main__":
    main()