import pandas as pd
from datetime import datetime

def parse_excel(file_path: str) -> dict:
    """
    Reads an uploaded Excel file.
    Expected sheets: Students, Halls, Subjects, Exams, Departments (optional)
    Returns a unified dict ready for DB ingestion.
    """
    xl = pd.ExcelFile(file_path)
    sheet_names_lower = {s.lower(): s for s in xl.sheet_names}

    result = {
        'departments': [],
        'students':    [],
        'halls':       [],
        'subjects':    [],
        'exams':       []
    }

    # ── Departments ──────────────────────────────────────────────────────────
    if 'departments' in sheet_names_lower:
        df = xl.parse(sheet_names_lower['departments']).fillna('')
        df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
        for _, row in df.iterrows():
            result['departments'].append({
                'dept_name': str(row.get('dept_name', row.get('department_name', ''))),
                'dept_code': str(row.get('dept_code', row.get('code', '')))
            })

    # ── Students ──────────────────────────────────────────────────────────────
    if 'students' in sheet_names_lower:
        df = xl.parse(sheet_names_lower['students']).fillna('')
        df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
        for _, row in df.iterrows():
            result['students'].append({
                'roll':          str(row.get('roll_number', row.get('roll', ''))).strip(),
                'name':          str(row.get('name', row.get('student_name', ''))).strip(),
                'dept_code':     str(row.get('dept_code', row.get('department', ''))).strip(),
                'year':          int(row.get('year', 1)) if row.get('year', '') != '' else 1,
                'special_needs': str(row.get('special_needs', '')).strip() or None
            })

        # Auto-extract departments from students sheet if no dept sheet
        if not result['departments']:
            seen = {}
            for s in result['students']:
                code = s['dept_code']
                if code and code not in seen:
                    seen[code] = True
                    result['departments'].append({'dept_name': code, 'dept_code': code})

    # ── Halls ─────────────────────────────────────────────────────────────────
    if 'halls' in sheet_names_lower:
        df = xl.parse(sheet_names_lower['halls']).fillna('')
        df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
        for _, row in df.iterrows():
            rows = int(row.get('rows', 10))
            cols = int(row.get('cols', row.get('columns', 5)))
            result['halls'].append({
                'hall_name': str(row.get('hall_name', row.get('name', ''))).strip(),
                'capacity':  int(row.get('capacity', rows * cols)),
                'rows':      rows,
                'cols':      cols,
                'block':     str(row.get('block', 'Main')).strip()
            })

    # ── Subjects ──────────────────────────────────────────────────────────────
    if 'subjects' in sheet_names_lower:
        df = xl.parse(sheet_names_lower['subjects']).fillna('')
        df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
        for _, row in df.iterrows():
            result['subjects'].append({
                'code':     str(row.get('subject_code', row.get('code', ''))).strip(),
                'name':     str(row.get('subject_name', row.get('name', ''))).strip(),
                'semester': int(row.get('semester', 1)) if row.get('semester', '') != '' else 1,
                'dept_code': str(row.get('dept_code', '')).strip()
            })

    # ── Exams ─────────────────────────────────────────────────────────────────
    if 'exams' in sheet_names_lower:
        df = xl.parse(sheet_names_lower['exams']).fillna('')
        df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
        for _, row in df.iterrows():
            d = row.get('date', row.get('exam_date', ''))
            result['exams'].append({
                'name':  str(row.get('exam_name', row.get('name', 'Semester Exam'))).strip(),
                'date':  d if isinstance(d, datetime) else (str(d) if d else None),
                'start': str(row.get('start_time', row.get('start', '09:00'))),
                'end':   str(row.get('end_time',   row.get('end',   '12:00')))
            })

    # Fallback: create a default exam if sheet missing
    if not result['exams']:
        result['exams'].append({
            'name': 'Semester Examination',
            'date': str(datetime.today().date()),
            'start': '09:00', 'end': '12:00'
        })

    return result