import gradio as gr
from analyzer import AnalyzerApp
import pandas as pd

def format_skills_html(skills, is_missing=False):
    color = "#ff4d4f" if is_missing else "#52c41a"
    html = "<div style='display: flex; flex-wrap: wrap; gap: 8px;'>"
    for skill in skills:
        html += f"<span style='background-color: {color}22; color: {color}; border: 1px solid {color}; border-radius: 16px; padding: 4px 12px; font-size: 0.9em; font-weight: 500;'>{skill}</span>"
    html += "</div>"
    if not skills:
        html += "<span style='color: #888;'>None identified</span>"
    return html

def analyze_single(resume_file, jd_file, jd_text):
    if not resume_file or (not jd_file and not jd_text.strip()):
        return "Please upload a resume and provide a job description (file or text).", "", "", "", "", "", "", pd.DataFrame()
        
    app = AnalyzerApp()
    
    # Parse JD File if provided
    if jd_file:
        jd_path = getattr(jd_file, "name", str(jd_file)) if hasattr(jd_file, "name") else str(jd_file)
        from resume_parser import extract_text_from_pdf, extract_text_from_docx
        lower = jd_path.lower()
        if lower.endswith(".pdf"):
            with open(jd_path, "rb") as f:
                jd_desc = extract_text_from_pdf(f.read())
        elif lower.endswith(".docx"):
            with open(jd_path, "rb") as f:
                jd_desc = extract_text_from_docx(f.read())
        elif lower.endswith(".txt"):
            with open(jd_path, "rb") as f:
                jd_desc = f.read().decode("utf-8", errors="ignore")
        else:
            return "Unsupported JD file type.", "", "", "", "", "", "", pd.DataFrame()
    else:
        jd_desc = jd_text

    # Gradio sometimes passes a string path, sometimes a file object. Safely extract path.
    resume_path = getattr(resume_file, "name", str(resume_file)) if hasattr(resume_file, "name") else str(resume_file)
    
    res, err = app.analyze_resume(resume_path, jd_desc)
    
    if err:
        return err, "", "", "", "", "", "", pd.DataFrame()
        
    score_html = f"""
    <div style='text-align: center; padding: 20px; background: rgba(15, 23, 42, 0.6); border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; margin-bottom: 20px;'>
        <h2 style='margin: 0; color: #94a3b8; font-size: 1.2em; text-transform: uppercase; letter-spacing: 2px;'>FINAL ATS SCORE</h2>
        <h1 style='margin: 10px 0; font-size: 3.5em; color: {'#34d399' if res['score'] >= 70 else '#fbbf24' if res['score'] >= 40 else '#f87171'};'>{res['score']}%</h1>
        <p style='margin: 0; color: #cbd5e1;'>Semantic: {res['semantic_score']}% (50%) | Keyword: {res['tfidf_score']}% (30%) | Skills: {res['skill_score']}% (20%)</p>
    </div>
    """
    
    contact_str = f"**Emails:** {', '.join(res['contact']['emails']) if res['contact']['emails'] else 'None found'}\n**Phones:** {', '.join(res['contact']['phones']) if res['contact']['phones'] else 'None found'}"
    
    matched_html = format_skills_html(res['matched_skills'], is_missing=False)
    missing_html = format_skills_html(res['missing_skills'], is_missing=True)
    
    recs_str = "\n".join([f"- {r}" for r in res['recommendations']])
    
    evidence_data = []
    gaps_md = ""
    partial_md = ""
    
    if 'feedback_report' in res:
        gaps = [f for f in res['feedback_report'] if f["status"] == "GAP"]
        partial = [f for f in res['feedback_report'] if f["status"] == "PARTIAL MATCH"]
        
        if gaps:
            gaps_md += f"**Missing Requirements ({len(gaps)}):**\n"
            for g in gaps:
                gaps_md += f"- ❌ {g['requirement']}\n"
        else:
            gaps_md = "No major gaps found!"
            
        if partial:
            partial_md += f"**Partially Covered ({len(partial)}):**\n"
            for p in partial:
                partial_md += f"- ⚠️ **{p['requirement']}**\n  *Feedback:* {p['feedback']}\n"
        else:
            partial_md = "No partial matches found!"
            
        for f in res['feedback_report']:
            evidence_data.append([f['requirement'], f['status'], f['feedback']])
        evidence_df = pd.DataFrame(evidence_data, columns=["JD Requirement", "Status", "AI Feedback"])
    else:
        for r in res['retrieval_results']:
            evidence_data.append([r['requirement'], r['best_score'], r['matches'][0]['chunk'] if r['matches'] else "None"])
        evidence_df = pd.DataFrame(evidence_data, columns=["JD Requirement", "Match Score", "Top Resume Evidence"])
    
    return score_html, contact_str, matched_html, missing_html, gaps_md, partial_md, recs_str, evidence_df

def batch_rank(resume_files, job_desc):
    if not resume_files or not job_desc:
        return pd.DataFrame()
        
    app = AnalyzerApp()
    paths = [f.name for f in resume_files]
    results = app.rank_multiple_resumes(paths, job_desc)
    
    df = pd.DataFrame(results)
    if not df.empty:
        df.columns = ['Filename', 'Match Score (%)', 'Matched Skills', 'Missing Skills']
    return df

def build_ui():
    custom_css = """
    .gradio-container { 
        font-family: 'Inter', sans-serif; 
        background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
        color: #f8fafc;
    }
    .skill-badge { 
        display: inline-block; padding: 4px 12px; margin: 4px; 
        border-radius: 16px; font-size: 0.9em; font-weight: 500; 
    }
    /* Glassmorphism for Blocks */
    .svelte-1ed2p3z { 
        background: rgba(30, 41, 59, 0.6) !important;
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5) !important;
        border-radius: 16px !important;
    }
    /* Force Dark Mode on Inputs & File Previews */
    textarea, .upload-container, .wrap, input {
        background-color: rgba(15, 23, 42, 0.8) !important;
        color: #f8fafc !important;
        border-color: rgba(255, 255, 255, 0.2) !important;
    }
    /* Specifically target the uploaded file row / white boxes */
    .file-preview, .file-preview *, table, tbody, tr, td, th {
        background-color: rgba(15, 23, 42, 0.9) !important;
        color: #f8fafc !important;
        border-color: rgba(255, 255, 255, 0.1) !important;
    }
    /* Ensure any light backgrounds from Gradio are stripped */
    .bg-white, .bg-gray-50, .dark\:bg-gray-800 {
        background-color: transparent !important;
    }
    
    .upload-area { border: 2px dashed #6366f1 !important; transition: all 0.3s; }
    .upload-area:hover { background: rgba(99, 102, 241, 0.1) !important; }
    #submit-btn {
        background: linear-gradient(to right, #6366f1, #ec4899) !important;
        border: none !important;
        font-weight: bold !important;
        letter-spacing: 1px;
        color: white !important;
        transition: transform 0.2s;
    }
    #submit-btn:hover { transform: translateY(-2px); box-shadow: 0 10px 20px rgba(99, 102, 241, 0.4); }
    """
    
    # Premium Dark Theme
    theme = gr.themes.Soft(
        primary_hue="indigo",
        secondary_hue="pink",
        neutral_hue="slate",
        font=[gr.themes.GoogleFont('Inter'), 'sans-serif'],
    ).set(
        body_text_color="*neutral_200",
        background_fill_primary="*neutral_900",
        background_fill_secondary="*neutral_800",
        border_color_primary="rgba(255,255,255,0.1)",
        block_background_fill="rgba(30,41,59,0.5)",
        block_border_width="1px",
    )
    
    with gr.Blocks(theme=theme, css=custom_css, title="AI Resume Analyser") as demo:
        gr.HTML("<h1 style='text-align: center;'>📄 AI Resume Analyser — RAG-powered ATS Scorer</h1>")
        gr.HTML("<p style='text-align: center; font-size: 1.1em; color: #666;'>Upload a resume and a job description to get an ATS match score plus grounded, requirement-by-requirement feedback.</p>")
        
        with gr.Tabs():
            with gr.TabItem("Single Resume Analysis"):
                with gr.Row():
                    with gr.Column(scale=1):
                        resume_input = gr.File(label="Upload Resume (PDF/DOCX)", file_types=[".pdf", ".docx", ".doc"])
                        jd_file = gr.File(label="Upload JD (Optional)", file_types=[".pdf", ".docx", ".doc", ".txt"], elem_classes=["upload-area"])
                        jd_input = gr.Textbox(label="...or paste Job Description text", lines=6, placeholder="Paste JD here...")
                        analyze_btn = gr.Button("✨ Analyze Match", variant="primary", elem_id="submit-btn")
                        
                    with gr.Column(scale=1):
                        score_output = gr.HTML(label="Match Score")
                        with gr.Accordion("Contact Information", open=False):
                            contact_output = gr.Markdown()
                        
                        gr.Markdown("### 🎯 Matched Skills")
                        matched_output = gr.HTML()
                        
                        gr.Markdown("### ⚠️ Missing Skills")
                        missing_output = gr.HTML()
                        
                        gr.Markdown("### 🚨 Requirement Gaps")
                        gaps_output = gr.Markdown()
                        
                        gr.Markdown("### 🚧 Partial Matches")
                        partial_output = gr.Markdown()
                        
                        gr.Markdown("### 💡 Recommendations")
                        recs_output = gr.Markdown()
                        
                with gr.Accordion("🔍 AI Feedback & FAISS Retrieval Evidence (Why you got this score)", open=False):
                    evidence_output = gr.Dataframe(label="Requirement Feedback", interactive=False, wrap=True)
                        
                analyze_btn.click(
                    analyze_single,
                    inputs=[resume_input, jd_file, jd_input],
                    outputs=[score_output, contact_output, matched_output, missing_output, gaps_output, partial_output, recs_output, evidence_output]
                )
                
            with gr.TabItem("Batch Resume Ranking"):
                with gr.Row():
                    with gr.Column(scale=1):
                        batch_jd = gr.Textbox(label="Job Description", lines=8, placeholder="Paste the job description here...")
                        batch_resumes = gr.File(label="Upload Resumes (PDF/DOCX)", file_types=[".pdf", ".docx", ".doc"], file_count="multiple")
                        rank_btn = gr.Button("Rank Candidates", variant="primary")
                        
                    with gr.Column(scale=2):
                        rank_output = gr.Dataframe(label="Candidate Rankings", interactive=False)
                        
                rank_btn.click(
                    batch_rank,
                    inputs=[batch_resumes, batch_jd],
                    outputs=[rank_output]
                )
                
    return demo

if __name__ == "__main__":
    demo = build_ui()
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)
