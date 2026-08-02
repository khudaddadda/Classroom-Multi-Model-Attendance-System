# rtl_widgets.py - Clean RTL/LTR support for Pashto and Dari (Afghan languages)
# Both Pashto (ps) and Dari (dr) are RTL. English (en) is LTR.
# Strategy: RTL is handled by (1) anchor/justify on labels, (2) justify on entries,
#           (3) page rebuild on language switch (handled in main.py).
# Unicode bidi markers (\u202B / \u202C) are applied to force RTL rendering in Tkinter.

import customtkinter as ctk
import tkinter as tk
from languages import lang, tr

RTL_CHAR   = "\u202B"   # RIGHT-TO-LEFT EMBEDDING  – forces RTL run
LTR_CHAR   = "\u202A"   # LEFT-TO-RIGHT EMBEDDING
PDF_CHAR   = "\u202C"   # POP DIRECTIONAL FORMATTING – closes the embedding


class RTLTextHandler:
    """Central RTL detector – single source of truth for direction logic."""

    # Both Afghan national languages are RTL
    RTL_LANGUAGES = {"ps", "dr"}   # Pashto and Dari

    # ── direction queries ──────────────────────────────────────────────
    @classmethod
    def is_rtl(cls) -> bool:
        return lang.current_language in cls.RTL_LANGUAGES

    @classmethod
    def get_anchor(cls, widget_type: str = "label") -> str:
        """anchor for CTkLabel / CTkButton"""
        if widget_type == "button":
            return "center"
        return "e" if cls.is_rtl() else "w"

    @classmethod
    def get_justify(cls) -> str:
        return "right" if cls.is_rtl() else "left"

    @classmethod
    def get_pack_side(cls, ltr_side: str = "left") -> str:
        """Swap left↔right when RTL."""
        if not cls.is_rtl():
            return ltr_side
        return "right" if ltr_side == "left" else "left"

    # kept for backward compat
    @classmethod
    def get_alignment(cls) -> str:
        return "right" if cls.is_rtl() else "left"

    @classmethod
    def get_label_anchor(cls) -> str:
        return cls.get_anchor("label")

    @classmethod
    def get_entry_justify(cls) -> str:
        return cls.get_justify()

    @classmethod
    def get_button_anchor(cls) -> str:
        return "center"


# ─────────────────────────────────────────────────────────────────────────── #
#  Helpers                                                                     #
# ─────────────────────────────────────────────────────────────────────────── #

def _wrap_rtl(text: str) -> str:
    """Prepare RTL text for LTR Tkinter display engine.
    
    Tkinter does NOT implement the Unicode Bidi Algorithm for widget text -
    it renders all text left-to-right. Arabic/Pashto/Dari individual characters
    render correctly (font-level shaping), but word ORDER must be reversed
    so that when read right-to-left, the sentence reads naturally.
    
    Example:
      Natural Pashto:  "د مخ پیژندنه"  (stored in languages.py)
      For LTR display: "پیژندنه مخ د"  (words reversed = correct visual RTL)
    """
    if not text:
        return text
    # Remove any existing bidi markers first
    clean = _unwrap(text)
    if not clean.strip():
        return clean
    # Handle multiline text (e.g. dialog descriptions)
    lines = clean.split('\n')
    reversed_lines = []
    for line in lines:
        words = line.split()
        if words:
            reversed_lines.append(' '.join(reversed(words)))
        else:
            reversed_lines.append(line)
    return '\n'.join(reversed_lines)


def _unwrap(text: str) -> str:
    """Remove any bidi markers."""
    return text.replace(RTL_CHAR, "").replace(PDF_CHAR, "").replace(LTR_CHAR, "")


# ─────────────────────────────────────────────────────────────────────────── #
#  RTL-aware widget classes                                                    #
# ─────────────────────────────────────────────────────────────────────────── #

class CTkLabelRTL(ctk.CTkLabel):
    """CTkLabel with automatic RTL word-reversal for Tkinter LTR engine."""

    def __init__(self, master, text: str = "", **kwargs):
        is_rtl = RTLTextHandler.is_rtl()
        kwargs.setdefault("anchor",  "e" if is_rtl else "w")
        kwargs.setdefault("justify", "right" if is_rtl else "left")
        # Store natural (logical) text so update_alignment can re-reverse correctly
        self._natural_text = _unwrap(text)
        display = _wrap_rtl(self._natural_text) if is_rtl else self._natural_text
        super().__init__(master, text=display, **kwargs)

    def update_alignment(self):
        """Re-apply word-reversal after a language switch."""
        is_rtl = RTLTextHandler.is_rtl()
        # Use stored natural text, not widget text (which may already be reversed)
        natural = getattr(self, "_natural_text", _unwrap(self.cget("text")))
        display = _wrap_rtl(natural) if is_rtl else natural
        try:
            self.configure(
                text=display,
                anchor="e" if is_rtl else "w",
                justify="right" if is_rtl else "left",
            )
        except Exception:
            pass

    def configure(self, **kwargs):
        """Intercept text= to store natural text and apply word-reversal."""
        if "text" in kwargs:
            natural = _unwrap(str(kwargs["text"]))
            self._natural_text = natural
            kwargs["text"] = _wrap_rtl(natural) if RTLTextHandler.is_rtl() else natural
        # Keep anchor/justify in sync when text is set
        if "text" in kwargs and "anchor" not in kwargs:
            is_rtl = RTLTextHandler.is_rtl()
            kwargs["anchor"]  = "e" if is_rtl else "w"
            kwargs["justify"] = "right" if is_rtl else "left"
        super().configure(**kwargs)


class CTkButtonRTL(ctk.CTkButton):
    """CTkButton – always center-anchored; word-reversed for RTL display."""

    def __init__(self, master, text: str = "", **kwargs):
        kwargs.setdefault("anchor", "center")
        is_rtl = RTLTextHandler.is_rtl()
        self._natural_text = _unwrap(text)
        display = _wrap_rtl(self._natural_text) if is_rtl else self._natural_text
        super().__init__(master, text=display, **kwargs)

    def update_alignment(self):
        is_rtl = RTLTextHandler.is_rtl()
        natural = getattr(self, "_natural_text", _unwrap(self.cget("text")))
        display = _wrap_rtl(natural) if is_rtl else natural
        try:
            self.configure(text=display, anchor="center")
        except Exception:
            pass

    def configure(self, **kwargs):
        if "text" in kwargs:
            natural = _unwrap(str(kwargs["text"]))
            self._natural_text = natural
            kwargs["text"] = _wrap_rtl(natural) if RTLTextHandler.is_rtl() else natural
        super().configure(**kwargs)


class CTkEntryRTL(ctk.CTkEntry):
    """CTkEntry with RTL justify and placeholder direction."""

    def __init__(self, master, **kwargs):
        self._raw_placeholder = kwargs.pop("placeholder_text", "")
        is_rtl = RTLTextHandler.is_rtl()
        kwargs.setdefault("justify", "right" if is_rtl else "left")
        ph = _wrap_rtl(self._raw_placeholder) if is_rtl else self._raw_placeholder
        super().__init__(master, placeholder_text=ph, **kwargs)

    def update_alignment(self):
        is_rtl = RTLTextHandler.is_rtl()
        justify = "right" if is_rtl else "left"
        ph = _wrap_rtl(self._raw_placeholder) if is_rtl else self._raw_placeholder
        try:
            self.configure(justify=justify, placeholder_text=ph)
            if hasattr(self, "_entry"):
                self._entry.configure(justify=justify)
        except Exception:
            pass

    def configure(self, **kwargs):
        if "placeholder_text" in kwargs:
            self._raw_placeholder = _unwrap(str(kwargs["placeholder_text"]))
            is_rtl = RTLTextHandler.is_rtl()
            kwargs["placeholder_text"] = (
                _wrap_rtl(self._raw_placeholder) if is_rtl else self._raw_placeholder
            )
        super().configure(**kwargs)


class CTkFrameRTL(ctk.CTkFrame):
    """CTkFrame that flips pack side for RTL layouts."""

    def pack(self, **kwargs):
        if RTLTextHandler.is_rtl() and "side" in kwargs:
            side = kwargs["side"]
            if side == "left":
                kwargs["side"] = "right"
            elif side == "right":
                kwargs["side"] = "left"
        super().pack(**kwargs)


# ─────────────────────────────────────────────────────────────────────────── #
#  Recursive helpers (used by BasePage / Dashboard)                            #
# ─────────────────────────────────────────────────────────────────────────── #

def fix_all_children_rtl(widget):
    """Recursively apply current RTL/LTR alignment to all descendant widgets."""
    try:
        if hasattr(widget, "update_alignment"):
            # update_alignment uses _natural_text so reversal is correct
            widget.update_alignment()
        elif isinstance(widget, ctk.CTkLabel):
            is_rtl = RTLTextHandler.is_rtl()
            # Use _natural_text if stored, otherwise use current widget text as-is
            natural = getattr(widget, "_natural_text", _unwrap(widget.cget("text")))
            display = _wrap_rtl(natural) if is_rtl else natural
            widget.configure(
                text=display,
                anchor="e" if is_rtl else "w",
                justify="right" if is_rtl else "left",
            )
        elif isinstance(widget, ctk.CTkEntry):
            is_rtl = RTLTextHandler.is_rtl()
            widget.configure(justify="right" if is_rtl else "left")
        elif isinstance(widget, ctk.CTkButton):
            pass   # buttons are always centered – no change needed

        for child in widget.winfo_children():
            fix_all_children_rtl(child)
    except Exception:
        pass


def refresh_all_widgets_alignment(widget):
    """Recursively call update_alignment() on all RTL-aware descendants."""
    try:
        if hasattr(widget, "update_alignment"):
            widget.update_alignment()
        for child in widget.winfo_children():
            refresh_all_widgets_alignment(child)
    except Exception:
        pass


# ─────────────────────────────────────────────────────────────────────────── #
#  Legacy alias classes kept for backward-compat                               #
# ─────────────────────────────────────────────────────────────────────────── #

class TranslatingLabel(CTkLabelRTL):
    def __init__(self, master, text_key: str, **kwargs):
        self.text_key = text_key
        super().__init__(master, text=tr(text_key), **kwargs)

    def refresh(self):
        self.configure(text=tr(self.text_key))
        self.update_alignment()


class TranslatingButton(CTkButtonRTL):
    def __init__(self, master, text_key: str, **kwargs):
        self.text_key = text_key
        super().__init__(master, text=tr(text_key), **kwargs)

    def refresh(self):
        self.configure(text=tr(self.text_key))
        self.update_alignment()


def make_rtl_aware(widget_class):
    """Decorator – adds RTL-awareness to any CTk widget class."""
    class RTLWrapper(widget_class):
        def update_alignment(self):
            pass   # subclasses may override
    return RTLWrapper