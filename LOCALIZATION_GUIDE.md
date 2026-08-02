# Localization Guide
## How Localization Works in This Project

### The Core Idea: Global Widget Registry

`translation_helper.py` now contains a `WidgetRegistry` singleton.
Every translatable widget **registers itself** when created.
When the language changes, a **single call** updates the entire app:

```python
WidgetRegistry.refresh_all()   # updates every widget in every page at once
```

This is called automatically from `main.py → refresh_all_ui()` and `base_page.py → refresh_language()`.

---

## How to Add New UI Text (3 steps)

### Step 1 — Add translation key to `languages.py`

Open `languages.py` and add your key to **all three language dicts** inside
`_get_english_translations`, `_get_pashto_translations`, `_get_persian_translations`:

```python
# English
"my_new_key": "My Label Text",

# Pashto
"my_new_key": "زما نوی متن",

# Persian  
"my_new_key": "متن جدید من",
```

### Step 2 — Use `TLabel` / `TButton` / `TEntry` instead of raw CTk widgets

| Instead of                              | Use                                         |
|-----------------------------------------|---------------------------------------------|
| `ctk.CTkLabel(parent, text=tr("key"))`  | `TLabel(parent, "key", **kwargs)`           |
| `ctk.CTkButton(parent, text=tr("key"))` | `TButton(parent, "key", command=..., **kwargs)` |
| `ctk.CTkEntry(parent, placeholder_text=tr("key"))` | `TEntry(parent, placeholder_key="key", **kwargs)` |

Import at the top of your page file:
```python
from translation_helper import TLabel, TButton, TEntry
```

### Step 3 — Done. No per-page refresh code needed.

The widget auto-registers itself. When the user switches language,
`WidgetRegistry.refresh_all()` updates it automatically.

---

## For Dynamic Text (text that changes at runtime)

If you update widget text in code (e.g. a counter), use `tr()` inline:

```python
# Good — translates the label part, keeps the number dynamic
self.stats_label.configure(text=f'{tr("total_students_label")} {count}')
```

---

## Adding a New Language

1. Add a new constant in `languages.py`:
   ```python
   LANG_ARABIC = "ar"
   ```

2. Add a new method `_get_arabic_translations(self)` returning a full dict.

3. Register it in `_load_translations`:
   ```python
   self.translations[LANG_ARABIC] = self._get_arabic_translations()
   ```

4. Add it to `get_available_languages`:
   ```python
   LANG_ARABIC: "عربي (Arabic)",
   ```

5. If it's RTL, add the code to `RTLTextHandler.RTL_LANGUAGES`:
   ```python
   RTL_LANGUAGES = {"ps", "fa", "ar"}
   ```

That's all — the rest of the app adapts automatically.

---

## Files Changed in This Update

| File | Change |
|------|--------|
| `translation_helper.py` | **Rewritten** — added `WidgetRegistry`, `TLabel`, `TButton`, `TEntry` |
| `languages.py` | Added ~50 missing translation keys (EN/PS/FA) |
| `attendance.py` | All hardcoded strings replaced with `tr()` |
| `student.py` | All hardcoded strings replaced with `tr()` |
| `dashboard.py` | Remaining hardcoded strings replaced with `tr()` |
| `main.py` | `refresh_all_ui()` now calls `WidgetRegistry.refresh_all()` |
| `base_page.py` | `refresh_language()` now calls `WidgetRegistry.refresh_all()` |
