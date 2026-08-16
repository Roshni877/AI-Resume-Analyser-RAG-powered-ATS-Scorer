import os
from resume_parser import extract_text_from_pdf, extract_text_from_docx, extract_contact_info, extract_skills
from vector_matcher import ResumeMatcher
from transformers import pipeline

class AnalyzerApp:
    def __init__(self):
        self.matcher = ResumeMatcher()
        print("Loading LLM Feedback Generator (FLAN-T5)...")
        self.generator = pipeline("text-generation", model="google/flan-t5-base")
        print("Generator loaded.")
        
    def parse_file(self, file_path):
        """Parse file based on extension."""
        if not file_path:
            return ""
        
        ext = os.path.splitext(file_path)[1].lower()
        try:
            if ext == '.pdf':
                return extract_text_from_pdf(file_path)
            elif ext in ['.doc', '.docx']:
                return extract_text_from_docx(file_path)
            else:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return f.read()
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return ""

    def analyze_resume(self, resume_path, job_description):
        """Analyze a single resume against a job description using chunking and FAISS."""
        from resume_parser import clean_text, chunk_text, split_jd_requirements
        
        if not resume_path or not job_description:
            return None, "Please provide both a resume and a job description."
            
        # Parse and clean resume text
        raw_resume = self.parse_file(resume_path)
        if not raw_resume:
            return None, "Could not extract text from the provided resume."
            
        resume_text = clean_text(raw_resume)
        jd_text = clean_text(job_description)
        
        # Extract features
        contact_info = extract_contact_info(resume_text)
        
        # Prepare chunks and JD lines
        resume_chunks = chunk_text(resume_text)
        jd_requirements = split_jd_requirements(jd_text)
        
        # Build FAISS index
        index, embeddings = self.matcher.build_faiss_index(resume_chunks)
        
        # Retrieve evidence and calculate scores
        retrieval_results = self.matcher.retrieve_for_requirements(index, resume_chunks, jd_requirements)
        sem_score = self.matcher.semantic_coverage_score(retrieval_results)
        kw_score = self.matcher.keyword_overlap_score(resume_text, jd_text)
        skill_score, matched_skills, missing_skills = self.matcher.skills_coverage(resume_text, jd_text)
        
        # Final ATS Score Calculation
        ats_score = round(0.5 * sem_score + 0.3 * kw_score + 0.2 * skill_score, 1)
        
        # Print ATS Breakdown to the console
        print("\n========= ATS SCORE BREAKDOWN =========")
        print(f"Semantic coverage      : {sem_score:5.1f} / 100  (weight 50%)")
        print(f"Keyword/TF-IDF overlap : {kw_score:5.1f} / 100  (weight 30%)")
        print(f"Skills-list coverage   : {skill_score:5.1f} / 100  (weight 20%)")
        print("---------------------------------------")
        print(f"FINAL ATS SCORE        : {ats_score} / 100")
        print("=======================================")
        print("\n[+] Matched skills :", matched_skills if matched_skills else "none detected")
        print("[-] Missing skills :", missing_skills if missing_skills else "none")
        print("\n")
        
        # LLM Feedback Generation
        WEAK_MATCH_THRESHOLD = 0.35
        def build_feedback_prompt(req, chunk):
            return (
                "You are an assistant helping a job applicant improve their resume. "
                "Given a job requirement and the most relevant snippet from the applicant's resume, "
                "write ONE short sentence of feedback: say whether the resume snippet addresses the requirement, "
                "and if partially, what's missing. Be concise and specific.\n\n"
                f"Job requirement: {req}\n"
                f"Resume snippet: {chunk}\n\n"
                "Feedback:"
            )

        feedback_report = []
        for r in retrieval_results[:8]:  # Capped at 8 for UI speed
            if not r["matches"] or r["best_score"] < WEAK_MATCH_THRESHOLD:
                feedback_report.append({
                    "requirement": r["requirement"],
                    "status": "GAP",
                    "feedback": "No strong matching evidence found in the resume for this requirement - consider adding a relevant bullet point."
                })
                continue
                
            prompt = build_feedback_prompt(r["requirement"], r["matches"][0]["chunk"])
            generated = self.generator(prompt, max_new_tokens=60, do_sample=False)[0]["generated_text"]
            status = "STRONG MATCH" if r["best_score"] > 0.55 else "PARTIAL MATCH"
            feedback_report.append({
                "requirement": r["requirement"],
                "status": status,
                "feedback": generated.strip()
            })
            
        def print_final_report():
            print("=" * 60)
            print(f"RESUME ATS ANALYSIS REPORT")
            print("=" * 60)
            print(f"\nFINAL ATS SCORE: {ats_score} / 100\n")
            print(f"  * Semantic coverage     : {sem_score:.1f}/100")
            print(f"  * Keyword overlap       : {kw_score:.1f}/100")
            print(f"  * Skills-list coverage  : {skill_score:.1f}/100")

            matched_str = ", ".join(matched_skills) if matched_skills else "none"
            missing_str = ", ".join(missing_skills) if missing_skills else "none"
            print(f"\n[+] Matched skills ({len(matched_skills)}): {matched_str}")
            print(f"[-] Missing skills ({len(missing_skills)}): {missing_str}")

            gaps = [f for f in feedback_report if f["status"] == "GAP"]
            partial = [f for f in feedback_report if f["status"] == "PARTIAL MATCH"]

            print(f"\n--- Requirements with NO strong evidence in resume ({len(gaps)}) ---")
            for g in gaps[:10]:
                print("  *", g["requirement"][:120])

            print(f"\n--- Requirements PARTIALLY covered ({len(partial)}) ---")
            for p in partial[:10]:
                print("  *", p["requirement"][:100])
                print("    ", p["feedback"])

            print("\n" + "=" * 60)
            
        print_final_report()
            
        # Recommendations
        recommendations = []
        if ats_score < 50:
            recommendations.append("The resume is a weak match. Consider tailoring the experience section to the job description.")
        elif ats_score < 75:
            recommendations.append("The resume is a moderate match. Ensure key achievements reflect the required skills.")
        else:
            recommendations.append("Strong match! Ensure the formatting is clean and easy to read.")
            
        if missing_skills:
            recommendations.append(f"Consider adding the following skills if applicable: {', '.join(missing_skills[:5])}")
            
        results = {
            "score": ats_score,
            "semantic_score": round(sem_score, 1),
            "tfidf_score": round(kw_score, 1),
            "skill_score": round(skill_score, 1),
            "contact": contact_info,
            "matched_skills": [s.title() for s in matched_skills],
            "missing_skills": [s.title() for s in missing_skills],
            "recommendations": recommendations,
            "retrieval_results": retrieval_results,
            "feedback_report": feedback_report
        }
        return results, None

    def rank_multiple_resumes(self, file_paths, job_description):
        """Rank multiple candidate resumes for a given job description."""
        if not file_paths or not job_description:
            return []
            
        results = []
        for path in file_paths:
            filename = os.path.basename(path)
            res, err = self.analyze_resume(path, job_description)
            if res:
                results.append({
                    "filename": filename,
                    "score": res["score"],
                    "matched_skills": len(res["matched_skills"]),
                    "missing_skills": len(res["missing_skills"])
                })
                
        # Sort descending by score
        results.sort(key=lambda x: x["score"], reverse=True)
        return results
