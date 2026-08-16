import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from analyzer import AnalyzerApp
import tempfile

app = Flask(__name__, static_folder='static')
CORS(app)

print("Starting ATS Backend Service...")
analyzer = AnalyzerApp()

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.route('/api/analyze', methods=['POST'])
def analyze():
    if 'resume' not in request.files:
        return jsonify({"error": "Missing resume file."}), 400
        
    resume_file = request.files['resume']
    jd_file = request.files.get('jd_file')
    jd_text = request.form.get('jd', '')
    
    if resume_file.filename == '':
        return jsonify({"error": "No selected file for resume."}), 400
        
    if not jd_file and not jd_text.strip():
        return jsonify({"error": "Please provide a job description (upload file or paste text)."}), 400
        
    # Save resume to temp directory
    ext = os.path.splitext(resume_file.filename)[1]
    temp_dir = tempfile.gettempdir()
    temp_path = os.path.join(temp_dir, f"temp_resume{ext}")
    resume_file.save(temp_path)
        
    # Handle JD
    if jd_file and jd_file.filename != '':
        jd_ext = os.path.splitext(jd_file.filename)[1]
        jd_temp_path = os.path.join(temp_dir, f"temp_jd{jd_ext}")
        jd_file.save(jd_temp_path)
        
        from resume_parser import extract_text_from_pdf, extract_text_from_docx
        lower = jd_temp_path.lower()
        if lower.endswith(".pdf"):
            with open(jd_temp_path, "rb") as f:
                jd_desc = extract_text_from_pdf(f.read())
        elif lower.endswith(".docx"):
            with open(jd_path, "rb") as f:
                jd_desc = extract_text_from_docx(f.read())
        elif lower.endswith(".txt"):
            with open(jd_temp_path, "rb") as f:
                jd_desc = f.read().decode("utf-8", errors="ignore")
        else:
            jd_desc = jd_text
            
        if os.path.exists(jd_temp_path):
            os.remove(jd_temp_path)
    else:
        jd_desc = jd_text
    
    try:
        res, err = analyzer.analyze_resume(temp_path, jd_desc)
        if err:
            return jsonify({"error": err}), 400
        return jsonify(res)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
