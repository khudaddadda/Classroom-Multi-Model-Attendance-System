# language_selector.py - RTL + Dynamic Language Selector (English / Pashto / Dari)

import customtkinter as ctk
from languages import lang
from config import COLORS
from rtl_widgets import RTLTextHandler


class LanguageSelector(ctk.CTkFrame):
    """Professional language selector with RTL support"""

    def __init__(self, parent, on_change_callback=None, **kwargs):

        super().__init__(
            parent,
            fg_color="transparent",
            width=220,
            height=40,
            **kwargs
        )

        self.on_change_callback = on_change_callback

        # Prevent frame auto expansion
        self.pack_propagate(False)
        self.grid_propagate(False)

        self.create_ui()

    def create_ui(self):

        # Clear old widgets during refresh
        for widget in self.winfo_children():
            widget.destroy()

        is_rtl = RTLTextHandler.is_rtl()

        # Container
        container = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )
        container.pack(fill="both", expand=True)

        # Language icon
        self.lang_label = ctk.CTkLabel(
            container,
            text="🌐",
            font=("Roboto", 16),
            text_color=COLORS['primary'],
            width=25
        )

        self.lang_label.pack(
            side="right" if is_rtl else "left",
            padx=(5, 5)
        )

        # Available languages
        languages = lang.get_available_languages()

        self.lang_var = ctk.StringVar(
            value=languages.get(lang.current_language, "English")
        )

        # Dropdown
        self.lang_dropdown = ctk.CTkOptionMenu(
            container,
            values=list(languages.values()),
            variable=self.lang_var,
            command=self._on_language_changed,

            width=160,
            height=35,

            font=("Roboto", 13),

            fg_color=COLORS['primary'],
            button_color=COLORS['secondary'],
            button_hover_color=COLORS['secondary'],

            dropdown_fg_color="white",
            dropdown_text_color="black",

            anchor="center"
        )

        self.lang_dropdown.pack(
            side="right" if is_rtl else "left"
        )

    def _on_language_changed(self, selected: str):
        """Handle language change"""

        languages = lang.get_available_languages()

        lang_code = None

        for code, name in languages.items():
            if name == selected:
                lang_code = code
                break

        if lang_code and lang_code != lang.current_language:

            # Save language
            lang.set_language(lang_code)

            # Rebuild selector for RTL changes
            self.create_ui()

            # Refresh app UI
            if self.on_change_callback:
                self.on_change_callback()

    def refresh_text(self):
        """Refresh selector dynamically"""

        languages = lang.get_available_languages()

        self.lang_var.set(
            languages.get(lang.current_language, "English")
        )

        self.create_ui()