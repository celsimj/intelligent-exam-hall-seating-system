"""
Run this script once to generate sample_data/sample_input.xlsx
Usage: python generate_sample_data.py
"""
import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
import os

os.makedirs('sample_data', exist_ok=True)

wb = openpyxl.Workbook()
wb.remove(wb.active)

ACCENT = "6C63FF"
HEADER_FILL = PatternFill("solid", fgColor=ACCENT)
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
ALT_FILL    = PatternFill("solid", fgColor="F5F3FF")
CENTER      = Alignment(horizontal='center', vertical='center')

def style_sheet(ws, headers):
    ws.row_dimensions[1].height = 22
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
    ws.freeze_panes = ws['A2']

def add_rows(ws, rows, alt=True):
    for i, row in enumerate(rows, 2):
        fill = ALT_FILL if (i % 2 == 0 and alt) else PatternFill()
        for col, val in enumerate(row, 1):
            c = ws.cell(row=i, column=col, value=val)
            if alt: c.fill = fill
            c.alignment = CENTER

# ── 1. Departments ────────────────────────────────────────────────────────────
ws = wb.create_sheet("Departments")
style_sheet(ws, ["dept_name", "dept_code"])
add_rows(ws, [
    ("Computer Science & Engineering", "CSE"),
    ("Information Technology",         "IT"),
    ("Electronics & Communication",    "ECE"),
    ("Mechanical Engineering",         "MECH"),
    ("Civil Engineering",              "CIVIL"),
])
ws.column_dimensions['A'].width = 36
ws.column_dimensions['B'].width = 12

# ── 2. Halls ──────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Halls")
style_sheet(ws, ["hall_name", "rows", "cols", "capacity", "block"])
add_rows(ws, [
    ("Hall A", 6, 5, 30, "Block 1"),
    ("Hall B", 6, 5, 30, "Block 1"),
    ("Hall C", 5, 4, 20, "Block 2"),
    ("Hall D", 5, 4, 20, "Block 2"),
])
for col in ['A','B','C','D','E']:
    ws.column_dimensions[col].width = 16

# ── 3. Subjects ───────────────────────────────────────────────────────────────
ws = wb.create_sheet("Subjects")
style_sheet(ws, ["subject_code", "subject_name", "dept_code", "semester"])
add_rows(ws, [
    ("CS301", "Database Management Systems",         "CSE",   3),
    ("CS302", "Operating Systems",                   "CSE",   3),
    ("IT301", "Web Technologies",                    "IT",    3),
    ("IT302", "Software Engineering",                "IT",    3),
    ("EC301", "Digital Signal Processing",           "ECE",   3),
    ("EC302", "VLSI Design",                         "ECE",   3),
    ("ME301", "Theory of Machines",                  "MECH",  3),
    ("ME302", "Thermodynamics",                      "MECH",  3),
    ("CV301", "Structural Analysis",                 "CIVIL", 3),
])
ws.column_dimensions['A'].width = 14
ws.column_dimensions['B'].width = 34
ws.column_dimensions['C'].width = 12
ws.column_dimensions['D'].width = 12

# ── 4. Exams ──────────────────────────────────────────────────────────────────
ws = wb.create_sheet("Exams")
style_sheet(ws, ["exam_name", "date", "start_time", "end_time"])
add_rows(ws, [
    ("Third Semester Examination April 2024", "2024-04-10", "09:00", "12:00"),
    ("Internal Assessment Test 1",            "2024-03-01", "10:00", "11:00"),
])
for col in ['A','B','C','D']:
    ws.column_dimensions[col].width = 36 if col == 'A' else 16

# ── 5. Students (60 sample students across 4 depts) ───────────────────────────
ws = wb.create_sheet("Students")
style_sheet(ws, ["roll_number", "name", "dept_code", "year", "special_needs"])

depts = ["CSE", "IT", "ECE", "MECH", "CIVIL"]
names_pool = [
    "Arjun Kumar", "Priya Sharma", "Rahul Verma", "Ananya Patel",
    "Vikram Singh", "Deepa Nair",  "Karthik Raj", "Sneha Iyer",
    "Mohit Gupta",  "Lavanya Menon","Suresh Balan","Divya Krishnan",
    "Arun Pillai",  "Meena Reddy", "Ravi Shankar","Pooja Tiwari",
    "Sanjay Das",   "Lakshmi Rao", "Nikhil Joshi", "Shreya Nath",
    "Ajay Mehta",   "Tanya Bhatt", "Gopal Yadav", "Swathi Varma",
    "Harish Bose",  "Kritika Sen", "Sunil Sharma","Nidhi Kapoor",
    "Vivek Mishra", "Kavitha Pillai"
]

roll = 1
rows = []
for i, dept in enumerate(depts):
    count = [15, 12, 12, 10, 8][i]
    for j in range(count):
        name = names_pool[(roll - 1) % len(names_pool)]
        rn   = f"21{dept[:2]}{str(roll).zfill(3)}"
        special = "Needs front row seat" if j == 0 else ""
        rows.append((rn, name, dept, 3, special))
        roll += 1

add_rows(ws, rows)
ws.column_dimensions['A'].width = 16
ws.column_dimensions['B'].width = 24
ws.column_dimensions['C'].width = 12
ws.column_dimensions['D'].width = 8
ws.column_dimensions['E'].width = 26

wb.save("sample_data/sample_input.xlsx")
print("✅ Sample Excel created: sample_data/sample_input.xlsx")
print(f"   - {len(rows)} students across {len(depts)} departments")
print("   - 4 exam halls, 9 subjects, 2 exams")