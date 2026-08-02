# translation_helper.py
# Global Widget Registry: register once, refresh all with one call.
# TLabel / TButton / TEntry inherit from RTL-aware base classes so
# bidi markers and anchor/justify update automatically on language switch.

import weakref
import customtkinter as ctk
from languages import tr, trd
from rtl_widgets import (
    CTkLabelRTL, CTkButtonRTL, CTkEntryRTL,
    RTLTextHandler, _unwrap, _wrap_rtl
)


class WidgetRegistry:
    """
    Tracks every translatable widget via weak references.
    Call  WidgetRegistry.refresh_all()  once → whole app updates.
    Dead widgets are pruned automatically.
    """

    # (weakref, translation_key, configure_attr)
    _entries: list = []

    @classmethod
    def register(cls, widget, key: str, attr: str = "text") -> None:
        cls._entries.append((weakref.ref(widget), key, attr))

    @classmethod
    def refresh_all(cls) -> None:
        """Retranslate every registered widget and fix RTL alignment."""
        is_rtl = RTLTextHandler.is_rtl()
        alive  = []

        for ref, key, attr in cls._entries:
            widget = ref()
            if widget is None:
                continue   # destroyed

            try:
                new_val = tr(key)

                if attr == "text":
                    # Apply bidi markers through the widget's own configure()
                    # (CTkLabelRTL / CTkButtonRTL override configure to do this)
                    widget.configure(text=new_val)

                    # For plain ctk widgets that don't override configure,
                    # manually apply anchor/justify
                    if not isinstance(widget, (CTkLabelRTL, CTkButtonRTL)):
                        if isinstance(widget, ctk.CTkLabel):
                            raw     = _unwrap(new_val)
                            display = _wrap_rtl(raw) if is_rtl else raw
                            widget.configure(
                                text    = display,
                                anchor  = "e" if is_rtl else "w",
                                justify = "right" if is_rtl else "left",
                            )
                        elif isinstance(widget, ctk.CTkButton):
                            raw     = _unwrap(new_val)
                            display = _wrap_rtl(raw) if is_rtl else raw
                            widget.configure(text=display, anchor="center")

                elif attr == "placeholder_text":
                    raw = _unwrap(new_val)
                    display = _wrap_rtl(raw) if is_rtl else raw
                    widget.configure(placeholder_text=display)
                    if isinstance(widget, ctk.CTkEntry):
                        widget.configure(justify="right" if is_rtl else "left")

                else:
                    widget.configure(**{attr: new_val})

                # If the widget has update_alignment, call it for full sync
                if hasattr(widget, "update_alignment"):
                    widget.update_alignment()

            except Exception:
                pass   # keep entry even on transient error

            alive.append((ref, key, attr))

        cls._entries = alive

    @classmethod
    def clear(cls) -> None:
        """Prune dead references."""
        cls._entries = [(r, k, a) for r, k, a in cls._entries if r() is not None]


# ═══════════════════════════════════════════════════════════════════════════ #
#  Drop-in replacement widgets                                                #
# ═══════════════════════════════════════════════════════════════════════════ #

class TLabel(CTkLabelRTL):
    """
    Translatable Label — extends RTL-aware base.
    Usage:  TLabel(parent, "translation_key", **ctk_kwargs)
    """
    def __init__(self, parent, key: str, **kwargs):
        self._t_key = key
        super().__init__(parent, text=tr(key), **kwargs)
        WidgetRegistry.register(self, key, "text")

    def update_lang(self):
        self.configure(text=tr(self._t_key))
        self.update_alignment()


class TButton(CTkButtonRTL):
    """
    Translatable Button — extends RTL-aware base.
    Usage:  TButton(parent, "translation_key", command=..., **ctk_kwargs)
    """
    def __init__(self, parent, key: str, **kwargs):
        self._t_key = key
        super().__init__(parent, text=tr(key), **kwargs)
        WidgetRegistry.register(self, key, "text")

    def update_lang(self):
        self.configure(text=tr(self._t_key))
        self.update_alignment()


class TEntry(CTkEntryRTL):
    """
    Translatable Entry — extends RTL-aware base (placeholder only).
    Usage:  TEntry(parent, placeholder_key="translation_key", **ctk_kwargs)
    """
    def __init__(self, parent, placeholder_key: str = None, **kwargs):
        self._t_key = placeholder_key
        if placeholder_key:
            kwargs["placeholder_text"] = tr(placeholder_key)
        super().__init__(parent, **kwargs)
        if placeholder_key:
            WidgetRegistry.register(self, placeholder_key, "placeholder_text")

    def update_lang(self):
        if self._t_key:
            self.configure(placeholder_text=tr(self._t_key))
            self.update_alignment()


# ─────────────────────────────────────────────────────────────────────────── #
#  Legacy helpers — kept for backward compatibility                            #
# ─────────────────────────────────────────────────────────────────────────── #

class TranslatableWidget:
    def set_translated_text(self, key: str):
        self._translation_key = key
        self.configure(text=tr(key))
        WidgetRegistry.register(self, key, "text")

    def update_translation(self):
        if hasattr(self, "_translation_key"):
            self.configure(text=tr(self._translation_key))


def make_translatable(widget_class):
    class TranslatableWrapper(widget_class, TranslatableWidget):
        def __init__(self, *args, translation_key=None, **kwargs):
            super().__init__(*args, **kwargs)
            if translation_key:
                self.set_translated_text(translation_key)
    return TranslatableWrapper