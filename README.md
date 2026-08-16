# 📄 AI Resume Analyzer & RAG-powered ATS Scorer

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Gradio](https://img.shields.io/badge/Gradio-UI-orange)
![PyTorch](https://img.shields.io/badge/PyTorch-Deep%20Learning-red)
![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Transformers-yellow)

An advanced, AI-powered Resume Analyzer and Applicant Tracking System (ATS) Scorer. It utilizes **Retrieval-Augmented Generation (RAG)** and **Large Language Models (LLMs)** to evaluate resumes against job descriptions, providing an accurate match score along with granular, requirement-by-requirement feedback.

## ✨ Features

- **Accurate ATS Scoring**: Uses a weighted combination of Semantic Coverage (50%), Keyword/TF-IDF Overlap (30%), and Skills-list Match (20%).
- **RAG-Powered Feedback**: Analyzes individual job requirements against resume snippets using FAISS and generates specific feedback via the `google/flan-t5-base` LLM.
- **Skill Extraction & Gap Analysis**: Identifies matched skills, missing skills, and partial matches to help candidates tailor their resumes.
- **Batch Resume Ranking**: Rank multiple candidates against a single job description instantly.
- **Beautiful UI**: Glassmorphism-inspired dark theme built with Gradio for a premium user experience.

## 🛠️ Tech Stack

- **Frontend**: Gradio (for `app.py`), HTML/CSS
- **Backend API**: Flask (for `server.py`)
- **AI / ML**: 
  - `Transformers` & `PyTorch` (LLM Generation)
  - `sentence-transformers` (Embeddings)
  - `FAISS` (Vector Database Retrieval)
  - `scikit-learn` (TF-IDF and Keyword Matching)
- **Data Parsing**: `pdfplumber`, `python-docx`

## 🚀 How to Run Locally

1. **Clone the repository**:
   ```bash
   git clone https://github.com/Roshni877/AI-Resume-Analyser-RAG-powered-ATS-Scorer.git
   cd AI-Resume-Analyser-RAG-powered-ATS-Scorer
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Mac/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Start the Application**:
   - To run the **Gradio Web App** (Recommended):
     ```bash
     python main.py
     ```
   - To run the **Flask API Backend**:
     ```bash
     python server.py
     ```

5. Open your browser and go to `http://127.0.0.1:7860/`

## ☁️ Deployment (Hugging Face Spaces)

Because this application utilizes heavy machine learning models (PyTorch, Transformers), **it cannot be deployed on Vercel** or standard serverless platforms due to strict 500MB size limits. 

The recommended way to deploy this app is on **Hugging Face Spaces** (Free):

1. Go to [Hugging Face Spaces](https://huggingface.co/spaces) and create a new Space.
2. Select **Gradio** as the Space SDK and choose a public or private visibility.
3. Once the Space is created, link your GitHub repository or push directly to the Hugging Face remote:
   ```bash
   git remote add huggingface https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME
   git push huggingface main
   ```
4. Hugging Face will automatically install the requirements and host your application!

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the issues page.
