document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('analyze-form');
    const resumeInput = document.getElementById('resume-upload');
    const jdInput = document.getElementById('jd-upload');
    const fileNameSpan = document.getElementById('file-name');
    const jdFileNameSpan = document.getElementById('jd-file-name');
    const submitBtn = document.getElementById('submit-btn');
    const spinner = document.getElementById('spinner');
    const btnText = submitBtn.querySelector('span');

    const emptyState = document.getElementById('empty-state');
    const resultsContent = document.getElementById('results-content');
    const resultsPanel = document.getElementById('results-panel');

    // UI Elements
    const atsScore = document.getElementById('ats-score');
    const scoreBreakdown = document.getElementById('score-breakdown');
    const matchedSkills = document.getElementById('matched-skills');
    const missingSkills = document.getElementById('missing-skills');
    const gapsList = document.getElementById('gaps-list');
    const partialList = document.getElementById('partial-list');

    resumeInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            fileNameSpan.textContent = e.target.files[0].name;
            fileNameSpan.style.color = 'var(--accent)';
        } else {
            fileNameSpan.textContent = 'Click to Upload Resume (PDF/DOCX)';
            fileNameSpan.style.color = 'var(--text-muted)';
        }
    });

    jdInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            jdFileNameSpan.textContent = e.target.files[0].name;
            jdFileNameSpan.style.color = 'var(--accent)';
        } else {
            jdFileNameSpan.textContent = 'Optional: Upload JD (PDF/DOCX)';
            jdFileNameSpan.style.color = 'var(--text-muted)';
        }
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const jdText = document.getElementById('job-desc').value;
        const file = resumeInput.files[0];
        const jdFile = jdInput.files[0];

        if (!file || (!jdText && !jdFile)) {
            alert("Please provide both a resume and a job description!");
            return;
        }

        // Loading State
        submitBtn.disabled = true;
        btnText.textContent = 'Analyzing...';
        spinner.style.display = 'block';

        const formData = new FormData();
        formData.append('resume', file);
        if (jdFile) formData.append('jd_file', jdFile);
        formData.append('jd', jdText);

        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Failed to analyze resume');
            }

            renderResults(data);

        } catch (error) {
            alert(`Error: ${error.message}`);
        } finally {
            submitBtn.disabled = false;
            btnText.textContent = 'Analyze Match';
            spinner.style.display = 'none';
        }
    });

    function renderResults(data) {
        // Hide empty state, show results
        emptyState.classList.add('hidden');
        resultsContent.classList.remove('hidden');

        // Score
        atsScore.textContent = `${data.score}%`;
        atsScore.style.color = data.score >= 70 ? 'var(--success)' : (data.score >= 40 ? 'var(--warning)' : 'var(--danger)');
        scoreBreakdown.textContent = `Semantic: ${data.semantic_score}% | Keyword: ${data.tfidf_score}% | Skills: ${data.skill_score}%`;

        // Skills
        matchedSkills.innerHTML = data.matched_skills.map(s => `<span class="badge success">${s}</span>`).join('') || '<span style="color:var(--text-muted)">None</span>';
        missingSkills.innerHTML = data.missing_skills.map(s => `<span class="badge danger">${s}</span>`).join('') || '<span style="color:var(--text-muted)">None</span>';

        // Feedback
        const gaps = data.feedback_report.filter(f => f.status === 'GAP');
        const partial = data.feedback_report.filter(f => f.status === 'PARTIAL MATCH');

        gapsList.innerHTML = gaps.map(g => `
            <div class="feedback-item gap">
                <div class="feedback-req">❌ ${g.requirement}</div>
                <div class="feedback-msg">${g.feedback}</div>
            </div>
        `).join('') || '<p style="color:var(--text-muted)">No major gaps found!</p>';

        partialList.innerHTML = partial.map(p => `
            <div class="feedback-item partial">
                <div class="feedback-req">⚠️ ${p.requirement}</div>
                <div class="feedback-msg">${p.feedback}</div>
            </div>
        `).join('') || '<p style="color:var(--text-muted)">No partial matches found!</p>';

        // Smooth scroll to results on mobile
        if (window.innerWidth <= 1024) {
            resultsPanel.scrollIntoView({ behavior: 'smooth' });
        }
    }
});
