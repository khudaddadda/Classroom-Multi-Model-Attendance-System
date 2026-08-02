# calendar_utils.py
"""Localized date/time formatting for the attendance system.

For English the Gregorian calendar is used. For Pashto (ps) and Dari (dr) the
official Afghan civil calendar -- the Solar Hijri ("Hijri Shamsi" / Persian
Jalali) calendar -- is used, with month and weekday names in the respective
language and Eastern-Arabic (Persian) digits.

Pure standard library, no third-party packages required.
"""

from datetime import datetime


# --- Gregorian -> Solar Hijri (Jalali) conversion --------------------------
def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621
    gy2 = gy + 1 if gm > 2 else gy
    days = (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) \
        + ((gy2 + 399) // 400) - 80 + gd + g_d_m[gm - 1]
    jy += 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


# --- Localized names --------------------------------------------------------
# Solar Hijri month names (index 1..12). Afghan names for ps/dr.
JALALI_MONTHS = {
    "dr": ["", "حمل", "ثور", "جوزا", "سرطان", "اسد", "سنبله",
           "میزان", "عقرب", "قوس", "جدی", "دلو", "حوت"],
    "ps": ["", "وری", "غویی", "غبرګولی", "چنګاښ", "زمری", "وږی",
           "تله", "لړم", "لیندۍ", "مرغومی", "سلواغه", "کب"],
}

# Weekday names indexed by Python's date.weekday(): Mon=0 .. Sun=6
WEEKDAYS = {
    "dr": ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"],
    "ps": ["دوشنبه", "درېشنبه", "څلورشنبه", "پنځشنبه", "جمعه", "شنبه", "یکشنبه"],
}

# AM/PM labels
MERIDIEM = {
    "dr": {"AM": "ق.ظ", "PM": "ب.ظ"},
    "ps": {"AM": "غ.م", "PM": "غ.و"},
}

_EAST_DIGITS = {"0": "۰", "1": "۱", "2": "۲", "3": "۳", "4": "۴",
                "5": "۵", "6": "۶", "7": "۷", "8": "۸", "9": "۹"}


def to_eastern_digits(text):
    """Convert ASCII digits in a string to Eastern-Arabic (Persian) digits."""
    return "".join(_EAST_DIGITS.get(ch, ch) for ch in str(text))


def _lang():
    try:
        from languages import lang
        return lang.current_language
    except Exception:
        return "en"


def _to_dt(value):
    """Accept a datetime/date/'YYYY-MM-DD' string and return a datetime."""
    if isinstance(value, datetime):
        return value
    if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
        return datetime(value.year, value.month, value.day)
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except Exception:
        return datetime.now()


# --- Public formatting helpers ---------------------------------------------
def format_full_date(value=None, language=None):
    """Long date for the header, e.g. 'چهارشنبه، ۲۷ جوزا ۱۴۰۵' or
    'Wednesday, June 17, 2026'."""
    dt = datetime.now() if value is None else _to_dt(value)
    language = language or _lang()
    if language in ("ps", "dr"):
        jy, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
        wd = WEEKDAYS[language][dt.weekday()]
        month = JALALI_MONTHS[language][jm]
        return to_eastern_digits(f"{wd}، {jd} {month} {jy}")
    return dt.strftime("%A, %B %d, %Y")


def format_short_date(value=None, language=None):
    """Short date for chart axis ticks, e.g. '۲۷ جوزا' or '17 Jun'."""
    dt = datetime.now() if value is None else _to_dt(value)
    language = language or _lang()
    if language in ("ps", "dr"):
        jy, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
        month = JALALI_MONTHS[language][jm]
        return to_eastern_digits(f"{jd} {month}")
    return dt.strftime("%d %b")


def format_display_time(value=None, language=None):
    """Clock string, e.g. '۱۰:۳۵:۵۲ ق.ظ' or '10:35:52 AM'."""
    dt = datetime.now() if value is None else _to_dt(value)
    language = language or _lang()
    base = dt.strftime("%I:%M:%S %p")
    if language in ("ps", "dr"):
        ampm = "AM" if dt.strftime("%p") == "AM" else "PM"
        hms = dt.strftime("%I:%M:%S")
        return to_eastern_digits(hms) + " " + MERIDIEM[language][ampm]
    return base


# --- Matplotlib (chart) text support ---------------------------------------
# matplotlib does not shape Arabic script or apply the bidi algorithm, and its
# default font has no Arabic glyphs. These helpers fix both for Pashto/Dari.
_MPL_RTL_FONTS = ["Tahoma", "Arial", "Segoe UI", "Noto Sans Arabic",
                  "Vazir", "Nazanin", "DejaVu Sans"]


def shape_for_matplotlib(text, language=None):
    """Shape + reorder an RTL label so matplotlib draws it correctly.

    Uses arabic_reshaper + python-bidi when installed (best result); otherwise
    falls back to reversing word order so multi-word labels stay readable.
    """
    language = language or _lang()
    if language not in ("ps", "dr") or not text:
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        out = []
        for line in str(text).split("\n"):
            words = line.split()
            out.append(" ".join(reversed(words)) if words else line)
        return "\n".join(out)


def matplotlib_font_family(language=None):
    """Font family list for matplotlib, preferring Arabic-capable fonts that
    are actually installed (with a guaranteed fallback)."""
    language = language or _lang()
    if language not in ("ps", "dr"):
        return ["DejaVu Sans", "Arial", "Roboto"]
    try:
        import matplotlib.font_manager as fm
        installed = {f.name for f in fm.fontManager.ttflist}
        fonts = [f for f in _MPL_RTL_FONTS if f in installed]
        if "DejaVu Sans" not in fonts:
            fonts.append("DejaVu Sans")
        return fonts
    except Exception:
        return list(_MPL_RTL_FONTS)
    
    def can_shape():
        try:
            import arabic_reshaper  # noqa: F401
            from bidi.algorithm import get_display  # noqa: F401
            return True
        except Exception:
            return False


    def format_axis_date(value=None, language=None):
        dt = datetime.now() if value is None else _to_dt(value)
        language = language or _lang()
        if language in ("ps", "dr"):
            _, jm, jd = gregorian_to_jalali(dt.year, dt.month, dt.day)
            return to_eastern_digits(f"{jd}/{jm}")
        return dt.strftime("%d %b")


    def chart_date_label(value=None, language=None):
        language = language or _lang()
        if language in ("ps", "dr") and can_shape():
            return shape_for_matplotlib(format_short_date(value, language), language)
        return format_axis_date(value, language)


    def chart_axis_title(text, language=None):
        language = language or _lang()
        if language not in ("ps", "dr"):
            return text
        if can_shape():
            return shape_for_matplotlib(text, language)
        return ""