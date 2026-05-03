import mysql.connector


class DatabaseManager:
    def __init__(self):
        self.config = {
            "host": "localhost",
            "user": "root",
            "password": "Root@123",   # change if your MySQL password is different
            "database": "exam_seating_db",
            "autocommit": False
        }

    def _connect(self):
        return mysql.connector.connect(**self.config)

    def init_database(self):
        cfg = dict(self.config)
        cfg.pop("database", None)

        conn = mysql.connector.connect(**cfg)
        cur = conn.cursor()
        cur.execute("CREATE DATABASE IF NOT EXISTS exam_seating_db")
        conn.commit()
        conn.close()

        conn = self._connect()
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS departments (
                dept_id INT AUTO_INCREMENT PRIMARY KEY,
                dept_name VARCHAR(100) NOT NULL,
                dept_code VARCHAR(20) NOT NULL UNIQUE
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id INT AUTO_INCREMENT PRIMARY KEY,
                roll_number VARCHAR(30) NOT NULL UNIQUE,
                name VARCHAR(100) NOT NULL,
                dept_id INT,
                year INT DEFAULT 1,
                special_needs VARCHAR(200) DEFAULT NULL,
                FOREIGN KEY (dept_id) REFERENCES departments(dept_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS exam_halls (
                hall_id INT AUTO_INCREMENT PRIMARY KEY,
                hall_name VARCHAR(100) NOT NULL UNIQUE,
                total_capacity INT NOT NULL,
                row_count INT NOT NULL,
                col_count INT NOT NULL,
                hall_block VARCHAR(50) DEFAULT 'Main',
                is_active BOOLEAN DEFAULT TRUE
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS subjects (
                subject_id INT AUTO_INCREMENT PRIMARY KEY,
                subject_code VARCHAR(20) NOT NULL UNIQUE,
                subject_name VARCHAR(150) NOT NULL,
                semester INT DEFAULT 1
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS exams (
                exam_id INT AUTO_INCREMENT PRIMARY KEY,
                exam_name VARCHAR(200) NOT NULL,
                exam_date DATE,
                start_time TIME,
                end_time TIME,
                status VARCHAR(20) DEFAULT 'pending'
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS seating_allocation (
                alloc_id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT NOT NULL,
                hall_id INT NOT NULL,
                subject_id INT NOT NULL,
                exam_id INT NOT NULL,
                seat_row INT NOT NULL,
                seat_col INT NOT NULL,
                seat_label VARCHAR(20),
                FOREIGN KEY (student_id) REFERENCES students(student_id),
                FOREIGN KEY (hall_id) REFERENCES exam_halls(hall_id),
                FOREIGN KEY (subject_id) REFERENCES subjects(subject_id),
                FOREIGN KEY (exam_id) REFERENCES exams(exam_id)
            )
        """)

        conn.commit()
        conn.close()
        print("[DB] Database initialised.")

    def ingest_parsed_data(self, parsed):
        conn = self._connect()
        cur = conn.cursor()

        try:
            cur.execute("DELETE FROM seating_allocation")
            cur.execute("DELETE FROM students")
            cur.execute("DELETE FROM exams")
            cur.execute("DELETE FROM subjects")
            cur.execute("DELETE FROM exam_halls")
            cur.execute("DELETE FROM departments")

            for dept in parsed.get("departments", []):
                cur.execute("""
                    INSERT INTO departments (dept_name, dept_code)
                    VALUES (%s, %s)
                """, (dept["dept_name"], dept["dept_code"]))

            for hall in parsed.get("halls", []):
                cur.execute("""
                    INSERT INTO exam_halls
                    (hall_name, total_capacity, row_count, col_count, hall_block)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    hall["hall_name"],
                    hall["capacity"],
                    hall["rows"],
                    hall["cols"],
                    hall.get("block", "Main")
                ))

            for subj in parsed.get("subjects", []):
                cur.execute("""
                    INSERT INTO subjects (subject_code, subject_name, semester)
                    VALUES (%s, %s, %s)
                """, (
                    subj["code"],
                    subj["name"],
                    subj.get("semester", 1)
                ))

            for exam in parsed.get("exams", []):
                cur.execute("""
                    INSERT INTO exams (exam_name, exam_date, start_time, end_time, status)
                    VALUES (%s, %s, %s, %s, 'pending')
                """, (
                    exam["name"],
                    exam.get("date"),
                    exam.get("start"),
                    exam.get("end")
                ))

            for student in parsed.get("students", []):
                cur.execute("""
                    SELECT dept_id FROM departments WHERE dept_code = %s
                """, (student.get("dept_code", ""),))
                row = cur.fetchone()
                dept_id = row[0] if row else None

                cur.execute("""
                    INSERT INTO students
                    (roll_number, name, dept_id, year, special_needs)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    student["roll"],
                    student["name"],
                    dept_id,
                    student.get("year", 1),
                    student.get("special_needs")
                ))

            conn.commit()

            return {
                "departments": len(parsed.get("departments", [])),
                "halls": len(parsed.get("halls", [])),
                "subjects": len(parsed.get("subjects", [])),
                "exams": len(parsed.get("exams", [])),
                "students": len(parsed.get("students", []))
            }

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            conn.close()

    def get_all_exams(self):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT exam_id, exam_name, exam_date, start_time, end_time, status
            FROM exams
            ORDER BY exam_id DESC
        """)

        data = cur.fetchall()
        conn.close()

        for row in data:
            row["exam_date"] = str(row["exam_date"]) if row["exam_date"] else None
            row["start_time"] = str(row["start_time"]) if row["start_time"] else None
            row["end_time"] = str(row["end_time"]) if row["end_time"] else None

        return data

    def get_students_for_exam(self, exam_id):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT
                s.student_id,
                s.roll_number,
                s.name,
                d.dept_code,
                s.year,
                s.special_needs
            FROM students s
            LEFT JOIN departments d ON s.dept_id = d.dept_id
            ORDER BY s.roll_number
        """)

        data = cur.fetchall()
        conn.close()
        return data

    def get_available_halls(self):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT
                hall_id,
                hall_name,
                total_capacity,
                row_count,
                col_count,
                hall_block,
                is_active
            FROM exam_halls
            WHERE is_active = TRUE
            ORDER BY hall_name
        """)

        raw_rows = cur.fetchall()
        conn.close()

        halls = []
        for row in raw_rows:
            halls.append({
                "hall_id": row["hall_id"],
                "hall_name": row["hall_name"],
                "total_capacity": row["total_capacity"],

                # Common keys
                "rows": row["row_count"],
                "cols": row["col_count"],
                "block": row["hall_block"],

                # Extra compatibility keys for ai_allocator.py
                "seat_rows": row["row_count"],
                "seat_cols": row["col_count"],
                "block_name": row["hall_block"],

                "is_active": row["is_active"]
            })

        return halls

    def get_subjects_for_exam(self, exam_id):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT * FROM subjects
            ORDER BY subject_code
        """)

        data = cur.fetchall()
        conn.close()
        return data

    def save_allocation(self, allocation, exam_id):
        conn = self._connect()
        cur = conn.cursor()

        try:
            cur.execute("DELETE FROM seating_allocation WHERE exam_id = %s", (exam_id,))

            for seat in allocation:
                row_value = seat.get("row", seat.get("seat_row"))
                col_value = seat.get("col", seat.get("seat_col"))
                label_value = seat.get("seat_label", "")

                cur.execute("""
                    INSERT INTO seating_allocation
                    (student_id, hall_id, subject_id, exam_id, seat_row, seat_col, seat_label)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (
                    seat["student_id"],
                    seat["hall_id"],
                    seat["subject_id"],
                    exam_id,
                    row_value,
                    col_value,
                    label_value
                ))

            cur.execute("""
                UPDATE exams
                SET status = 'allocated'
                WHERE exam_id = %s
            """, (exam_id,))

            conn.commit()

        except Exception as e:
            conn.rollback()
            raise e

        finally:
            conn.close()

    def get_full_allocation(self, exam_id):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT
                sa.alloc_id,
                sa.student_id,
                sa.hall_id,
                sa.subject_id,
                sa.exam_id,
                sa.seat_row,
                sa.seat_col,
                sa.seat_label,
                s.roll_number,
                s.name AS student_name,
                s.special_needs,
                d.dept_code,
                subj.subject_code,
                h.hall_name,
                h.row_count,
                h.col_count,
                h.hall_block,
                e.exam_name,
                e.exam_date
            FROM seating_allocation sa
            JOIN students s ON sa.student_id = s.student_id
            LEFT JOIN departments d ON s.dept_id = d.dept_id
            JOIN subjects subj ON sa.subject_id = subj.subject_id
            JOIN exam_halls h ON sa.hall_id = h.hall_id
            JOIN exams e ON sa.exam_id = e.exam_id
            WHERE sa.exam_id = %s
            ORDER BY h.hall_name, sa.seat_row, sa.seat_col
        """, (exam_id,))

        rows = cur.fetchall()
        conn.close()

        halls_map = {}
        for r in rows:
            hall_name = r["hall_name"]

            if hall_name not in halls_map:
                halls_map[hall_name] = {
                    "hall_name": hall_name,
                    "block": r["hall_block"],
                    "rows": r["row_count"],
                    "cols": r["col_count"],
                    "seats": []
                }

            halls_map[hall_name]["seats"].append({
                "row": r["seat_row"],
                "col": r["seat_col"],
                "label": r["seat_label"],
                "roll": r["roll_number"],
                "name": r["student_name"],
                "dept": r["dept_code"],
                "subject": r["subject_code"],
                "special_needs": r["special_needs"]
            })

        return {
            "exam_id": exam_id,
            "exam_name": rows[0]["exam_name"] if rows else "",
            "exam_date": str(rows[0]["exam_date"]) if rows else "",
            "halls": list(halls_map.values()),
            "total_students": len(rows)
        }

    def get_allocation_stats(self, exam_id):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT
                COUNT(*) AS total,
                COUNT(DISTINCT hall_id) AS halls_used,
                COUNT(DISTINCT subject_id) AS subjects
            FROM seating_allocation
            WHERE exam_id = %s
        """, (exam_id,))

        data = cur.fetchone()
        conn.close()
        return data or {"total": 0, "halls_used": 0, "subjects": 0}

    def get_dashboard_stats(self):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("SELECT COUNT(*) AS total FROM students")
        students = cur.fetchone()["total"]

        cur.execute("SELECT COUNT(*) AS total FROM exam_halls")
        halls = cur.fetchone()["total"]

        cur.execute("SELECT COUNT(*) AS total FROM exams")
        exams = cur.fetchone()["total"]

        cur.execute("SELECT COUNT(*) AS total FROM seating_allocation")
        allocations = cur.fetchone()["total"]

        cur.execute("SELECT COALESCE(SUM(total_capacity), 0) AS cap FROM exam_halls")
        total_capacity = cur.fetchone()["cap"]

        conn.close()

        return {
            "students": students,
            "halls": halls,
            "exams": exams,
            "allocations": allocations,
            "total_capacity": total_capacity
        }

    def get_all_students(self):
        conn = self._connect()
        cur = conn.cursor(dictionary=True)

        cur.execute("""
            SELECT
                s.student_id,
                s.roll_number,
                s.name,
                s.year,
                s.special_needs,
                d.dept_code,
                d.dept_name
            FROM students s
            LEFT JOIN departments d ON s.dept_id = d.dept_id
            ORDER BY s.roll_number
        """)

        data = cur.fetchall()
        conn.close()
        return data

    def get_allocation_context(self, exam_id):
        return self.get_allocation_stats(exam_id)