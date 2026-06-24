import os
import shutil
import uuid
from typing import List, Optional
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from contextlib import asynccontextmanager

import database as db
import report_generator as rg

# Setup directories and initialize database
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB
    db.init_db()
    # Create upload directories
    os.makedirs("uploads/leave_letters", exist_ok=True)
    os.makedirs("uploads/od_letters", exist_ok=True)
    os.makedirs("uploads/certificates", exist_ok=True)
    os.makedirs("static", exist_ok=True)
    os.makedirs("temp", exist_ok=True)
    yield
    # Clean up temp folder on shutdown
    if os.path.exists("temp"):
        shutil.rmtree("temp")

app = FastAPI(
    title="Department Attendance & Student Activity Management System",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Allowed file extensions
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

def validate_and_save_file(file: UploadFile, folder: str) -> str:
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400, 
            detail="Unsupported file type. Only PDF, JPG, and PNG are allowed."
        )
    
    unique_filename = f"{uuid.uuid4().hex}{ext}"
    relative_path = f"uploads/{folder}/{unique_filename}"
    full_path = os.path.join("uploads", folder, unique_filename)
    
    with open(full_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    return relative_path

def delete_file_safe(path: str):
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except Exception:
            pass

# --- API ENDPOINTS ---

# 1. Root redirect to SPA
@app.get("/")
def read_index():
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"message": "Department Attendance and Student Activity Management System Backend is running. Please add the index.html inside static folder."}

# 2. Student CRUD
class StudentCreate(BaseModel):
    roll_no: str
    name: str
    department: str
    year: str
    section: str

@app.get("/api/students")
def get_students(q: Optional[str] = Query(None, description="Search students by roll, name, etc.")):
    try:
        return db.get_students(q)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/students/stats")
def get_student_attendance_stats():
    """Returns cumulative attendance stats (present days, absent days, %, remaining safe leave) for all students."""
    try:
        return db.get_student_attendance_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/students")
def create_student(student: StudentCreate):
    try:
        roll = student.roll_no.strip()
        name = student.name.strip()
        dept = student.department.strip()
        year = student.year.strip()
        sec = student.section.strip()
        
        if not roll or not name or not dept or not year or not sec:
            raise HTTPException(status_code=400, detail="All fields are required and cannot be empty.")
            
        new_student = db.add_student(roll, name, dept, year, sec)
        return new_student
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/students/{student_id}")
def delete_student(student_id: int):
    try:
        # Before deleting, clean up files associated with this student
        # 1. Leave letters
        conn = db.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT leave_letter_path FROM absent_details WHERE student_id = ?", (student_id,))
        for row in cursor.fetchall():
            delete_file_safe(row["leave_letter_path"])
            
        # 2. OD letters
        cursor.execute("SELECT od_letter_path FROM od WHERE student_id = ?", (student_id,))
        for row in cursor.fetchall():
            delete_file_safe(row["od_letter_path"])
            
        # 3. Certificates
        cursor.execute("SELECT certificate_path FROM certificates WHERE student_id = ?", (student_id,))
        for row in cursor.fetchall():
            delete_file_safe(row["certificate_path"])
        conn.close()
        
        # Delete student (cascade triggers in SQLite deletes attendance, absent_details, od, certificates rows)
        db.delete_student(student_id)
        return {"message": "Student and all associated records and files deleted successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 3. Attendance Management
@app.get("/api/attendance")
def get_attendance(
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    session: str = Query(..., description="Session FN or AN")
):
    try:
        return db.get_attendance_by_date(date, session)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/attendance")
async def mark_attendance(
    student_id: int = Form(...),
    date: str = Form(...),
    session: str = Form(...),
    status: str = Form(...),
    reason: Optional[str] = Form(None),
    od_type: Optional[str] = Form(None),
    event_name: Optional[str] = Form(None),
    place: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None)
):
    try:
        if status not in {"Present", "Absent", "OD"}:
            raise HTTPException(status_code=400, detail="Invalid status value. Must be 'Present', 'Absent', or 'OD'.")
        
        # Check current data for file cleanup if updating
        conn = db.get_db_connection()
        cursor = conn.cursor()
        
        existing_leave_letter = None
        existing_od_letter = None
        
        cursor.execute("SELECT leave_letter_path FROM absent_details WHERE student_id = ? AND date = ? AND session = ?", (student_id, date, session))
        row_ab = cursor.fetchone()
        if row_ab:
            existing_leave_letter = row_ab["leave_letter_path"]
            
        cursor.execute("SELECT od_letter_path FROM od WHERE student_id = ? AND date = ? AND session = ?", (student_id, date, session))
        row_od = cursor.fetchone()
        if row_od:
            existing_od_letter = row_od["od_letter_path"]
            
        conn.close()
        
        details = {}
        
        if status == "Present":
            # If changing from absent or od, clean up existing files
            delete_file_safe(existing_leave_letter)
            delete_file_safe(existing_od_letter)
            
        elif status == "Absent":
            delete_file_safe(existing_od_letter) # Clean up OD if switching
            
            # No file upload required for Absent
            details = {
                "reason": (reason or "Not specified").strip(),
                "leave_letter_path": existing_leave_letter # keep old if exists, or None
            }
            
        elif status == "OD":
            delete_file_safe(existing_leave_letter) # Clean up Leave if switching
            
            saved_path = existing_od_letter
            if file:
                delete_file_safe(existing_od_letter)
                saved_path = validate_and_save_file(file, "od_letters")
            
            # For OD, a file is MANDATORY.
            if not saved_path:
                raise HTTPException(status_code=400, detail="OD Letter upload is mandatory for On-Duty status.")
                
            if not event_name or not event_name.strip():
                raise HTTPException(status_code=400, detail="Event name is required for On-Duty status.")
            if not place or not place.strip():
                raise HTTPException(status_code=400, detail="Place is required for On-Duty status.")
                
            details = {
                "od_type": od_type or "Inside OD",
                "event_name": event_name.strip(),
                "place": place.strip(),
                "reason": "", # Reason no longer asked
                "od_letter_path": saved_path
            }
            
        db.save_attendance(student_id, date, session, status, details)
        return {"message": "Attendance marked successfully."}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/attendance/batch-present")
def mark_batch_present(student_ids: List[int], date: str = Query(...), session: str = Query(...)):
    """Convenience endpoint to batch mark multiple students as Present on a date."""
    try:
        for s_id in student_ids:
            # Check and clean files
            conn = db.get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT leave_letter_path FROM absent_details WHERE student_id = ? AND date = ? AND session = ?", (s_id, date, session))
            row_ab = cursor.fetchone()
            if row_ab:
                delete_file_safe(row_ab["leave_letter_path"])
                
            cursor.execute("SELECT od_letter_path FROM od WHERE student_id = ? AND date = ? AND session = ?", (s_id, date, session))
            row_od = cursor.fetchone()
            if row_od:
                delete_file_safe(row_od["od_letter_path"])
            conn.close()
            
            db.save_attendance(s_id, date, session, "Present")
        return {"message": f"Successfully marked {len(student_ids)} students as Present."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/attendance/clear")
def clear_attendance_session(date: str = Query(...), session: str = Query(...)):
    """Clears all attendance data for a given date and session."""
    try:
        # Check files to delete first
        conn = db.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT leave_letter_path FROM absent_details WHERE date = ? AND session = ?", (date, session))
        for row in cursor.fetchall():
            delete_file_safe(row["leave_letter_path"])
            
        cursor.execute("SELECT od_letter_path FROM od WHERE date = ? AND session = ?", (date, session))
        for row in cursor.fetchall():
            delete_file_safe(row["od_letter_path"])
        conn.close()
        
        db.delete_attendance_session(date, session)
        return {"message": f"Attendance cleared for {date} ({session})."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/attendance/od-upload-document")
async def upload_od_document(
    student_id: int = Form(...),
    date: str = Form(...),
    session: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Uploads a supporting document for an existing OD entry.
    After successful upload, automatically converts the attendance status to Present
    while preserving the OD record (for historical tracking).
    The OD record document path is updated, and attendance status becomes Present.
    """
    try:
        conn = db.get_db_connection()
        cursor = conn.cursor()
        
        # 1. Verify the OD record exists
        cursor.execute(
            "SELECT * FROM od WHERE student_id = ? AND date = ? AND session = ?",
            (student_id, date, session)
        )
        od_row = cursor.fetchone()
        if not od_row:
            conn.close()
            raise HTTPException(status_code=404, detail="No OD record found for this student on this date/session.")
        
        # 2. Delete old OD letter if exists
        old_path = od_row["od_letter_path"]
        
        # 3. Save the new file
        saved_path = validate_and_save_file(file, "od_letters")
        delete_file_safe(old_path)
        
        # 4. Update the OD record with the new document path
        cursor.execute(
            "UPDATE od SET od_letter_path = ? WHERE student_id = ? AND date = ? AND session = ?",
            (saved_path, student_id, date, session)
        )
        
        # 5. Convert attendance status to Present (document is now uploaded)
        cursor.execute(
            "UPDATE attendance SET status = 'Present' WHERE student_id = ? AND date = ? AND session = ?",
            (student_id, date, session)
        )
        
        conn.commit()
        conn.close()
        
        return {"message": "OD document uploaded and attendance status converted to Present.", "od_letter_path": saved_path}
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 4. Certificates / Activities
@app.get("/api/students/{student_id}/certificates")
def get_certificates(student_id: int):
    try:
        return db.get_certificates(student_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/students/{student_id}/certificates")
async def add_certificate(
    student_id: int,
    event_name: str = Form(...),
    event_category: str = Form(...),
    participation_date: str = Form(...),
    file: UploadFile = File(...)
):
    try:
        if event_category not in {'Sports', 'Symposium', 'Workshop', 'Hackathon', 'Cultural', 'Internship', 'Other'}:
            raise HTTPException(status_code=400, detail="Invalid event category.")
            
        if not event_name or not event_name.strip():
            raise HTTPException(status_code=400, detail="Event name is required.")
        if not participation_date or not participation_date.strip():
            raise HTTPException(status_code=400, detail="Participation date is required.")
            
        saved_path = validate_and_save_file(file, "certificates")
        
        cert_id = db.add_certificate(
            student_id, 
            event_name.strip(), 
            event_category, 
            participation_date, 
            saved_path
        )
        return {"id": cert_id, "message": "Certificate uploaded successfully."}
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/certificates/{cert_id}")
def delete_certificate(cert_id: int):
    try:
        cert = db.get_certificate_by_id(cert_id)
        if not cert:
            raise HTTPException(status_code=440, detail="Certificate not found.")
            
        # Delete file from filesystem
        delete_file_safe(cert["certificate_path"])
        # Delete database entry
        db.delete_certificate(cert_id)
        return {"message": "Certificate deleted successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# 5. Reports
@app.get("/api/reports/weekly")
def get_weekly_report(
    start_date: str = Query(..., description="Start date YYYY-MM-DD"),
    end_date: str = Query(..., description="End date YYYY-MM-DD")
):
    try:
        return db.get_weekly_report_data(start_date, end_date)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reports/weekly/download")
def download_weekly_report(
    start_date: str = Query(..., description="Start date YYYY-MM-DD"),
    end_date: str = Query(..., description="End date YYYY-MM-DD"),
    format: str = Query("pdf", description="Format: pdf or xlsx")
):
    try:
        data = db.get_weekly_report_data(start_date, end_date)
        
        os.makedirs("temp", exist_ok=True)
        
        if format.lower() == "pdf":
            file_name = f"weekly_report_{start_date}_to_{end_date}_{uuid.uuid4().hex[:6]}.pdf"
            file_path = os.path.join("temp", file_name)
            rg.generate_pdf_report(data, file_path)
            
            return FileResponse(
                file_path, 
                media_type="application/pdf", 
                filename=f"weekly_report_{start_date}_to_{end_date}.pdf"
            )
            
        elif format.lower() == "xlsx":
            file_name = f"weekly_report_{start_date}_to_{end_date}_{uuid.uuid4().hex[:6]}.xlsx"
            file_path = os.path.join("temp", file_name)
            rg.generate_excel_report(data, file_path)
            
            return FileResponse(
                file_path, 
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
                filename=f"weekly_report_{start_date}_to_{end_date}.xlsx"
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid format. Supported formats are 'pdf' and 'xlsx'.")
            
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/students/{student_id}/history")
def get_student_history(student_id: int):
    try:
        return db.get_student_history(student_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reports/student/{student_id}")
def get_individual_student_report(student_id: int):
    """Returns JSON data for an individual student's attendance report."""
    try:
        data = db.get_individual_student_report_data(student_id)
        if not data:
            raise HTTPException(status_code=404, detail="Student not found.")
        return data
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reports/student/{student_id}/download")
def download_individual_student_report(student_id: int):
    """Generates and downloads a PDF report for a single student."""
    try:
        data = db.get_individual_student_report_data(student_id)
        if not data:
            raise HTTPException(status_code=404, detail="Student not found.")
        
        student = data["student"]
        os.makedirs("temp", exist_ok=True)
        safe_name = student["roll_no"].replace("/", "_")
        file_name = f"student_report_{safe_name}_{uuid.uuid4().hex[:6]}.pdf"
        file_path = os.path.join("temp", file_name)
        
        rg.generate_individual_pdf_report(data, file_path)
        
        return FileResponse(
            file_path,
            media_type="application/pdf",
            filename=f"student_report_{safe_name}.pdf"
        )
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Mount file uploads directory so they are readable directly by standard url request
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")
# Mount frontend static files directory
app.mount("/static", StaticFiles(directory="static"), name="static")
