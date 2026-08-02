import customtkinter as ctk
from tkinter import ttk, filedialog
import threading
import os
from datetime import datetime, timedelta
from tkcalendar import DateEntry

from config import COLORS
from utils import show_toast, format_date, format_time, get_current_date, LoadingDialog
from db import db
from languages import tr, trd
from rtl_widgets import RTLTextHandler


class AttendanceModule(ctk.CTkFrame):
    """Attendance viewing, management, and export interface."""

    def __init__(self, parent, user_data=None):
        super().__init__(parent, fg_color=COLORS['bg_light'])
        self.parent = parent
        self.user_data = user_data or {}
        self.attendance_records = []
        self.current_records = []
        self.create_ui()
        self.load_attendance()

    def create_ui(self):
        header_frame = ctk.CTkFrame(self, fg_color=COLORS['primary'], height=80)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)

        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(fill="both", expand=True, padx=30, pady=20)

        ctk.CTkLabel(
            header_content,
            text=trd("attendance_records"),
            font=("Roboto", 24, "bold"),
            text_color="white"
        ).pack(side="left")

        export_btn = ctk.CTkButton(
            header_content,
            text=trd("export_excel"),
            font=("Roboto", 14, "bold"),
            fg_color=COLORS['success'],
            hover_color=COLORS['info'],
            height=40,
            corner_radius=8,
            command=self.open_export_dialog
        )
        export_btn.pack(side="right")

        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.pack(fill="both", expand=True, padx=20, pady=20)

        filter_frame = ctk.CTkFrame(content_frame, fg_color="white", corner_radius=10)
        filter_frame.pack(fill="x", pady=(0, 15))

        filter_inner = ctk.CTkFrame(filter_frame, fg_color="transparent")
        filter_inner.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(filter_inner, text=trd("date_label"), font=("Roboto", 13, "bold")).pack(side="left", padx=(0, 10))

        self.date_picker = DateEntry(
            filter_inner,
            width=15,
            background=COLORS['primary'],
            foreground='white',
            borderwidth=2,
            font=("Roboto", 14),
            date_pattern='yyyy-mm-dd',
            state='readonly'
        )
        self.date_picker.pack(side="left", padx=(0, 10))
        self.date_picker.bind("<<DateEntrySelected>>", lambda e: self.apply_filters())

        ctk.CTkButton(
            filter_inner,
            text=trd("today"),
            width=80,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color=COLORS['info'],
            hover_color=COLORS['secondary'],
            command=self.set_today
        ).pack(side="left", padx=(0, 5))

        ctk.CTkButton(
            filter_inner,
            text=trd("yesterday"),
            width=90,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color=COLORS['info'],
            hover_color=COLORS['secondary'],
            command=self.set_yesterday
        ).pack(side="left", padx=(0, 15))

        ctk.CTkLabel(filter_inner, text=trd("department_label"), font=("Roboto", 13, "bold")).pack(side="left", padx=(0, 10))

        self.dept_filter = ctk.CTkComboBox(
            filter_inner,
            width=180,
            height=35,
            values=["All", "Computer Science", "Information Technology", "Electronics", "Mechanical", "Civil", "Electrical"],
            font=("Roboto", 12)
        )
        self.dept_filter.set("All")
        self.dept_filter.pack(side="left", padx=(0, 15))

        ctk.CTkButton(
            filter_inner,
            text=trd("filter"),
            width=100,
            height=35,
            font=("Roboto", 13, "bold"),
            fg_color=COLORS['primary'],
            hover_color=COLORS['secondary'],
            command=self.apply_filters
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            filter_inner,
            text=trd("clear_filter"),
            width=100,
            height=35,
            font=("Roboto", 13, "bold"),
            fg_color="gray",
            hover_color="#6b7280",
            command=self.clear_filters
        ).pack(side="left")

        table_frame = ctk.CTkFrame(content_frame, fg_color="white", corner_radius=10)
        table_frame.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="white",
            foreground="black",
            rowheight=35,
            fieldbackground="white",
            font=("Roboto", 11)
        )
        style.configure(
            "Treeview.Heading",
            background=COLORS['primary'],
            foreground="white",
            font=("Roboto", 12, "bold")
        )
        style.map("Treeview", background=[("selected", COLORS['info'])])

        tree_container = ctk.CTkFrame(table_frame, fg_color="transparent")
        tree_container.pack(fill="both", expand=True, padx=10, pady=10)

        columns = (
            "ID", "Student ID", "Name", "Roll No", "Department", "Year",
            "Date", "Time", "Method", "Marked By", "Status"
        )
        # Map each internal column id -> (translation key, record field used for sorting)
        self._col_keys = {
            "ID": "att_id",
            "Student ID": "att_student_id",
            "Name": "att_name",
            "Roll No": "att_roll_no",
            "Department": "department",
            "Year": "year",
            "Date": "date",
            "Time": "att_time",
            "Method": "att_method",
            "Marked By": "att_marked_by",
            "Status": "att_status",
        }
        self._col_fields = {
            "ID": "id",
            "Student ID": "student_id",
            "Name": "name",
            "Roll No": "roll_no",
            "Department": "department",
            "Year": "year",
            "Date": "date",
            "Time": "time",
            "Method": "method",
            "Marked By": "admin_name",
            "Status": "status",
        }
        self._sort_col = None
        self._sort_reverse = False

        self.tree = ttk.Treeview(tree_container, columns=columns, show="tree headings", height=15)

        self.tree.column("#0", width=0, stretch=False)
        widths = {
            "ID": 50,
            "Student ID": 120,
            "Name": 180,
            "Roll No": 100,
            "Department": 150,
            "Year": 90,
            "Date": 120,
            "Time": 100,
            "Method": 110,
            "Marked By": 150,
            "Status": 100,
        }
        for col in columns:
            self.tree.heading(
                col,
                text=trd(self._col_keys.get(col, col)),
                anchor="center",
                command=lambda c=col: self._sort_by(c)
            )
            self.tree.column(col, width=widths.get(col, 120), anchor="center")
        self.tree.column("Name", anchor="w")

        vsb = ttk.Scrollbar(tree_container, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_container, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        self.tree.tag_configure("evenrow", background="#f8fafc")
        self.tree.tag_configure("oddrow", background="white")
        self.tree.tag_configure("present", foreground=COLORS['success'])

        action_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
        action_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkButton(
            action_frame,
            text=trd("delete_selected"),
            width=150,
            height=40,
            font=("Roboto", 13, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            corner_radius=8,
            command=self.delete_record
        ).pack(side="left", padx=(0, 10))

        self.stats_label = ctk.CTkLabel(
            action_frame,
            text=trd("total_records"),
            font=("Roboto", 13, "bold"),
            text_color=COLORS['primary']
        )
        self.stats_label.pack(side="right")
        
    def set_today(self):
        self.date_picker.set_date(datetime.now())
        self.apply_filters()

    def set_yesterday(self):
        yesterday = datetime.now() - timedelta(days=1)
        self.date_picker.set_date(yesterday)
        self.apply_filters()

    def load_attendance(self):
        self.attendance_records = db.get_attendance() or []
        self.display_records(self.attendance_records)

    def display_records(self, records):
        self.current_records = records or []
        self._sort_records(self.current_records)

        for item in self.tree.get_children():
            self.tree.delete(item)

        for idx, record in enumerate(self.current_records):
            tag = "evenrow" if idx % 2 == 0 else "oddrow"
            status_raw = str(record.get('status') or 'Present')
            if status_raw.lower() == "present":
                status_disp = trd("att_present")
            elif status_raw.lower() == "absent":
                status_disp = trd("att_absent")
            else:
                status_disp = status_raw
            self.tree.insert("", "end", values=(
                record.get('id'),
                record.get('student_id'),
                record.get('name'),
                record.get('roll_no') or "N/A",
                record.get('department') or "N/A",
                record.get('year') or "N/A",
                format_date(record.get('date')),
                format_time(record.get('time')),
                record.get('method') or "Face",
                record.get('admin_name') or "N/A",
                status_disp
            ), tags=(tag, "present"))

        self.stats_label.configure(text=f'{trd("total_records_label")} {len(self.current_records)}')

    # ---------- Column sorting ----------
    def _sort_records(self, records):
        """Sort the given list of record dicts in place by the active column."""
        col = self._sort_col
        if not col:
            return
        field = self._col_fields.get(col)
        if not field:
            return

        def is_num(v):
            if v is None or v == "":
                return False
            try:
                float(str(v).strip())
                return True
            except (ValueError, TypeError):
                return False

        nonblank = [r.get(field) for r in records if r.get(field) not in (None, "")]
        numeric_col = bool(nonblank) and all(is_num(v) for v in nonblank)

        def key(r):
            v = r.get(field)
            blank = v is None or v == ""
            if blank:
                return (1, float("inf") if numeric_col else "")
            if numeric_col:
                return (0, float(str(v).strip()))
            if isinstance(v, timedelta):
                return (0, v.total_seconds())
            if hasattr(v, "isoformat"):
                return (0, v.isoformat())
            return (0, str(v).lower())

        records.sort(key=key, reverse=self._sort_reverse)

    def _update_sort_indicators(self, active_col):
        arrow = " \u25bc" if self._sort_reverse else " \u25b2"
        for col, tkey in self._col_keys.items():
            label = trd(tkey)
            if col == active_col:
                label = label + arrow
            self.tree.heading(col, text=label)

    def _sort_by(self, col):
        if self._col_fields.get(col) is None:
            return
        if self._sort_col == col:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_col = col
            self._sort_reverse = False
        self._update_sort_indicators(col)
        self.display_records(self.current_records)

    def apply_filters(self):
        date = self.date_picker.get_date().strftime("%Y-%m-%d")
        department = self.dept_filter.get()

        date_filter = date if date else None
        dept_filter = department if department != "All" else None

        records = db.get_attendance(date=date_filter, department=dept_filter) or []
        self.display_records(records)

    def clear_filters(self):
        self.date_picker.set_date(datetime.now())
        self.dept_filter.set("All")
        self.load_attendance()

    def delete_record(self):
        selected = self.tree.selection()
        if not selected:
            show_toast(self, trd("select_record_delete"), "warning")
            return

        values = self.tree.item(selected[0])['values']
        record_id = values[0]
        name = values[2]

        confirm_window = ctk.CTkToplevel(self)
        confirm_window.title(trd("confirm_delete_title"))
        confirm_window.geometry("400x180")
        confirm_window.resizable(False, False)
        confirm_window.grab_set()
        confirm_window.transient(self)

        frame = ctk.CTkFrame(confirm_window, fg_color=COLORS['bg_light'])
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            frame,
            text=trd("confirm_deletion"),
            font=("Roboto", 16, "bold"),
            text_color=COLORS['danger']
        ).pack(pady=(0, 10))
        ctk.CTkLabel(
            frame,
            text=f'{trd("delete_record_confirm").replace("this student", name)}',
            font=("Roboto", 12)
        ).pack(pady=(0, 20))

        def confirm_delete():
            success = db.delete_attendance(record_id)
            if success:
                show_toast(self, trd("record_deleted_success"), "success")
                confirm_window.destroy()
                self.apply_filters()
            else:
                show_toast(confirm_window, trd("record_delete_failed"), "error")

        button_frame = ctk.CTkFrame(frame, fg_color="transparent")
        button_frame.pack()

        ctk.CTkButton(
            button_frame,
            text=trd("yes"),
            width=130,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color=COLORS['danger'],
            hover_color="#dc2626",
            command=confirm_delete
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            button_frame,
            text=trd("no"),
            width=130,
            height=35,
            font=("Roboto", 12, "bold"),
            fg_color="gray",
            hover_color="#6b7280",
            command=confirm_window.destroy
        ).pack(side="left")

    def open_export_dialog(self):
        """Ask the user for a time period and scope, then export an Excel report."""
        is_rtl = RTLTextHandler.is_rtl()
        anchor = "e" if is_rtl else "w"

        dialog = ctk.CTkToplevel(self)
        dialog.title(trd("export_options"))
        dialog.geometry("520x580")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.configure(fg_color=COLORS['bg_light'])

        # Center over the parent window
        dialog.update_idletasks()
        try:
            px = self.winfo_rootx() + (self.winfo_width() // 2) - 260
            py = self.winfo_rooty() + (self.winfo_height() // 2) - 290
            dialog.geometry(f"520x580+{max(px, 0)}+{max(py, 0)}")
        except Exception:
            pass
        dialog.after(120, dialog.grab_set)

        container = ctk.CTkFrame(dialog, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=24, pady=20)

        ctk.CTkLabel(
            container, text=trd("export_options"),
            font=("Roboto", 18, "bold"), text_color=COLORS['primary']
        ).pack(anchor=anchor, pady=(0, 14))

        # ---- Time period ----
        ctk.CTkLabel(container, text=trd("export_period") + ":",
                     font=("Roboto", 13, "bold")).pack(anchor=anchor)
        period_options = [
            ("day", trd("period_day")),
            ("week", trd("period_week")),
            ("month", trd("period_month")),
            ("four_month", trd("period_four_month")),
        ]
        period_disp_to_val = {disp: val for val, disp in period_options}
        period_var = ctk.StringVar(value=period_options[0][1])
        ctk.CTkOptionMenu(
            container, values=[disp for _, disp in period_options],
            variable=period_var, height=38,
            fg_color="white", text_color="black",
            button_color=COLORS['primary'], button_hover_color=COLORS['secondary']
        ).pack(anchor=anchor, fill="x", pady=(2, 14))

        # ---- Scope ----
        ctk.CTkLabel(container, text=trd("export_include") + ":",
                     font=("Roboto", 13, "bold")).pack(anchor=anchor)
        scope_options = [
            ("all", trd("include_all")),
            ("student", trd("include_student")),
            ("department", trd("include_department")),
        ]
        scope_disp_to_val = {disp: val for val, disp in scope_options}
        scope_var = ctk.StringVar(value=scope_options[0][1])

        # Build student / department lists once
        students = db.get_all_students() or []
        student_map = {}
        student_displays = []
        for s in students:
            disp = f"{s.get('name', '')} ({s.get('student_id', '')})"
            student_map[disp] = s.get('student_id')
            student_displays.append(disp)
        departments = sorted({
            (s.get('department') or '').strip()
            for s in students if (s.get('department') or '').strip()
        })

        pick_student_var = ctk.StringVar(value=student_displays[0] if student_displays else "")
        pick_dept_var = ctk.StringVar(value=departments[0] if departments else "")

        def render_scope(*_):
            for c in scope_holder.winfo_children():
                c.destroy()
            scope_val = scope_disp_to_val.get(scope_var.get(), "all")
            if scope_val == "student":
                ctk.CTkLabel(scope_holder, text=trd("select_student") + ":",
                             font=("Roboto", 12, "bold")).pack(anchor=anchor, pady=(4, 0))
                if student_displays:
                    ctk.CTkOptionMenu(
                        scope_holder, values=student_displays, variable=pick_student_var,
                        height=36, fg_color="white", text_color="black",
                        button_color=COLORS['primary'], button_hover_color=COLORS['secondary']
                    ).pack(anchor=anchor, fill="x", pady=(2, 0))
                else:
                    ctk.CTkLabel(scope_holder, text=trd("no_students_scope"),
                                 text_color="gray").pack(anchor=anchor)
            elif scope_val == "department":
                ctk.CTkLabel(scope_holder, text=trd("select_department") + ":",
                             font=("Roboto", 12, "bold")).pack(anchor=anchor, pady=(4, 0))
                if departments:
                    ctk.CTkOptionMenu(
                        scope_holder, values=departments, variable=pick_dept_var,
                        height=36, fg_color="white", text_color="black",
                        button_color=COLORS['primary'], button_hover_color=COLORS['secondary']
                    ).pack(anchor=anchor, fill="x", pady=(2, 0))
                else:
                    ctk.CTkLabel(scope_holder, text=trd("no_students_scope"),
                                 text_color="gray").pack(anchor=anchor)

        ctk.CTkOptionMenu(
            container, values=[disp for _, disp in scope_options],
            variable=scope_var, height=38, command=render_scope,
            fg_color="white", text_color="black",
            button_color=COLORS['primary'], button_hover_color=COLORS['secondary']
        ).pack(anchor=anchor, fill="x", pady=(2, 10))

        scope_holder = ctk.CTkFrame(container, fg_color="transparent")
        scope_holder.pack(fill="x")
        render_scope()

        # ---- Buttons ----
        btns = ctk.CTkFrame(container, fg_color="transparent")
        btns.pack(fill="x", pady=(20, 0))

        def on_export():
            period_val = period_disp_to_val.get(period_var.get(), "day")
            scope_val = scope_disp_to_val.get(scope_var.get(), "all")
            scope_student = student_map.get(pick_student_var.get()) if scope_val == "student" else None
            scope_dept = pick_dept_var.get() if scope_val == "department" else None

            if scope_val == "student" and not scope_student:
                show_toast(dialog, trd("no_students_scope"), "warning")
                return
            if scope_val == "department" and not scope_dept:
                show_toast(dialog, trd("no_students_scope"), "warning")
                return

            anchor_date = self.date_picker.get_date()
            start, end = self._compute_date_range(period_val, anchor_date)

            default_name = f"attendance_{period_val}_{end.strftime('%Y_%m_%d')}.xlsx"
            filepath = filedialog.asksaveasfilename(
                parent=dialog,
                title=trd("export_options"),
                defaultextension=".xlsx",
                initialfile=default_name,
                filetypes=[("Excel Workbook", "*.xlsx")]
            )
            if not filepath:
                return

            dialog.destroy()
            threading.Thread(
                target=self._run_export,
                args=(period_val, start, end, scope_val, scope_student, scope_dept, filepath),
                daemon=True
            ).start()

        ctk.CTkButton(
            btns, text=trd("generate_export"), height=40,
            font=("Roboto", 13, "bold"), corner_radius=8,
            fg_color=COLORS['success'], hover_color=COLORS['info'],
            command=on_export
        ).pack(side="left", padx=(0, 10))
        ctk.CTkButton(
            btns, text=trd("cancel"), height=40,
            font=("Roboto", 13, "bold"), corner_radius=8,
            fg_color="gray", hover_color="#6b7280",
            command=dialog.destroy
        ).pack(side="left")

    def _compute_date_range(self, period, anchor_date):
        """Return (start_date, end_date) for the chosen period, anchored on anchor_date."""
        d = anchor_date

        def last_day_of_month(year, month):
            if month == 12:
                nxt = datetime(year + 1, 1, 1).date()
            else:
                nxt = datetime(year, month + 1, 1).date()
            return nxt - timedelta(days=1)

        if period == "week":
            start = d - timedelta(days=d.weekday())  # Monday of that week
            return start, start + timedelta(days=6)   # through Sunday
        if period == "month":
            return d.replace(day=1), last_day_of_month(d.year, d.month)
        if period == "four_month":
            m, y = d.month - 3, d.year
            while m <= 0:
                m += 12
                y -= 1
            return datetime(y, m, 1).date(), last_day_of_month(d.year, d.month)
        # default: single day
        return d, d

    def _as_date(self, v):
        """Coerce a DB/date value into a datetime.date (or None)."""
        if v is None:
            return None
        if isinstance(v, datetime):
            return v.date()
        if isinstance(v, str):
            try:
                return datetime.strptime(v[:10], "%Y-%m-%d").date()
            except Exception:
                return None
        # Assume it is already a date-like object
        if hasattr(v, "year") and hasattr(v, "month") and hasattr(v, "day"):
            return v
        return None

    def _resolve_path(self, path):
        if not path:
            return None
        if os.path.isabs(path):
            return path
        return os.path.abspath(path)

    def _apply_protection(self, wb, ws):
        """Re-apply the same sheet/workbook protection used by the original export."""
        try:
            from openpyxl.worksheet.protection import SheetProtection
            ws.protection = SheetProtection(sheet=True, objects=True, scenarios=True)
            ws.protection.set_password("attendance2026")
            wb.security.lockStructure = True
            wb.security.workbookPassword = "attendance2026"
        except Exception as e:
            print(f"Protection warning: {e}")

    def _run_export(self, period, start, end, scope_val, scope_student, scope_dept, filepath):
        try:
            self.after(0, lambda: setattr(
                self, 'loading_dialog',
                LoadingDialog(self, trd("exporting_title"), trd("preparing_export"))
            ))

            students = db.get_all_students() or []
            if scope_val == "student" and scope_student:
                roster = [s for s in students if s.get('student_id') == scope_student]
            elif scope_val == "department" and scope_dept:
                roster = [s for s in students if (s.get('department') or '') == scope_dept]
            else:
                roster = students

            dept_q = scope_dept if scope_val == "department" else None
            stu_q = scope_student if scope_val == "student" else None
            records = db.get_attendance_range(start, end, department=dept_q, student_id=stu_q) or []

            if period == "day":
                if not roster:
                    self._finish_export(None, trd("no_students_scope"), "warning")
                    return
                self._build_detailed_day_workbook(roster, records, start, filepath)
            else:
                class_days = sorted({d for d in (self._as_date(r.get('date')) for r in records) if d})
                if not class_days:
                    self._finish_export(None, trd("no_data_period"), "warning")
                    return
                if not roster:
                    self._finish_export(None, trd("no_students_scope"), "warning")
                    return
                self._build_summary_range_workbook(period, roster, records, class_days, start, end, filepath)

            self._finish_export(
                f'{trd("export_success")}: {os.path.basename(filepath)}', None, "success"
            )
        except Exception as e:
            self._finish_export(None, f'{trd("export_failed")}: {str(e)}', "error")

    def _finish_export(self, success_msg, warn_or_error_msg, level):
        if hasattr(self, 'loading_dialog'):
            self.after(0, lambda: self.loading_dialog.close())
        msg = success_msg if success_msg else warn_or_error_msg
        if msg:
            self.after(0, lambda m=msg, lv=level: show_toast(self, m, lv))

    def _build_detailed_day_workbook(self, roster, records, day_date, filepath):
        """One row per student for a single day: present rows + absent rows, with photos."""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.drawing.image import Image as XLImage
        from openpyxl.utils import get_column_letter

        rec_by_id = {}
        for r in records:
            rec_by_id.setdefault(r.get('student_id'), r)

        headers = [
            trd("att_id"), trd("att_student_id"), trd("att_name"), trd("att_roll_no"),
            trd("department"), trd("year"), trd("date"), trd("att_time"),
            trd("att_method"), trd("att_marked_by"), trd("att_status"),
            trd("registered_photo"), trd("attendance_photo")
        ]
        ncol = len(headers)

        wb = Workbook()
        ws = wb.active
        ws.title = "Attendance"

        thin = Side(style="thin", color="D9E2F3")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        header_fill = PatternFill("solid", fgColor="1F4E78")
        header_font = Font(color="FFFFFF", bold=True)
        title_font = Font(color="1F4E78", bold=True, size=14)
        present_fill = PatternFill("solid", fgColor="C6EFCE")
        present_font = Font(color="006100", bold=True)
        absent_fill = PatternFill("solid", fgColor="FFC7CE")
        absent_font = Font(color="9C0006", bold=True)
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)

        ws.cell(row=1, column=1, value=trd("attendance_records")).font = title_font
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
        ws.cell(row=1, column=1).alignment = center
        ws.cell(row=2, column=1,
                value=f'{trd("report_period")}: {trd("period_day")}   |   {format_date(day_date)}')
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
        ws.cell(row=2, column=1).alignment = center

        header_row = 4
        for ci, h in enumerate(headers, start=1):
            c = ws.cell(row=header_row, column=ci, value=h)
            c.fill = header_fill
            c.font = header_font
            c.alignment = center
            c.border = border

        roster_sorted = sorted(
            roster, key=lambda s: (str(s.get('department') or ''), str(s.get('name') or '').lower())
        )
        r_i = header_row
        for s in roster_sorted:
            r_i += 1
            sid = s.get('student_id')
            rec = rec_by_id.get(sid)
            present = rec is not None

            ws.cell(row=r_i, column=1, value=r_i - header_row)
            ws.cell(row=r_i, column=2, value=sid)
            ws.cell(row=r_i, column=3, value=s.get('name', ''))
            ws.cell(row=r_i, column=4, value=s.get('roll_no', ''))
            ws.cell(row=r_i, column=5, value=s.get('department', ''))
            ws.cell(row=r_i, column=6, value=s.get('year', ''))
            ws.cell(row=r_i, column=7, value=format_date(day_date))
            ws.cell(row=r_i, column=8, value=(format_time(rec.get('time')) if present else ''))
            ws.cell(row=r_i, column=9, value=((rec.get('method') or 'Face') if present else ''))
            ws.cell(row=r_i, column=10, value=((rec.get('admin_name') or 'N/A') if present else ''))
            st = ws.cell(row=r_i, column=11,
                         value=(trd("att_present") if present else trd("att_absent")))
            st.fill = present_fill if present else absent_fill
            st.font = present_font if present else absent_font

            ws.row_dimensions[r_i].height = 60

            reg = self._resolve_path(s.get('photo_path'))
            if reg and os.path.exists(reg):
                try:
                    img = XLImage(reg)
                    img.width = 55
                    img.height = 55
                    ws.add_image(img, f"{get_column_letter(12)}{r_i}")
                except Exception as e:
                    print(f"Registered photo warning: {e}")

            if present:
                att = self._resolve_path(rec.get('attendance_image_path'))
                if att and os.path.exists(att):
                    try:
                        img = XLImage(att)
                        img.width = 55
                        img.height = 55
                        ws.add_image(img, f"{get_column_letter(13)}{r_i}")
                    except Exception as e:
                        print(f"Attendance photo warning: {e}")

        last_row = max(r_i, header_row)
        for row in ws.iter_rows(min_row=header_row, max_row=last_row, min_col=1, max_col=ncol):
            for cell in row:
                cell.border = border
                cell.alignment = center

        widths = [6, 18, 22, 10, 18, 10, 16, 12, 12, 18, 12, 12, 12]
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w

        last_col = get_column_letter(ncol)
        ws.auto_filter.ref = f"A{header_row}:{last_col}{last_row}"
        ws.freeze_panes = f"A{header_row + 1}"

        self._apply_protection(wb, ws)
        wb.save(filepath)

    def _build_summary_range_workbook(self, period, roster, records, class_days, start, end, filepath):
        """Present/absent matrix: students x class days, plus per-student totals."""
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        present_pairs = set()
        for r in records:
            d = self._as_date(r.get('date'))
            if d:
                present_pairs.add((r.get('student_id'), d))

        period_label = {
            "week": trd("period_week"),
            "month": trd("period_month"),
            "four_month": trd("period_four_month"),
        }.get(period, trd("period_day"))

        wb = Workbook()
        ws = wb.active
        ws.title = "Summary"

        thin = Side(style="thin", color="D9E2F3")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        header_fill = PatternFill("solid", fgColor="1F4E78")
        header_font = Font(color="FFFFFF", bold=True)
        title_font = Font(color="1F4E78", bold=True, size=14)
        present_fill = PatternFill("solid", fgColor="C6EFCE")
        present_font = Font(color="006100", bold=True)
        absent_fill = PatternFill("solid", fgColor="FFC7CE")
        absent_font = Font(color="9C0006", bold=True)
        center = Alignment(horizontal="center", vertical="center", wrap_text=True)

        base_headers = [trd("att_id"), trd("att_student_id"), trd("att_name"),
                        trd("att_roll_no"), trd("department")]
        day_headers = [d.strftime("%m/%d") for d in class_days]
        tail_headers = [trd("present_days"), trd("absent_days"),
                        trd("total_days"), trd("attendance_percent")]
        headers = base_headers + day_headers + tail_headers
        ncol = len(headers)
        total_days = len(class_days)

        ws.cell(row=1, column=1, value=trd("summary_title")).font = title_font
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
        ws.cell(row=1, column=1).alignment = center
        ws.cell(row=2, column=1,
                value=f'{trd("report_period")}: {period_label}   |   {format_date(start)}  -  {format_date(end)}')
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
        ws.cell(row=2, column=1).alignment = center
        ws.cell(row=3, column=1,
                value=f'\u2713 = {trd("att_present")}      \u2717 = {trd("att_absent")}')
        ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=ncol)
        ws.cell(row=3, column=1).alignment = center

        header_row = 5
        for ci, h in enumerate(headers, start=1):
            c = ws.cell(row=header_row, column=ci, value=h)
            c.fill = header_fill
            c.font = header_font
            c.alignment = center
            c.border = border

        roster_sorted = sorted(
            roster, key=lambda s: (str(s.get('department') or ''), str(s.get('name') or '').lower())
        )
        r_i = header_row
        for s in roster_sorted:
            r_i += 1
            sid = s.get('student_id')
            ws.cell(row=r_i, column=1, value=r_i - header_row)
            ws.cell(row=r_i, column=2, value=sid)
            ws.cell(row=r_i, column=3, value=s.get('name', ''))
            ws.cell(row=r_i, column=4, value=s.get('roll_no', ''))
            ws.cell(row=r_i, column=5, value=s.get('department', ''))

            present_count = 0
            for di, d in enumerate(class_days):
                col = 6 + di
                is_present = (sid, d) in present_pairs
                cell = ws.cell(row=r_i, column=col, value=("\u2713" if is_present else "\u2717"))
                cell.fill = present_fill if is_present else absent_fill
                cell.font = present_font if is_present else absent_font
                if is_present:
                    present_count += 1

            absent_count = total_days - present_count
            pct = round((present_count / total_days) * 100, 1) if total_days else 0
            ws.cell(row=r_i, column=6 + total_days, value=present_count)
            ws.cell(row=r_i, column=7 + total_days, value=absent_count)
            ws.cell(row=r_i, column=8 + total_days, value=total_days)
            ws.cell(row=r_i, column=9 + total_days, value=pct)

        last_row = max(r_i, header_row)
        for row in ws.iter_rows(min_row=header_row, max_row=last_row, min_col=1, max_col=ncol):
            for cell in row:
                cell.border = border
                cell.alignment = center

        ws.column_dimensions['A'].width = 6
        ws.column_dimensions['B'].width = 16
        ws.column_dimensions['C'].width = 24
        ws.column_dimensions['D'].width = 10
        ws.column_dimensions['E'].width = 18
        for di in range(total_days):
            ws.column_dimensions[get_column_letter(6 + di)].width = 7
        for off in range(4):
            ws.column_dimensions[get_column_letter(6 + total_days + off)].width = 13

        last_col = get_column_letter(ncol)
        ws.auto_filter.ref = f"A{header_row}:{last_col}{last_row}"
        ws.freeze_panes = ws.cell(row=header_row + 1, column=6)

        self._apply_protection(wb, ws)
        wb.save(filepath)
