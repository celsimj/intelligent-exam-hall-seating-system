from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import os
import io

from modules.excel_parser import parse_excel
from modules.db_manager import DatabaseManager
from modules.ai_allocator import AIAllocator
from modules.report_generator import generate_excel_report
from modules.chatbot import SeatingChatbot

app = Flask(__name__)
CORS(app)

app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['EXPORT_FOLDER'] = 'exports'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max

db = DatabaseManager()
ai_allocator = AIAllocator()
chatbot = SeatingChatbot()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')


@app.route('/api/upload', methods=['POST'])
def upload_excel():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']

    if not file.filename:
        return jsonify({'error': 'No file selected'}), 400

    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({'error': 'Only Excel files are accepted'}), 400

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(path)

    try:
        parsed = parse_excel(path)
        summary = db.ingest_parsed_data(parsed)
        return jsonify({'success': True, 'summary': summary})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/allocate', methods=['POST'])
def allocate():
    data = request.json or {}
    exam_id = data.get('exam_id')
    constraints = data.get('constraints', {})

    if not exam_id:
        return jsonify({'error': 'exam_id is required'}), 400

    try:
        students = db.get_students_for_exam(exam_id)
        halls = db.get_available_halls()
        subjects = db.get_subjects_for_exam(exam_id)

        if not students:
            return jsonify({'error': 'No students found'}), 400

        if not halls:
            return jsonify({'error': 'No halls found'}), 400

        if not subjects:
            return jsonify({'error': 'No subjects found'}), 400

        allocation = ai_allocator.allocate(
            students=students,
            halls=halls,
            subjects=subjects,
            constraints=constraints
        )

        db.save_allocation(allocation, exam_id)
        stats = db.get_allocation_stats(exam_id)

        return jsonify({
            'success': True,
            'allocation': allocation,
            'stats': stats
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/allocation/<int:exam_id>', methods=['GET'])
def get_allocation(exam_id):
    try:
        data = db.get_full_allocation(exam_id)
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/export/pdf/<int:exam_id>', methods=['GET'])
def export_pdf(exam_id):
    try:
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet

        data = db.get_full_allocation(exam_id)

        if not data or not data.get('halls'):
            return jsonify({'error': 'No allocation data found for this exam'}), 404

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph(f"Exam Seating Plan: {data.get('exam_name', 'Exam')}", styles["Title"]))
        elements.append(Spacer(1, 12))
        elements.append(Paragraph(f"Exam Date: {data.get('exam_date', 'N/A')}", styles["Normal"]))
        elements.append(Paragraph(f"Total Students: {data.get('total_students', 0)}", styles["Normal"]))
        elements.append(Spacer(1, 16))

        for hall in data.get("halls", []):
            elements.append(Paragraph(f"Hall: {hall.get('hall_name', '')}", styles["Heading2"]))
            elements.append(Paragraph(f"Block: {hall.get('block', '')}", styles["Normal"]))
            elements.append(Spacer(1, 8))

            for seat in hall.get("seats", []):
                line = (
                    f"{seat.get('label', '')} - "
                    f"{seat.get('roll', '')} - "
                    f"{seat.get('name', '')} - "
                    f"{seat.get('subject', '')}"
                )
                elements.append(Paragraph(line, styles["Normal"]))

            elements.append(Spacer(1, 16))

        doc.build(elements)
        buffer.seek(0)

        return send_file(
            buffer,
            as_attachment=True,
            download_name=f"seating_plan_{exam_id}.pdf",
            mimetype="application/pdf"
        )

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/export/excel/<int:exam_id>', methods=['GET'])
def export_excel(exam_id):
    try:
        allocation = db.get_full_allocation(exam_id)
        path = generate_excel_report(allocation, exam_id)

        return send_file(
            path,
            as_attachment=True,
            download_name=f'seating_plan_{exam_id}.xlsx'
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        return jsonify(db.get_dashboard_stats())
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/exams', methods=['GET'])
def get_exams():
    try:
        return jsonify(db.get_all_exams())
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat():
    data = request.json or {}
    question = data.get('question', '')
    exam_id = data.get('exam_id')

    try:
        context = db.get_allocation_context(exam_id) if exam_id else {}
        answer = chatbot.ask(question, context)
        return jsonify({'answer': answer})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/halls', methods=['GET'])
def get_halls():
    try:
        return jsonify(db.get_available_halls())
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/students', methods=['GET'])
def get_students():
    try:
        return jsonify(db.get_all_students())
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    os.makedirs('uploads', exist_ok=True)
    os.makedirs('exports', exist_ok=True)
    db.init_database()
    app.run(debug=True, host='0.0.0.0', port=5000)