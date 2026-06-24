import sqlite3
import os

DB_FILE = "department.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initializes the SQLite database and creates the tables if they don't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Students Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll_no TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        year TEXT NOT NULL,
        section TEXT NOT NULL
    );
    """)

    # 2. Attendance Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        session TEXT NOT NULL CHECK(session IN ('FN', 'AN')),
        status TEXT NOT NULL CHECK(status IN ('Present', 'Absent', 'OD')),
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
        UNIQUE(student_id, date, session)
    );
    """)

    # 3. Absent Details Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS absent_details (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        session TEXT NOT NULL CHECK(session IN ('FN', 'AN')),
        reason TEXT NOT NULL,
        leave_letter_path TEXT,
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
        UNIQUE(student_id, date, session)
    );
    """)

    # 4. OD Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS od (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        session TEXT NOT NULL CHECK(session IN ('FN', 'AN')),
        od_type TEXT NOT NULL CHECK(od_type IN ('Inside OD', 'Outside OD')),
        event_name TEXT NOT NULL,
        place TEXT NOT NULL,
        reason TEXT NOT NULL,
        od_letter_path TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
        UNIQUE(student_id, date, session)
    );
    """)

    # 5. Certificates Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS certificates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        event_name TEXT NOT NULL,
        event_category TEXT NOT NULL CHECK(event_category IN ('Sports', 'Symposium', 'Workshop', 'Hackathon', 'Cultural', 'Internship', 'Other')),
        participation_date TEXT NOT NULL,
        certificate_path TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
    );
    """)

    # Auto-seed the default dataset if the student directory is empty
    cursor.execute("SELECT COUNT(*) FROM students")
    count = cursor.fetchone()[0]
    if count == 0:
        default_students = [
            ("24BSD001", "Abinath P S"),
            ("24BSD002", "Abinesh M"),
            ("24BSD004", "Angelin Gifty I"),
            ("24BSD005", "Arthi M"),
            ("24BSD006", "Aswini S"),
            ("24BSD007", "Devipriya M"),
            ("24BSD008", "Dhanabal L"),
            ("24BSD009", "Dhanush S"),
            ("24BSD010", "Dhanya D"),
            ("24BSD011", "Dharani S"),
            ("24BSD013", "Dinesh Karthick S"),
            ("24BSD015", "Gokul K"),
            ("24BSD016", "Gowri Krishna N S"),
            ("24BSD017", "Hariharan S"),
            ("24BSD018", "Hasmitha M"),
            ("24BSD019", "Hemalatha U"),
            ("24BSD020", "Hemamalini R"),
            ("24BSD021", "Jayasurya R"),
            ("24BSD022", "Jeffrina V"),
            ("24BSD023", "Jinoj M"),
            ("24BSD024", "Kamalesh P"),
            ("24BSD027", "Kowsalya M"),
            ("24BSD028", "Lavanya Kumar S"),
            ("24BSD029", "Makizh N"),
            ("24BSD030", "Mirudhulasini R"),
            ("24BSD031", "Muruga Priya I"),
            ("24BSD032", "Niranjan A"),
            ("24BSD033", "Nishannth D"),
            ("24BSD034", "Partheeban N"),
            ("24BSD035", "Pavithra M"),
            ("24BSD036", "Praveen NH"),
            ("24BSD037", "Praveen Raja G"),
            ("24BSD038", "Priyanka S"),
            ("24BSD039", "Rithika R"),
            ("24BSD040", "Rohith P"),
            ("24BSD041", "Sachin S"),
            ("24BSD042", "Sathya V"),
            ("24BSD043", "Siva S"),
            ("24BSD044", "Sivashini R"),
            ("24BSD045", "Srivarthini V"),
            ("24BSD046", "Sukesh AR"),
            ("24BSD047", "Thenmozhi M"),
            ("24BSD048", "Vengateshwaran N")
        ]
        for roll, name in default_students:
            cursor.execute(
                "INSERT INTO students (roll_no, name, department, year, section) VALUES (?, ?, 'BSD', 'I Year', 'A')",
                (roll, name)
            )
            
    conn.commit()
    conn.close()

# --- STUDENT OPERATIONS ---

def add_student(roll_no, name, department, year, section):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO students (roll_no, name, department, year, section) VALUES (?, ?, ?, ?, ?)",
            (roll_no, name, department, year, section)
        )
        conn.commit()
        student_id = cursor.lastrowid
        return {"id": student_id, "roll_no": roll_no, "name": name, "department": department, "year": year, "section": section}
    except sqlite3.IntegrityError:
        raise ValueError(f"Student with Roll Number '{roll_no}' already exists.")
    finally:
        conn.close()

def get_students(search_query=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    if search_query:
        query = "%" + search_query + "%"
        cursor.execute(
            "SELECT * FROM students WHERE name LIKE ? OR roll_no LIKE ? OR department LIKE ? ORDER BY roll_no ASC",
            (query, query, query)
        )
    else:
        cursor.execute("SELECT * FROM students ORDER BY roll_no ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def delete_student(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()

def get_student_attendance_stats():
    """
    Returns cumulative attendance statistics for every student.
    Constants:
      TOTAL_WORKING_DAYS = 90
      MAX_LEAVE          = 22
      MIN_ATTENDANCE_PCT = 75.0
    OD days are treated as effective present (student was on approved duty).
    """
    TOTAL_WORKING_DAYS = 90
    MAX_LEAVE = 22

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, roll_no, name FROM students ORDER BY roll_no ASC")
    students = cursor.fetchall()

    stats = []
    for s in students:
        # Present count
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Present'",
            (s["id"],)
        )
        present = cursor.fetchone()[0]

        # OD count (counts as present for attendance purposes)
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'OD'",
            (s["id"],)
        )
        od = cursor.fetchone()[0]

        # Absent count
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Absent'",
            (s["id"],)
        )
        absent = cursor.fetchone()[0]

        present_days      = (present + od) / 2.0
        absent_days       = absent / 2.0
        # Percentage is calculated based on sessions: Total working sessions = 90 * 2 = 180
        TOTAL_SESSIONS = TOTAL_WORKING_DAYS * 2
        attendance_pct    = round(((TOTAL_SESSIONS - absent) / TOTAL_SESSIONS) * 100, 2)
        remaining_safe_leave = MAX_LEAVE - absent_days

        stats.append({
            "student_id":           s["id"],
            "roll_no":              s["roll_no"],
            "name":                 s["name"],
            "present_days":         present_days,
            "absent_days":          absent_days,
            "od_days":              od,
            "attendance_percentage":attendance_pct,
            "remaining_safe_leave": remaining_safe_leave,
            "total_working_days":   TOTAL_WORKING_DAYS,
            "max_leave":            MAX_LEAVE,
        })

    conn.close()
    return stats

# --- ATTENDANCE OPERATIONS ---

def get_attendance_by_date(date_str, session):
    """
    Returns attendance status for all students on a given date and session.
    Includes any details from absent_details or od tables if status is Absent or OD.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Query to fetch all students along with their attendance status and details for the specified date and session
    sql = """
    SELECT 
        s.id AS student_id,
        s.roll_no,
        s.name,
        s.department,
        s.year,
        s.section,
        a.status,
        ab.reason AS absent_reason,
        ab.leave_letter_path,
        o.od_type,
        o.event_name AS od_event_name,
        o.place AS od_place,
        o.reason AS od_reason,
        o.od_letter_path
    FROM students s
    LEFT JOIN attendance a ON s.id = a.student_id AND a.date = ? AND a.session = ?
    LEFT JOIN absent_details ab ON s.id = ab.student_id AND ab.date = ? AND ab.session = ?
    LEFT JOIN od o ON s.id = o.student_id AND o.date = ? AND o.session = ?
    ORDER BY s.roll_no ASC
    """
    cursor.execute(sql, (date_str, session, date_str, session, date_str, session))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def save_attendance(student_id, date_str, session, status, details=None):
    """
    Saves daily attendance for a student for a specific session (FN/AN).
    Cleans up unused status details from other tables (e.g. removes absent details if marking present).
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # 1. Update or Insert attendance table
        cursor.execute(
            """
            INSERT INTO attendance (student_id, date, session, status)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(student_id, date, session) DO UPDATE SET status = excluded.status
            """,
            (student_id, date_str, session, status)
        )
        
        # 2. Cleanup and write details depending on status
        if status == 'Present':
            # Remove any details from absent and od tables
            cursor.execute("DELETE FROM absent_details WHERE student_id = ? AND date = ? AND session = ?", (student_id, date_str, session))
            cursor.execute("DELETE FROM od WHERE student_id = ? AND date = ? AND session = ?", (student_id, date_str, session))
            
        elif status == 'Absent':
            cursor.execute("DELETE FROM od WHERE student_id = ? AND date = ? AND session = ?", (student_id, date_str, session))
            
            reason = details.get("reason", "") if details else ""
            leave_letter_path = details.get("leave_letter_path") if details else None
            
            cursor.execute(
                """
                INSERT INTO absent_details (student_id, date, session, reason, leave_letter_path)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(student_id, date, session) DO UPDATE SET 
                    reason = excluded.reason, 
                    leave_letter_path = COALESCE(excluded.leave_letter_path, absent_details.leave_letter_path)
                """,
                (student_id, date_str, session, reason, leave_letter_path)
            )
            
        elif status == 'OD':
            cursor.execute("DELETE FROM absent_details WHERE student_id = ? AND date = ? AND session = ?", (student_id, date_str, session))
            
            od_type = details.get("od_type", "Inside OD") if details else "Inside OD"
            event_name = details.get("event_name", "") if details else ""
            place = details.get("place", "") if details else ""
            reason = details.get("reason", "") if details else ""
            od_letter_path = details.get("od_letter_path") if details else ""
            
            cursor.execute(
                """
                INSERT INTO od (student_id, date, session, od_type, event_name, place, reason, od_letter_path)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id, date, session) DO UPDATE SET
                    od_type = excluded.od_type,
                    event_name = excluded.event_name,
                    place = excluded.place,
                    reason = excluded.reason,
                    od_letter_path = COALESCE(excluded.od_letter_path, od.od_letter_path)
                """,
                (student_id, date_str, session, od_type, event_name, place, reason, od_letter_path)
            )
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def delete_attendance_session(date_str, session):
    """
    Clears all attendance, absent, and OD records for a given date and session.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM attendance WHERE date = ? AND session = ?", (date_str, session))
    cursor.execute("DELETE FROM absent_details WHERE date = ? AND session = ?", (date_str, session))
    cursor.execute("DELETE FROM od WHERE date = ? AND session = ?", (date_str, session))
    conn.commit()
    conn.close()

# --- CERTIFICATE / ACTIVITY OPERATIONS ---

def add_certificate(student_id, event_name, event_category, participation_date, certificate_path):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO certificates (student_id, event_name, event_category, participation_date, certificate_path)
        VALUES (?, ?, ?, ?, ?)
        """,
        (student_id, event_name, event_category, participation_date, certificate_path)
    )
    conn.commit()
    cert_id = cursor.lastrowid
    conn.close()
    return cert_id

def get_certificates(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM certificates WHERE student_id = ? ORDER BY participation_date DESC", (student_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_certificate_by_id(cert_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM certificates WHERE id = ?", (cert_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def delete_certificate(cert_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM certificates WHERE id = ?", (cert_id,))
    conn.commit()
    conn.close()

# --- REPORT DATA RETRIEVAL ---

def get_weekly_report_data(start_date, end_date):
    """
    Gathers all data for a weekly report between start_date and end_date (inclusive).
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Absent Students list
    cursor.execute(
        """
        SELECT 
            s.roll_no,
            s.name,
            ab.date,
            ab.session,
            ab.reason
        FROM absent_details ab
        JOIN students s ON ab.student_id = s.id
        WHERE ab.date BETWEEN ? AND ?
        ORDER BY ab.date ASC, ab.session ASC, s.roll_no ASC
        """,
        (start_date, end_date)
    )
    absents = [dict(row) for row in cursor.fetchall()]
    
    # 2. OD Students list
    cursor.execute(
        """
        SELECT 
            s.roll_no,
            s.name,
            o.od_type,
            o.date,
            o.session,
            o.event_name,
            o.reason
        FROM od o
        JOIN students s ON o.student_id = s.id
        WHERE o.date BETWEEN ? AND ?
        ORDER BY o.date ASC, o.session ASC, s.roll_no ASC
        """,
        (start_date, end_date)
    )
    ods = [dict(row) for row in cursor.fetchall()]
    
    # 3. Class Summary
    # Total unique active students in system
    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]
    
    # Present, Absent, OD counts within the period
    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE status = 'Present' AND date BETWEEN ? AND ?",
        (start_date, end_date)
    )
    present_count = cursor.fetchone()[0] / 2.0
    
    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE status = 'Absent' AND date BETWEEN ? AND ?",
        (start_date, end_date)
    )
    absent_count = cursor.fetchone()[0] / 2.0
    
    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE status = 'OD' AND date BETWEEN ? AND ?",
        (start_date, end_date)
    )
    od_count = cursor.fetchone()[0] / 2.0
    
    class_summary = {
        "total_students": total_students,
        "present_count": present_count,
        "absent_count": absent_count,
        "od_count": od_count
    }
    
    # 4. Student Summary
    # For every student, calculate totals in the date range
    cursor.execute("SELECT id, roll_no, name FROM students ORDER BY roll_no ASC")
    students = cursor.fetchall()
    
    student_summaries = []
    for s in students:
        s_id = s["id"]
        
        # Present count for this student in range
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Present' AND date BETWEEN ? AND ?",
            (s_id, start_date, end_date)
        )
        p_days = cursor.fetchone()[0] / 2.0
        
        # Absent count for this student in range
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Absent' AND date BETWEEN ? AND ?",
            (s_id, start_date, end_date)
        )
        a_days = cursor.fetchone()[0] / 2.0
        
        # OD count for this student in range
        cursor.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'OD' AND date BETWEEN ? AND ?",
            (s_id, start_date, end_date)
        )
        o_days = cursor.fetchone()[0] / 2.0
        # Calculate overall percentage starting from 100% and deducting for absences
        cursor.execute("SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Absent'", (s_id,))
        total_absent = cursor.fetchone()[0] / 2.0
        
        TOTAL_WORKING_DAYS = 90
        TOTAL_SESSIONS = TOTAL_WORKING_DAYS * 2
        percentage = round(((TOTAL_SESSIONS - (total_absent * 2)) / TOTAL_SESSIONS) * 100, 2)

        student_summaries.append({
            "roll_no": s["roll_no"],
            "name": s["name"],
            "present_days": p_days,
            "absent_days": a_days,
            "od_days": o_days,
            "percentage": percentage
        })
        
    conn.close()
    
    return {
        "start_date": start_date,
        "end_date": end_date,
        "absent_students": absents,
        "od_students": ods,
        "class_summary": class_summary,
        "student_summary": student_summaries
    }

def get_student_history(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = """
    SELECT 
        a.date,
        a.session,
        a.status,
        ab.reason AS absent_reason,
        ab.leave_letter_path,
        o.od_type,
        o.event_name AS od_event_name,
        o.place AS od_place,
        o.reason AS od_reason,
        o.od_letter_path
    FROM attendance a
    LEFT JOIN absent_details ab ON a.student_id = ab.student_id AND a.date = ab.date AND a.session = ab.session
    LEFT JOIN od o ON a.student_id = o.student_id AND a.date = o.date AND a.session = o.session
    WHERE a.student_id = ?
    ORDER BY a.date DESC, a.session ASC
    """
    cursor.execute(sql, (student_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_individual_student_report_data(student_id):
    """
    Gathers all attendance data for a single student for their individual report.
    Returns student info, cumulative stats, absence log, and OD log.
    """
    TOTAL_WORKING_DAYS = 90
    MAX_LEAVE = 22

    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Student Info
    cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student_row = cursor.fetchone()
    if not student_row:
        conn.close()
        return None
    student = dict(student_row)

    # 2. Cumulative Stats
    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Present'",
        (student_id,)
    )
    present_sessions = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'OD'",
        (student_id,)
    )
    od_sessions = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND status = 'Absent'",
        (student_id,)
    )
    absent_sessions = cursor.fetchone()[0]

    TOTAL_SESSIONS = TOTAL_WORKING_DAYS * 2
    present_days = (present_sessions + od_sessions) / 2.0
    absent_days = absent_sessions / 2.0
    od_days = od_sessions / 2.0
    attendance_pct = round(((TOTAL_SESSIONS - absent_sessions) / TOTAL_SESSIONS) * 100, 2)
    remaining_safe_leave = MAX_LEAVE - absent_days

    stats = {
        "present_days": present_days,
        "absent_days": absent_days,
        "od_days": od_days,
        "attendance_percentage": attendance_pct,
        "remaining_safe_leave": remaining_safe_leave,
        "total_working_days": TOTAL_WORKING_DAYS,
        "max_leave": MAX_LEAVE,
    }

    # 3. Absence Log
    cursor.execute(
        """
        SELECT ab.date, ab.session, ab.reason, ab.leave_letter_path
        FROM absent_details ab
        WHERE ab.student_id = ?
        ORDER BY ab.date ASC, ab.session ASC
        """,
        (student_id,)
    )
    absence_log = [dict(row) for row in cursor.fetchall()]

    # 4. OD Log
    cursor.execute(
        """
        SELECT o.date, o.session, o.od_type, o.event_name, o.place, o.reason, o.od_letter_path
        FROM od o
        WHERE o.student_id = ?
        ORDER BY o.date ASC, o.session ASC
        """,
        (student_id,)
    )
    od_log = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return {
        "student": student,
        "stats": stats,
        "absence_log": absence_log,
        "od_log": od_log,
    }

