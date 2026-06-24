import os
import shutil
import database as db
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas

def create_mock_pdf(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    c = canvas.Canvas(path)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, "MOCK ACADEMIC DOCUMENTATION")
    c.setLineWidth(1)
    c.line(50, 740, 550, 740)
    c.setFont("Helvetica", 10)
    c.drawString(50, 720, f"File Path: {path}")
    c.drawString(50, 700, "This is a system generated mock verification document for testing purposes.")
    c.drawString(50, 680, "Department of Computer Science and Engineering.")
    c.save()

def create_mock_png(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = Image.new('RGB', (400, 300), color = (99, 102, 241)) # Violet accent
    draw = ImageDraw.Draw(img)
    draw.rectangle([20, 20, 380, 280], outline=(255, 255, 255), width=2)
    draw.text((40, 50), "MOCK CERTIFICATE / PROOF", fill=(255, 255, 255))
    draw.text((40, 100), f"File: {os.path.basename(path)}", fill=(229, 231, 235))
    draw.text((40, 150), "Status: Verified System Mock", fill=(229, 231, 235))
    img.save(path)

def seed():
    print("Initializing Database...")
    db.init_db()
    
    # Check if we already have students. If so, clear tables to avoid duplicates.
    conn = db.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM students")
    count = cursor.fetchone()[0]
    if count > 0:
        print("Roster already populated. Clearing tables for fresh seeding...")
        cursor.execute("DELETE FROM students")
        conn.commit()
    conn.close()

    # Create directories
    os.makedirs("uploads/leave_letters", exist_ok=True)
    os.makedirs("uploads/od_letters", exist_ok=True)
    os.makedirs("uploads/certificates", exist_ok=True)

    print("Seeding Students...")
    # Add standard students
    students = [
        {"roll_no": "21CS001", "name": "Abinath P S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS002", "name": "Abinesh M", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS003", "name": "Angelin Gifty I", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS004", "name": "Arthi M", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS005", "name": "Aswini S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS006", "name": "Devipriya M", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS007", "name": "Dhanabal L", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS008", "name": "Dhanush S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS009", "name": "Dhanya D", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS010", "name": "Dharani S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS011", "name": "Dinesh Karthick S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS012", "name": "Gokul K", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS013", "name": "Gowri Krishna N S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS014", "name": "Hariharan S", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS015", "name": "Hasmitha M", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS016", "name": "Hemalatha U", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS017", "name": "Hemamalini R", "department": "CSE", "year": "III Year", "section": "A"},
        {"roll_no": "21CS018", "name": "Jayasurya R", "department": "CSE", "year": "III Year", "section": "A"}
    ]
    
    inserted_students = []
    for s in students:
        res = db.add_student(s["roll_no"], s["name"], s["department"], s["year"], s["section"])
        inserted_students.append(res)
        print(f"  Inserted: {res['name']} ({res['roll_no']})")

    # Dates
    today = "2026-06-22"
    yesterday = "2026-06-21"
    two_days_ago = "2026-06-20"
    three_days_ago = "2026-06-19"
    four_days_ago = "2026-06-18"

    print("Seeding Attendance Records...")
    # Today
    # 21CS001 (Aditi): Present
    db.save_attendance(inserted_students[0]["id"], today, "Present")
    # 21CS002 (Bilal): Present
    db.save_attendance(inserted_students[1]["id"], today, "Present")
    # 21CS003 (Chitra): Absent with PDF leave letter
    letter_path_1 = "uploads/leave_letters/chitra_leave_today.pdf"
    create_mock_pdf(letter_path_1)
    db.save_attendance(inserted_students[2]["id"], today, "Absent", {
        "reason": "Severe fever, doctor advised rest.",
        "leave_letter_path": letter_path_1
    })
    # 21CS004 (Deepak): OD with PNG letter
    od_path_1 = "uploads/od_letters/deepak_od_today.png"
    create_mock_png(od_path_1)
    db.save_attendance(inserted_students[3]["id"], today, "OD", {
        "od_type": "Inside OD",
        "event_name": "Smart India Hackathon Internal Hack",
        "place": "Central Computing Lab 3",
        "reason": "Coding round for smart city development",
        "od_letter_path": od_path_1
    })
    # 21CS005 (Elena): Present
    db.save_attendance(inserted_students[4]["id"], today, "Present")
    # 21CS006 (Faisal): Present
    db.save_attendance(inserted_students[5]["id"], today, "Present")

    # Yesterday (Sunday - but let's record it as standard working class day for dummy test)
    # Bilal: Absent with no letter
    db.save_attendance(inserted_students[0]["id"], yesterday, "Present")
    db.save_attendance(inserted_students[1]["id"], yesterday, "Absent", {"reason": "Out of town for family event", "leave_letter_path": None})
    db.save_attendance(inserted_students[2]["id"], yesterday, "Present")
    db.save_attendance(inserted_students[3]["id"], yesterday, "Present")
    db.save_attendance(inserted_students[4]["id"], yesterday, "Present")
    db.save_attendance(inserted_students[5]["id"], yesterday, "Present")

    # Two days ago
    # Deepak: OD Outside with PDF letter
    od_path_2 = "uploads/od_letters/deepak_od_2days.pdf"
    create_mock_pdf(od_path_2)
    db.save_attendance(inserted_students[0]["id"], two_days_ago, "Present")
    db.save_attendance(inserted_students[1]["id"], two_days_ago, "Present")
    db.save_attendance(inserted_students[2]["id"], two_days_ago, "Present")
    db.save_attendance(inserted_students[3]["id"], two_days_ago, "OD", {
        "od_type": "Outside OD",
        "event_name": "National Web Coding Challenge",
        "place": "IIT Madras campus",
        "reason": "Representing the college department team",
        "od_letter_path": od_path_2
    })
    db.save_attendance(inserted_students[4]["id"], two_days_ago, "Present")
    db.save_attendance(inserted_students[5]["id"], two_days_ago, "Present")

    # Three days ago (everyone present)
    for s in inserted_students:
        db.save_attendance(s["id"], three_days_ago, "Present")

    # Four days ago (everyone present)
    for s in inserted_students:
        db.save_attendance(s["id"], four_days_ago, "Present")

    print("Seeding Certificates...")
    # Student 0 (Aditi) Certificates
    c_path_1 = "uploads/certificates/aditi_symposium.png"
    create_mock_png(c_path_1)
    db.add_certificate(
        inserted_students[0]["id"], 
        "National level coding symposium paper presentation", 
        "Symposium", 
        "2026-06-10", 
        c_path_1
    )
    
    c_path_2 = "uploads/certificates/aditi_sports.png"
    create_mock_png(c_path_2)
    db.add_certificate(
        inserted_students[0]["id"], 
        "Annual College Badminton Doubles - Runner Up", 
        "Sports", 
        "2026-05-15", 
        c_path_2
    )

    # Student 1 (Bilal) Certificates
    c_path_3 = "uploads/certificates/bilal_workshop.pdf"
    create_mock_pdf(c_path_3)
    db.add_certificate(
        inserted_students[1]["id"], 
        "Advanced Artificial Intelligence & Deep Learning Workshop", 
        "Workshop", 
        "2026-06-02", 
        c_path_3
    )

    # Student 3 (Deepak) Certificates
    c_path_4 = "uploads/certificates/deepak_hackathon.png"
    create_mock_png(c_path_4)
    db.add_certificate(
        inserted_students[3]["id"], 
        "Fintech Hackathon 2026 - Third Prize Winners", 
        "Hackathon", 
        "2026-05-25", 
        c_path_4
    )

    print("\nDatabase successfully seeded with mock data for verification!")
    print("Files created in 'uploads/' directory.")

if __name__ == "__main__":
    seed()
