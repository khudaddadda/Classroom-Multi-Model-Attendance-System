import pymysql
from pymysql import Error
import json
from datetime import datetime, timedelta
from config import (
    DB_CONFIG, TABLE_USERS, TABLE_STUDENTS, 
    TABLE_ATTENDANCE, TABLE_FACE_EMBEDDINGS
)



class Database:
    """Database handler class for MySQL operations"""

    def __init__(self):
        self.connection = None
        self.create_database()
        self.connect()
        self.create_tables()

    def create_database(self):
        """Create database if it doesn't exist"""
        try:
            connection = pymysql.connect(
                host=DB_CONFIG['host'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password'],
                port=DB_CONFIG['port']
            )
            cursor = connection.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
            cursor.close()
            connection.close()
            print(f" Database '{DB_CONFIG['database']}' ready")
        except Error as e:
            print(f" Error creating database: {e}")

    def connect(self):
        """Establish database connection"""
        try:
            self.connection = pymysql.connect(
                host=DB_CONFIG['host'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password'],
                database=DB_CONFIG['database'],
                port=DB_CONFIG['port'],
                autocommit=True
            )
            print(" Database connected successfully")
        except Error as e:
            print(f" Error connecting to database: {e}")
            self.connection = None

    def create_tables(self):
        """Create all required tables"""
        if not self.connection:
            return

        cursor = self.connection.cursor()

        # Users table
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {TABLE_USERS} (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                name VARCHAR(255) NOT NULL,
                role ENUM('super_admin', 'admin') NOT NULL DEFAULT 'admin',
                face_embedding LONGTEXT,
                palm_embedding LONGTEXT,
                iris_embedding LONGTEXT,
                fingerprint_id INT UNIQUE DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        """
        
        last code
        try:
            cursor.execute(f"SHOW COLUMNS FROM {TABLE_USERS} LIKE 'role'")
            role_column = cursor.fetchone()
            if not role_column:
                cursor.execute(
                    f"ALTER TABLE {TABLE_USERS} "
                    "ADD COLUMN role ENUM('super_admin', 'admin') NOT NULL DEFAULT 'admin' AFTER name"
                )
                print(" Added 'role' column to users table")
        except Exception as e:
            print(f" Role migration warning: {e}")
            
            """
            #add migration logic
        try:
            cursor.execute(f"SHOW COLUMNS FROM {TABLE_USERS} LIKE 'role'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_USERS} "
                    "ADD COLUMN role ENUM('super_admin', 'admin') NOT NULL DEFAULT 'admin' AFTER name"
                )
                print("Added 'role' column to users table")

            cursor.execute(f"SHOW COLUMNS FROM {TABLE_USERS} LIKE 'palm_embedding'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_USERS} "
                    "ADD COLUMN palm_embedding LONGTEXT NULL AFTER face_embedding"
                )
                print("Added 'palm_embedding' column to users table")

            cursor.execute(f"SHOW COLUMNS FROM {TABLE_USERS} LIKE 'iris_embedding'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_USERS} "
                    "ADD COLUMN iris_embedding LONGTEXT NULL AFTER palm_embedding"
                )
                print("Added 'iris_embedding' column to users table")

            cursor.execute(f"SHOW COLUMNS FROM {TABLE_USERS} LIKE 'fingerprint_id'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_USERS} "
                    "ADD COLUMN fingerprint_id INT NULL AFTER iris_embedding"
                )
                print("Added 'fingerprint_id' column to users table")

        except Exception as e:
            print(f"Users table migration warning: {e}")
            
            
        # --- Safe migration for students table ---
        try:
            cursor.execute(f"SHOW COLUMNS FROM {TABLE_STUDENTS} LIKE 'palm_embedding'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_STUDENTS} "
                    "ADD COLUMN palm_embedding LONGTEXT NULL AFTER face_embedding"
                )
                print("Added 'palm_embedding' column to students table")

            cursor.execute(f"SHOW COLUMNS FROM {TABLE_STUDENTS} LIKE 'iris_embedding'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_STUDENTS} "
                    "ADD COLUMN iris_embedding LONGTEXT NULL AFTER palm_embedding"
                )
                print("Added 'iris_embedding' column to students table")

            cursor.execute(f"SHOW COLUMNS FROM {TABLE_STUDENTS} LIKE 'fingerprint_id'")
            if not cursor.fetchone():
                cursor.execute(
                    f"ALTER TABLE {TABLE_STUDENTS} "
                    "ADD COLUMN fingerprint_id INT NULL AFTER iris_embedding"
                )
                print("Added 'fingerprint_id' column to students table")

        except Exception as e:
            print(f"Students table migration warning: {e}")
            
            

        # Students table
            # Students table
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {TABLE_STUDENTS} (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    student_id VARCHAR(50) UNIQUE NOT NULL,
                    name VARCHAR(255) NOT NULL,
                    roll_no VARCHAR(50) UNIQUE NOT NULL,
                    department VARCHAR(100) NOT NULL,
                    year VARCHAR(20) NOT NULL,
                    email VARCHAR(255),
                    phone VARCHAR(20),
                    photo_path TEXT,
                    face_embedding LONGTEXT,
                    palm_embedding LONGTEXT,
                    iris_embedding LONGTEXT,
                    fingerprint_id INT UNIQUE DEFAULT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

        # Attendance table
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {TABLE_ATTENDANCE} (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id VARCHAR(50) NOT NULL,
                name VARCHAR(255) NOT NULL,
                department VARCHAR(100),
                date DATE NOT NULL,
                time TIME NOT NULL,
                status VARCHAR(20) DEFAULT 'Present',
                marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES {TABLE_STUDENTS}(student_id) ON DELETE CASCADE
            )
        """)

        # Safe migration for enhanced attendance report fields
        try:
            attendance_columns = {
                "method": "VARCHAR(50) DEFAULT 'Face' AFTER status",
                "admin_id": "INT NULL AFTER method",
                "admin_name": "VARCHAR(255) NULL AFTER admin_id",
                "attendance_image_path": "TEXT NULL AFTER admin_name"
            }
            for column_name, column_definition in attendance_columns.items():
                cursor.execute(f"SHOW COLUMNS FROM {TABLE_ATTENDANCE} LIKE %s", (column_name,))
                if not cursor.fetchone():
                    cursor.execute(
                        f"ALTER TABLE {TABLE_ATTENDANCE} "
                        f"ADD COLUMN {column_name} {column_definition}"
                    )
                    print(f"Added '{column_name}' column to attendance table")
        except Exception as e:
            print(f"Attendance table migration warning: {e}")

        # Face embeddings table (for multiple samples per student)
        cursor.execute(f"""
            CREATE TABLE IF NOT EXISTS {TABLE_FACE_EMBEDDINGS} (
                id INT AUTO_INCREMENT PRIMARY KEY,
                student_id VARCHAR(50) NOT NULL,
                embedding TEXT NOT NULL,
                sample_index INT DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES {TABLE_STUDENTS}(student_id) ON DELETE CASCADE
            )
        """)

        cursor.close()
        print(" All tables created successfully")

    def execute_query(self, query, params=None):
        """Execute a query and return results"""
        if not self.connection:
            self.connect()

        try:
            cursor = self.connection.cursor(pymysql.cursors.DictCursor)
            cursor.execute(query, params or ())
            results = cursor.fetchall()
            cursor.close()
            return results
        except Error as e:
            print(f" Query error: {e}")
            return None

    def execute_update(self, query, params=None):
        """Execute an update/insert/delete query"""
        if not self.connection:
            self.connect()

        try:
            cursor = self.connection.cursor()
            cursor.execute(query, params or ())
            self.connection.commit()
            cursor.close()
            return True
        except Error as e:
            print(f" Update error: {e}")
            return False

    # ========== User Management ==========
    
    def check_user_exists(self, username):
        """Check if a username already exists"""
        query = f"SELECT id FROM {TABLE_USERS} WHERE username = %s"
        result = self.execute_query(query, (username,))
        return len(result) > 0 if result else False
    def get_user_count(self):
        """Return total number of users"""
        query = f"SELECT COUNT(*) as count FROM {TABLE_USERS}"
        result = self.execute_query(query)
        return result[0]['count'] if result else 0

    def register_user(
        self,
        username,
        password,
        name,
        role,
        face_embedding=None,
        palm_embedding=None,
        iris_embedding=None,
        fingerprint_id=None
    ):
        """Register a new user with optional biometric data"""
        query = f"""
            INSERT INTO {TABLE_USERS}
            (username, password, name, role, face_embedding, palm_embedding, iris_embedding, fingerprint_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        return self.execute_update(
            query,
            (
                username,
                password,
                name,
                role,
                json.dumps(face_embedding) if face_embedding is not None else None,
                json.dumps(palm_embedding) if palm_embedding is not None else None,
                json.dumps(iris_embedding) if iris_embedding is not None else None,
                fingerprint_id
            )
        )

    def verify_user(self, username, password):
        """Verify user credentials"""
        query = f"SELECT * FROM {TABLE_USERS} WHERE username = %s AND password = %s"
        result = self.execute_query(query, (username, password))
        return result[0] if result else None

    def get_all_users(self):
        """Get all users with biometric data"""
        query = f"""
            SELECT id, username, name, role,
                face_embedding, palm_embedding, iris_embedding, fingerprint_id
            FROM {TABLE_USERS}
        """
        return self.execute_query(query)

    # ========== Face Duplicate Checking ==========
    
    def check_duplicate_face_user(self, face_embedding):
        """Check if face embedding already exists for any user"""
        from face_recognition_module import face_recognizer

        query = f"SELECT id, username, name, face_embedding FROM {TABLE_USERS}"
        all_users = self.execute_query(query)

        if not all_users:
            return None

        for user in all_users:
            if user['face_embedding']:
                stored_embedding = json.loads(user['face_embedding'])
                is_match, distance = face_recognizer.compare_embeddings(face_embedding, stored_embedding)
                if is_match:
                    return {
                        'id': user['id'],
                        'username': user['username'],
                        'name': user['name'],
                        'distance': distance
                    }
        return None

    def check_duplicate_face_student(self, face_embedding):
        """Check if face embedding already exists for any student"""
        from face_recognition_module import face_recognizer

        query = f"SELECT id, student_id, name, roll_no, face_embedding FROM {TABLE_STUDENTS}"
        all_students = self.execute_query(query)

        if not all_students:
            return None

        for student in all_students:
            if student['face_embedding']:
                stored_embedding = json.loads(student['face_embedding'])
                is_match, distance = face_recognizer.compare_embeddings(face_embedding, stored_embedding)
                if is_match:
                    return {
                        'id': student['id'],
                        'student_id': student['student_id'],
                        'name': student['name'],
                        'roll_no': student['roll_no'],
                        'distance': distance
                    }
        return None
     # ========== palm Duplicate Checking ==========
    
    def check_duplicate_palm_student(self, palm_embedding):
        """Check if palm embedding already exists for any student"""
        from palm_recognition_module import palm_recognizer
        import json

        query = f"SELECT id, student_id, name, roll_no, palm_embedding FROM {TABLE_STUDENTS}"
        all_students = self.execute_query(query)

        if not all_students:
            return None

        for student in all_students:
            if student['palm_embedding']:
                try:
                    stored_embedding = json.loads(student['palm_embedding'])
                    is_match, distance = palm_recognizer.compare_palm_embeddings(
                        palm_embedding,
                        stored_embedding
                    )
                    if is_match:
                        return {
                            'id': student['id'],
                            'student_id': student['student_id'],
                            'name': student['name'],
                            'roll_no': student['roll_no'],
                            'distance': distance
                        }
                except Exception as e:
                    print(f"Palm duplicate check error for student {student.get('name', 'Unknown')}: {e}")

        return None
    
    #==========fingerprint addang==========
    def get_next_fingerprint_id(self):
        """Get next available fingerprint ID from both users and students"""

        query = f"""
            SELECT MAX(max_id) AS max_id
            FROM (
                SELECT MAX(fingerprint_id) AS max_id FROM {TABLE_USERS}
                UNION ALL
                SELECT MAX(fingerprint_id) AS max_id FROM {TABLE_STUDENTS}
            ) AS combined
        """

        result = self.execute_query(query)

        max_id = result[0]["max_id"] if result and result[0]["max_id"] is not None else 0

        return max_id + 1

    # ========== Student Management ==========
    
    def add_student(
        self,
        student_id,
        name,
        roll_no,
        department,
        year,
        email,
        phone,
        photo_path,
        face_embedding=None,
        palm_embedding=None,
        iris_embedding=None,
        fingerprint_id=None
    ):
        # Safety conversion in case numpy arrays are passed directly
        if face_embedding is not None and hasattr(face_embedding, "tolist"):
            face_embedding = face_embedding.tolist()

        if palm_embedding is not None and hasattr(palm_embedding, "tolist"):
            palm_embedding = palm_embedding.tolist()

        if iris_embedding is not None and hasattr(iris_embedding, "tolist"):
            iris_embedding = iris_embedding.tolist()
        """Add a new student"""
        query = f"""
            INSERT INTO {TABLE_STUDENTS}
            (student_id, name, roll_no, department, year, email, phone, photo_path,
            face_embedding, palm_embedding, iris_embedding, fingerprint_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        return self.execute_update(
            query,
            (
                student_id,
                name,
                roll_no,
                department,
                year,
                email,
                phone,
                photo_path,
                json.dumps(face_embedding) if face_embedding is not None else None,
                json.dumps(palm_embedding) if palm_embedding is not None else None,
                json.dumps(iris_embedding) if iris_embedding is not None else None,
                fingerprint_id
            )
        )
    def is_roll_no_taken(self, roll_no, exclude_id=None):
        """Return True if another student already uses this roll number."""
        roll_no = (roll_no or "").strip()
        if not roll_no:
            return False

        if exclude_id is None:
            query = f"SELECT id FROM {TABLE_STUDENTS} WHERE roll_no = %s LIMIT 1"
            result = self.execute_query(query, (roll_no,))
        else:
            query = f"SELECT id FROM {TABLE_STUDENTS} WHERE roll_no = %s AND id <> %s LIMIT 1"
            result = self.execute_query(query, (roll_no, exclude_id))

        return bool(result)


    def is_fingerprint_id_taken(self, fingerprint_id, exclude_student_id=None):
        """Return True if another user or student already uses this fingerprint ID."""
        if fingerprint_id is None:
            return False

        user_query = f"SELECT id FROM {TABLE_USERS} WHERE fingerprint_id = %s LIMIT 1"
        if self.execute_query(user_query, (fingerprint_id,)):
            return True

        if exclude_student_id is None:
            student_query = f"SELECT id FROM {TABLE_STUDENTS} WHERE fingerprint_id = %s LIMIT 1"
            result = self.execute_query(student_query, (fingerprint_id,))
        else:
            student_query = f"""
                SELECT id FROM {TABLE_STUDENTS}
                WHERE fingerprint_id = %s AND id <> %s
                LIMIT 1
            """
            result = self.execute_query(student_query, (fingerprint_id, exclude_student_id))

        return bool(result)

    def update_student(self, id, name, roll_no, department, year, email, phone):
        """Update student information after checking duplicate roll number."""
        if self.is_roll_no_taken(roll_no, exclude_id=id):
            return False

        query = f"""
            UPDATE {TABLE_STUDENTS}
            SET name = %s, roll_no = %s, department = %s, year = %s, email = %s, phone = %s
            WHERE id = %s
        """
        return self.execute_update(
            query,
            (
                name.strip(),
                roll_no.strip(),
                department.strip(),
                year.strip(),
                email.strip() if email else None,
                phone.strip() if phone else None,
                id
            )
        )

    def get_student_by_db_id(self, id):
        """Get a student by internal database id."""
        query = f"SELECT * FROM {TABLE_STUDENTS} WHERE id = %s LIMIT 1"
        result = self.execute_query(query, (id,))
        return result[0] if result else None

    def delete_student(self, id):
        """Delete a student and its related biometric/attendance records safely."""
        student_query = f"SELECT student_id FROM {TABLE_STUDENTS} WHERE id = %s"
        student = self.execute_query(student_query, (id,))
        if not student:
            return False

        public_student_id = student[0]["student_id"]

        try:
            cursor = self.connection.cursor()

            cursor.execute(
                f"DELETE FROM {TABLE_FACE_EMBEDDINGS} WHERE student_id = %s",
                (public_student_id,)
            )

            cursor.execute(
                f"DELETE FROM {TABLE_ATTENDANCE} WHERE student_id = %s",
                (public_student_id,)
            )

            cursor.execute(
                f"DELETE FROM {TABLE_STUDENTS} WHERE id = %s",
                (id,)
            )

            self.connection.commit()
            cursor.close()
            return True

        except Error as e:
            print(f"Delete student error: {e}")
            return False

    def get_all_students(self):
        """Get all students"""
        query = f"SELECT * FROM {TABLE_STUDENTS} ORDER BY name"
        return self.execute_query(query)

    def search_students(self, search_term):
        """Search students by name, roll number, student ID, department, year, email, or phone."""
        term = f"%{(search_term or '').strip()}%"

        query = f"""
            SELECT * FROM {TABLE_STUDENTS}
            WHERE name LIKE %s
            OR roll_no LIKE %s
            OR student_id LIKE %s
            OR department LIKE %s
            OR year LIKE %s
            OR email LIKE %s
            OR phone LIKE %s
            ORDER BY name
        """

        return self.execute_query(query, (term, term, term, term, term, term, term))

    def get_student_by_id(self, student_id):
        """Get student by student_id"""
        query = f"SELECT * FROM {TABLE_STUDENTS} WHERE student_id = %s"
        result = self.execute_query(query, (student_id,))
        return result[0] if result else None

    # ========== Multiple Face Embeddings ==========
    
    def add_multiple_face_embeddings(self, student_id, embeddings_list):
        """Add multiple face embeddings for a student."""
        for idx, emb in enumerate(embeddings_list):
            query = f"""
                INSERT INTO {TABLE_FACE_EMBEDDINGS} (student_id, embedding, sample_index)
                VALUES (%s, %s, %s)
            """
            self.execute_update(query, (student_id, json.dumps(emb), idx))

        return True

    def get_all_student_embeddings_advanced(self):
        """Get all student embeddings (multiple per student) for high accuracy"""
        students = self.get_all_students()
        result = {}
        
        for student in students:
            student_id = student['student_id']
            
            # Try to get multiple embeddings from new table
            query = f"""
                SELECT embedding FROM {TABLE_FACE_EMBEDDINGS}
                WHERE student_id = %s ORDER BY sample_index
            """
            embeddings_result = self.execute_query(query, (student_id,))
            
            embeddings_list = []
            if embeddings_result:
                for row in embeddings_result:
                    try:
                        embeddings_list.append(json.loads(row['embedding']))
                    except:
                        pass
            
            # If no embeddings in new table, use old one
            if not embeddings_list and student['face_embedding']:
                try:
                    embeddings_list.append(json.loads(student['face_embedding']))
                except:
                    pass
            
            if embeddings_list:
                result[student_id] = {
                    'name': student['name'],
                    'department': student['department'],
                    'roll_no': student['roll_no'],
                    'embeddings': embeddings_list
                }
        
        return result

    # ========== Attendance Management ==========
    
    def mark_attendance(
        self,
        student_id,
        name,
        department,
        date,
        time,
        status='Present',
        method='Face',
        admin_id=None,
        admin_name=None,
        attendance_image_path=None
    ):
        """Mark attendance for a student with method, admin, and attendance image."""
        check_query = f"SELECT * FROM {TABLE_ATTENDANCE} WHERE student_id = %s AND date = %s"
        existing = self.execute_query(check_query, (student_id, date))

        if existing:
            return False, "Attendance already marked today"

        query = f"""
            INSERT INTO {TABLE_ATTENDANCE}
            (student_id, name, department, date, time, status, method, admin_id, admin_name, attendance_image_path)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        success = self.execute_update(
            query,
            (student_id, name, department, date, time, status, method, admin_id, admin_name, attendance_image_path)
        )
        return success, "Attendance marked successfully" if success else "Failed to mark attendance"

    def get_attendance(self, date=None, department=None, name=None):
        """Get attendance records with student details for reports."""
        query = f"""
            SELECT
                a.id,
                a.student_id,
                COALESCE(s.name, a.name) AS name,
                COALESCE(s.roll_no, '') AS roll_no,
                COALESCE(s.department, a.department) AS department,
                COALESCE(s.year, '') AS year,
                s.photo_path AS student_photo_path,
                a.date,
                a.time,
                a.status,
                COALESCE(a.method, 'Face') AS method,
                a.admin_id,
                COALESCE(a.admin_name, 'N/A') AS admin_name,
                a.attendance_image_path,
                a.marked_at
            FROM {TABLE_ATTENDANCE} a
            LEFT JOIN {TABLE_STUDENTS} s ON a.student_id = s.student_id
            WHERE 1=1
        """
        params = []

        if date:
            query += " AND a.date = %s"
            params.append(date)
        if department:
            query += " AND COALESCE(s.department, a.department) LIKE %s"
            params.append(f'%{department}%')
        if name:
            query += " AND COALESCE(s.name, a.name) LIKE %s"
            params.append(f'%{name}%')

        query += " ORDER BY a.date DESC, a.time DESC"
        return self.execute_query(query, tuple(params))

    def get_attendance_range(self, start_date, end_date, department=None, student_id=None):
        """Get attendance records (with student details) between two dates inclusive.

        Used by the period-based Excel export (week / month / four-month).
        """
        query = f"""
            SELECT
                a.id,
                a.student_id,
                COALESCE(s.name, a.name) AS name,
                COALESCE(s.roll_no, '') AS roll_no,
                COALESCE(s.department, a.department) AS department,
                COALESCE(s.year, '') AS year,
                s.photo_path AS student_photo_path,
                a.date,
                a.time,
                a.status,
                COALESCE(a.method, 'Face') AS method,
                a.admin_id,
                COALESCE(a.admin_name, 'N/A') AS admin_name,
                a.attendance_image_path,
                a.marked_at
            FROM {TABLE_ATTENDANCE} a
            LEFT JOIN {TABLE_STUDENTS} s ON a.student_id = s.student_id
            WHERE a.date BETWEEN %s AND %s
        """
        params = [start_date, end_date]

        if department:
            query += " AND COALESCE(s.department, a.department) LIKE %s"
            params.append(f'%{department}%')
        if student_id:
            query += " AND a.student_id = %s"
            params.append(student_id)

        query += " ORDER BY a.date ASC, a.time ASC"
        return self.execute_query(query, tuple(params))

    def get_today_attendance(self):
        """Get today's attendance"""
        today = datetime.now().date()
        return self.get_attendance(date=today)

    def get_attendance_stats(self):
        """Get attendance statistics"""
        today = datetime.now().date()

        total_query = f"SELECT COUNT(*) as count FROM {TABLE_STUDENTS}"
        total = self.execute_query(total_query)
        total_students = total[0]['count'] if total else 0

        present_query = f"SELECT COUNT(*) as count FROM {TABLE_ATTENDANCE} WHERE date = %s"
        present = self.execute_query(present_query, (today,))
        present_today = present[0]['count'] if present else 0

        return {
            'total_students': total_students,
            'present_today': present_today,
            'absent_today': total_students - present_today
        }

    def get_attendance_trend(self, days=7):
        """Get attendance trend for last N days"""
        total_students = self.get_attendance_stats()['total_students']
        
        query = f"""
            SELECT DATE(date) as attendance_date, COUNT(DISTINCT student_id) as present_count
            FROM {TABLE_ATTENDANCE}
            WHERE date >= DATE_SUB(CURDATE(), INTERVAL {days} DAY)
            GROUP BY DATE(date)
            ORDER BY attendance_date ASC
        """
        result = self.execute_query(query)
        
        attendance_dict = {}
        if result:
            for row in result:
                attendance_dict[row['attendance_date']] = row['present_count']
        
        trend_data = []
        current_date = datetime.now().date() - timedelta(days=days-1)
        
        for i in range(days):
            date = current_date + timedelta(days=i)
            count = attendance_dict.get(date, 0)
            percentage = (count / total_students * 100) if total_students > 0 else 0
            
            trend_data.append({
                'date': date,
                'count': count,
                'percentage': round(percentage, 1)
            })
        
        return trend_data

    def delete_attendance(self, id):
        """Delete an attendance record"""
        query = f"DELETE FROM {TABLE_ATTENDANCE} WHERE id = %s"
        return self.execute_update(query, (id,))

    def clear_all_attendance(self):
        """Clear all attendance records"""
        query = f"TRUNCATE TABLE {TABLE_ATTENDANCE}"
        return self.execute_update(query)
    # curd admin
    
    def get_admin_users(self):
        """Get all admin and super admin users without exposing passwords."""
        query = f"""
            SELECT id, username, name, role, fingerprint_id, created_at
            FROM {TABLE_USERS}
            WHERE role IN ('super_admin', 'admin')
            ORDER BY
                CASE WHEN role = 'super_admin' THEN 0 ELSE 1 END,
                created_at ASC
        """
        return self.execute_query(query)

    def get_user_by_id(self, user_id):
        """Get a single user/admin by database id."""
        query = f"""
            SELECT id, username, name, role, fingerprint_id, created_at
            FROM {TABLE_USERS}
            WHERE id = %s
            LIMIT 1
        """
        result = self.execute_query(query, (user_id,))
        return result[0] if result else None

    def count_super_admins(self):
        """Return number of super admin accounts."""
        query = f"SELECT COUNT(*) AS count FROM {TABLE_USERS} WHERE role = 'super_admin'"
        result = self.execute_query(query)
        return result[0]['count'] if result else 0

    def can_delete_user(self, target_user_id, current_user_id):
        """
        Validate whether an admin account can be deleted.
        Protects against deleting yourself and deleting the last super admin.
        """
        target_user = self.get_user_by_id(target_user_id)

        if not target_user:
            return False, "Admin account not found"

        if int(target_user_id) == int(current_user_id):
            return False, "You cannot delete your own account"

        if target_user.get('role') == 'super_admin' and self.count_super_admins() <= 1:
            return False, "Cannot delete the last Super Admin account"

        return True, "OK"

    def delete_user_by_id(self, user_id, current_user_id=None):
        """Delete a user/admin safely by id."""
        if current_user_id is not None:
            allowed, message = self.can_delete_user(user_id, current_user_id)
            if not allowed:
                print(f"Delete admin blocked: {message}")
                return False

        query = f"DELETE FROM {TABLE_USERS} WHERE id = %s"
        return self.execute_update(query, (user_id,))
    def update_admin(self, user_id, name, username, role, password=None):
        """Update admin safely with optional password hashing."""

        if password:
            import hashlib
            password = hashlib.sha256(password.encode()).hexdigest()
            query = f"""
                UPDATE {TABLE_USERS}
                SET name = %s,
                    username = %s,
                    role = %s,
                    password = %s
                WHERE id = %s
            """
            return self.execute_update(query, (name, username, role, password, user_id))

        else:
            query = f"""
                UPDATE {TABLE_USERS}
                SET name = %s,
                    username = %s,
                    role = %s
                WHERE id = %s
            """
            return self.execute_update(query, (name, username, role, user_id))
    
    
    
    #cued admin end

    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print(" Database connection closed")


# Global database instance
db = Database()