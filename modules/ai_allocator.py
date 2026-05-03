import google.generativeai as genai
import json
import os
from itertools import cycle

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", "YOUR_API_KEY"))


class AIAllocator:
    def __init__(self):
        self.model = genai.GenerativeModel("gemini-1.5-flash")

    def allocate(self, students, halls, subjects, constraints=None):
        constraints = constraints or {}
        subj_by_dept = {}

        for subj in subjects:
            subj_by_dept.setdefault(subj.get("dept_code", ""), []).append(subj)

        all_seats = []
        for hall in halls:
            for r in range(1, hall["seat_rows"] + 1):
                for c in range(1, hall["seat_cols"] + 1):
                    all_seats.append({
                        "hall_id": hall["hall_id"],
                        "hall_name": hall["hall_name"],
                        "row": r,
                        "col": c,
                        "seat_label": f"{chr(64 + r)}{c}"
                    })

        allocation = self._interleave_assign(students, all_seats, subjects, subj_by_dept)
        allocation = self._ai_refine(allocation, halls, constraints)
        return allocation

    def _interleave_assign(self, students, seats, subjects, subj_by_dept):
        from collections import deque

        dept_queues = {}
        for s in students:
            dept = s.get("dept_code", "GEN")
            dept_queues.setdefault(dept, deque()).append(s)

        dept_cycle = cycle(list(dept_queues.keys()))
        ordered = []
        remaining = len(students)
        visited = set()

        while remaining > 0:
            dept = next(dept_cycle)
            if dept in visited:
                break

            if dept_queues[dept]:
                ordered.append(dept_queues[dept].popleft())
                remaining -= 1
                visited.clear()
            else:
                visited.add(dept)

        special = [s for s in ordered if s.get("special_needs")]
        normal = [s for s in ordered if not s.get("special_needs")]
        ordered = special + normal

        allocation = []
        for idx, (student, seat) in enumerate(zip(ordered, seats)):
            dept = student.get("dept_code", "")
            dept_subjs = subj_by_dept.get(dept, subjects)
            subject = dept_subjs[idx % len(dept_subjs)] if dept_subjs else subjects[0]

            allocation.append({
                "student_id": student["student_id"],
                "roll": student["roll_number"],
                "name": student["name"],
                "dept_code": dept,
                "hall_id": seat["hall_id"],
                "hall_name": seat["hall_name"],
                "row": seat["row"],
                "col": seat["col"],
                "seat_label": seat["seat_label"],
                "subject_id": subject.get("subject_id", 1),
                "subject_code": subject.get("subject_code", "N/A")
            })

        return allocation

    def _ai_refine(self, allocation, halls, constraints):
        if not allocation:
            return allocation

        sample = allocation[:20]
        summary = [
            {
                "seat": a["seat_label"],
                "hall": a["hall_name"],
                "dept": a["dept_code"],
                "subject": a["subject_code"]
            }
            for a in sample
        ]

        prompt = f"""You are an exam seating validator.

Check this seating sample for:
1. Same-department students should not be adjacent
2. Special needs students should be in front rows
3. No same-subject students side-by-side

Allocation sample: {json.dumps(summary)}
Constraints: {json.dumps(constraints)}

Respond ONLY with JSON:
{{"violations":[],"suggested_swaps":[],"compliance_score":95,"summary":"Looks good"}}
"""

        try:
            response = self.model.generate_content(prompt)
            text = response.text.strip()

            if text.startswith("```"):
                parts = text.split("```")
                if len(parts) > 1:
                    text = parts[1]
                    if text.startswith("json"):
                        text = text[4:].strip()

            feedback = json.loads(text)

            for swap in feedback.get("suggested_swaps", []):
                s1 = swap.get("swap_seat1")
                s2 = swap.get("swap_seat2")

                i1 = next((i for i, a in enumerate(allocation) if a["seat_label"] == s1), None)
                i2 = next((i for i, a in enumerate(allocation) if a["seat_label"] == s2), None)

                if i1 is not None and i2 is not None:
                    for key in ["student_id", "roll", "name", "dept_code", "subject_id", "subject_code"]:
                        allocation[i1][key], allocation[i2][key] = allocation[i2][key], allocation[i1][key]

            allocation[0]["ai_feedback"] = {
                "score": feedback.get("compliance_score", 100),
                "summary": feedback.get("summary", "Complete")
            }

        except Exception as e:
            print(f"[AI Refine] {e}")

        return allocation