# Classroom Multi-Modal Biometric Attendance System

A desktop attendance system for university classrooms that verifies students using **face, palm, iris, and fingerprint** recognition — with full English, Pashto, and Dari (RTL) support.

## Table of Contents
- [Overview](#overview)
- [Key Features](#key-features)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Installation and Setup](#installation-and-setup)
- [Configuration](#configuration)
- [Project Structure](#project-structure)
- [Database Schema](#database-schema)
- [Localization and RTL Support](#localization-and-rtl-support)
- [Implementation Notes](#implementation-notes)
- [License](#license)
- [Acknowledgments](#acknowledgments)
- [Author](#author)

## Overview

A desktop application for taking classroom attendance without relying on a single, spoofable credential. Each student is enrolled with **four independent biometric modalities** — face, palm, iris, and fingerprint — and any one of them can be used to mark attendance in real time from a live camera feed or a hardware fingerprint sensor. The system records *which* method was used for every attendance entry, stores everything in MySQL, and can export detailed or summarized reports to Excel. The interface is fully available in English, Pashto, and Dari, with right-to-left layout and a native Solar Hijri (Jalali) calendar for Afghan date formats.

## Key Features

- **Four biometric modalities** — face (DeepFace / VGG-Face), fingerprint (Arduino sensor), palm, and iris recognition, each usable independently to mark attendance
- **Role-based accounts** — Super Admin and Admin roles, with login by password, face, or fingerprint
- **Live attendance marking** — real-time camera-based recognition with duplicate-prevention and non-blocking database writes
- **Flexible camera sources** — USB webcam, IP/RTSP camera, phone camera, or a local video file, switchable from inside the app
- **Full student management** — register, edit, and remove students; enroll all four biometrics per student, with multiple face samples for accuracy
- **Attendance dashboard** — filter, sort, and delete records; every record notes which biometric method marked it
- **Excel reporting** — daily detailed workbooks and date-range summary workbooks via openpyxl, with sheet protection and embedded photos
- **Analytics** — a System Overview page with embedded attendance charts (Matplotlib)
- **Trilingual UI** — English, Pashto, and Dari, switchable live without restarting the app, with complete RTL mirroring
- **Native Jalali calendar** — Solar Hijri dates and Eastern Arabic numerals for Pashto/Dari, implemented in pure Python
- **Tunable recognition sensitivity** — confirmation buffer and threshold adjustable at runtime from Settings and persisted across restarts

## Tech Stack

| Category | Technology |
|---|---|
| Language | Python 3 |
| GUI Framework | CustomTkinter (Tkinter) |
| Face Recognition | DeepFace (VGG-Face model), MTCNN detector, OpenCV |
| Palm / Iris Recognition | OpenCV (Haar cascades, image-based feature matching) |
| Fingerprint Hardware | Arduino-based sensor over serial (pyserial) |
| Database | MySQL (PyMySQL) |
| Reporting | openpyxl (Excel), Matplotlib (charts) |
| Localization | Custom i18n engine, arabic-reshaper, python-bidi |
| Calendar | Pure-Python Solar Hijri (Jalali) implementation |
| Date Picker | tkcalendar |

## Prerequisites

- Python 3.9–3.11 recommended (for the smoothest TensorFlow/DeepFace installation)
- MySQL Server 5.7 or 8.0, running and reachable
- A webcam (USB, IP/RTSP, or phone camera) for face, palm, and iris capture — or a pre-recorded video file
- *(Optional)* An Arduino board with a fingerprint sensor and matching firmware, connected via USB serial, for fingerprint enrollment and verification
- Linux only: system Tk package — `sudo apt-get install python3-tk`

## Installation and Setup

1. **Clone the repository**
   ```bash
   git clone <your-repository-url>
   cd "Classroom Moltimodel attandance system"
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   source venv/bin/activate      # macOS/Linux
   venv\Scripts\activate         # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```
   If `requirements.txt` isn't in the repo yet, create one with:
   ```txt
   customtkinter
   opencv-python
   deepface
   pymysql
   pillow
   numpy
   tkcalendar
   pyserial
   openpyxl
   matplotlib
   arabic-reshaper
   python-bidi
   ```

4. **Start MySQL and set your credentials**
   Make sure a MySQL server is running, then open `config.py` and update `DB_CONFIG`:
   ```python
   DB_CONFIG = {
       'host': 'localhost',
       'user': 'root',
       'password': 'your_mysql_password',
       'database': 'kuzk_face_palm',
       'port': 3306
   }
   ```
   The app creates the database and all tables automatically on first launch — no manual SQL needed.

5. **(Optional) Connect the fingerprint sensor**
   Plug in the Arduino running the fingerprint-sensor firmware and set its serial port in `fingerprint_module.py` (default is `COM16` on Windows; use something like `/dev/ttyUSB0` on Linux/macOS).

6. **Run the application**
   ```bash
   python main.py
   ```
   On the very first run — since no admin accounts exist yet — the app opens the **Registration** page so you can create the first Super Admin account. Every run after that opens the **Login** page instead.

   Once inside, the dashboard gives you: **Home**, **Students** (add/edit/enroll biometrics), **Attendance** (live marking, records, Excel export), **Manage Admins**, **System Overview** (analytics), and **Settings** (recognition tuning, cameras, language).

## Configuration

| Setting | Where |
|---|---|
| Database credentials | `config.py` → `DB_CONFIG` |
| Recognition sensitivity (buffer size / confirmations) | Dashboard → System Settings, or defaults in `config.py`; saved to `recognition_settings.json` |
| Camera sources (USB / IP / phone / video file) | Dashboard → Camera Settings; saved to `cameras.json` |
| Fingerprint sensor serial port | `fingerprint_module.py` |
| UI language (English / Pashto / Dari) | Top bar selector; saved to `language_config.json` |
| Face match threshold / detector | `config.py` (`FACE_MATCH_THRESHOLD`, `DEEPFACE_DETECTOR`) |

## Project Structure

| File | Description |
|---|---|
| `main.py` | Application entry point; creates the main window and handles page navigation |
| `config.py` | Central configuration — DB credentials, recognition thresholds, paths, theme colors |
| `db.py` | MySQL connection handling, schema creation/migration, and all queries |
| `login.py` | Login page — password, face, or fingerprint authentication |
| `register.py` | Admin/Super Admin registration with biometric enrollment |
| `student.py` | Student management — CRUD and biometric enrollment (face/palm/iris/fingerprint) |
| `dashboard.py` | Main dashboard shell — Home, Students, Attendance, Admins, System Overview, Settings |
| `attendance.py` | Attendance records view — filtering, sorting, deleting, and Excel export |
| `face_recognition_module.py` | Face detection and recognition (DeepFace / VGG-Face) |
| `palm_recognition_module.py` | Palm image capture and feature-based recognition |
| `iris_recognition_module.py` | Eye/iris-region detection and recognition (Haar cascade) |
| `fingerprint_module.py` | Serial communication with the Arduino fingerprint sensor |
| `camera_manager.py` | Multi-source camera abstraction (USB / IP / phone / video file) |
| `calendar_utils.py` | Gregorian ⇄ Solar Hijri (Jalali) date conversion and locale-aware formatting |
| `languages.py` | Translation strings for English, Pashto, and Dari |
| `translation_helper.py` | `WidgetRegistry` — live UI translation refresh without restart |
| `language_selector.py` | Language-switcher widget for the top bar |
| `rtl_widgets.py` | RTL-aware CustomTkinter widget variants |
| `base_page.py` | Shared base class used by all pages |
| `utils.py` | Validation, formatting, and shared UI helpers |
| `font.py` | Font loading helpers |
| `cameras.json` / `camera_config.txt` | Saved camera configuration |
| `recognition_settings.json` | Saved recognition tuning values |
| `language_config.json` | Saved language preference |
| `LOCALIZATION_GUIDE.md` | Guide for adding a new UI language |

## Database Schema

| Table | Purpose | Key Columns |
|---|---|---|
| `users` | Admin / Super Admin accounts | `username`, `password`, `role`, optional `face_embedding` / `palm_embedding` / `iris_embedding` / `fingerprint_id` for biometric admin login |
| `students` | Student profiles | `student_id`, `name`, `roll_no`, `department`, `year`, `face_embedding`, `palm_embedding`, `iris_embedding`, `fingerprint_id` |
| `attendance` | One row per attendance mark | `student_id`, `date`, `time`, `status`, `method` (which modality marked it), `admin_id`/`admin_name`, `attendance_image_path` |
| `student_face_embeddings` | Multiple face samples per student for higher accuracy | `student_id`, `embedding`, `sample_index` |

## Localization and RTL Support

The interface is fully available in **English**, **Pashto**, and **Dari**, switchable live from the top bar without restarting the app. Right-to-left languages get a mirrored layout (sidebar position, widget alignment, icon order), and dates for Pashto/Dari are shown using the Solar Hijri (Jalali) calendar with Eastern Arabic numerals — via a pure-Python conversion, no extra date library required. See `LOCALIZATION_GUIDE.md` for the 3-step process to add another language.

## Implementation Notes

- **Face recognition** is the primary modality — a full deep-learning pipeline (DeepFace / VGG-Face + MTCNN) with multi-sample enrollment and a tunable confirmation buffer for accuracy.
- **Fingerprint recognition** depends on external sensor hardware and Arduino firmware implementing a simple serial protocol (`ENROLL:<id>`, `DELETE:<id>`, `ID:<id>`).
- **Palm and iris recognition** currently use lightweight OpenCV-based feature comparison (normalized image patches with a similarity threshold) as a working proof-of-concept for the four-modality architecture, rather than production-grade palmprint minutiae or iris-segmentation algorithms — a natural next step for anyone extending this project.

## License

No license file is currently included. If you plan to make this repository public, consider adding one — GitHub's *Add file → Create new file → LICENSE* flow offers common templates (e.g., MIT for permissive use, or a note restricting use to academic purposes).

## Acknowledgments

Built with [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [OpenCV](https://opencv.org/), [DeepFace](https://github.com/serengil/deepface), [PyMySQL](https://github.com/PyMySQL/PyMySQL), [openpyxl](https://openpyxl.readthedocs.io/), and [Matplotlib](https://matplotlib.org/).

## Author

**Abid Khan**
Developed as part of an undergraduate thesis project at Kabul University on multi-modal biometric attendance systems.
