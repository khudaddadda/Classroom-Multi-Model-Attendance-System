# fonts.py - Font configuration for Persian and Pashto

import platform

# Persian and Pashto compatible fonts
# These fonts support Arabic script which Persian and Pashto use
PERSIAN_FONTS = [
    "Vazir",           # Popular Persian font
    "IRANSans",        # Iranian standard font
    "Noto Sans Arabic",
    "Tahoma",
    "Segoe UI",
    "Arial"
]

PASHTO_FONTS = [
    "Noto Sans Arabic",
    "Tahoma", 
    "Segoe UI",
    "Arial"
]

def get_available_font(font_list):
    """Get the first available font from the list"""
    import tkinter as tk
    root = tk.Tk()
    available = root.tk.call("font", "families")
    root.destroy()
    
    for font in font_list:
        if font in available:
            return font
    return "TkDefaultFont"

def get_persian_font():
    """Get Persian-compatible font"""
    return get_available_font(PERSIAN_FONTS)

def get_pashto_font():
    """Get Pashto-compatible font"""
    return get_available_font(PASHTO_FONTS)

def get_current_font():
    """Get appropriate font based on current language"""
    from languages import lang
    
    if lang.current_language == "dr":
        return get_persian_font()
    elif lang.current_language == "ps":
        return get_pashto_font()
    else:
        return "Roboto"

# Font size configuration
class FontConfig:
    """Central font configuration with language support"""
    
    @staticmethod
    def get_font_family():
        """Get font family for current language"""
        return get_current_font()
    
    @staticmethod
    def get_font(size, weight="normal", slant="roman"):
        """Get font tuple for CustomTkinter"""
        family = FontConfig.get_font_family()
        return (family, size, weight)
    
    @staticmethod
    def get_heading_font(size=24):
        """Get heading font"""
        family = FontConfig.get_font_family()
        return (family, size, "bold")
    
    @staticmethod
    def get_normal_font(size=13):
        """Get normal font"""
        family = FontConfig.get_font_family()
        return (family, size, "normal")
    
    @staticmethod
    def get_bold_font(size=13):
        """Get bold font"""
        family = FontConfig.get_font_family()
        return (family, size, "bold")