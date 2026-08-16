import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

COMMON_SKILLS = [
    "python", "java", "javascript", "typescript", "c++", "c#", "sql", "nosql", "mongodb", "postgresql", "mysql",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "ci/cd", "git", "linux", "react", "node.js", "angular",
    "django", "flask", "fastapi", "spring", "tensorflow", "pytorch", "scikit-learn", "pandas", "numpy", "spark",
    "hadoop", "airflow", "tableau", "power bi", "excel", "machine learning", "deep learning", "nlp", "computer vision",
    "data analysis", "data engineering", "rest api", "graphql", "agile", "scrum", "devops", "microservices",
    "communication", "leadership", "teamwork", "problem solving", "project management", "stakeholder management"
]

class ResumeMatcher:
    def __init__(self, model_name='all-MiniLM-L6-v2'):
        # Initialize Sentence Transformer model
        print(f"Loading SentenceTransformer model '{model_name}'...")
        self.model = SentenceTransformer(model_name)
        print("Model loaded successfully.")
        
    def get_embedding(self, text):
        return self.model.encode([text])[0]
        
    def build_faiss_index(self, chunks):
        """Build a FAISS IndexFlatIP (cosine similarity) for the given chunks."""
        if not chunks:
            return None, None
            
        embeddings = self.model.encode(chunks, normalize_embeddings=True)
        dimension = embeddings.shape[1]
        
        index = faiss.IndexFlatIP(dimension)
        index.add(np.array(embeddings, dtype="float32"))
        
        return index, embeddings
        
    def retrieve_for_requirements(self, index, resume_chunks, jd_requirements, top_k=2):
        """Search the FAISS index for each JD requirement to find the best matching resume chunks."""
        if not index or not resume_chunks or not jd_requirements:
            return []
            
        retrieval_results = []
        for req in jd_requirements:
            query_vec = self.model.encode([req], normalize_embeddings=True)
            scores, indices = index.search(np.array(query_vec, dtype="float32"), top_k)
            
            matches = []
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:
                    continue
                matches.append({"chunk": resume_chunks[idx], "score": float(score)})
                
            best_score = matches[0]["score"] if matches else 0.0
            retrieval_results.append({
                "requirement": req,
                "matches": matches,
                "best_score": best_score
            })
            
        return retrieval_results

    def semantic_coverage_score(self, retrieval_results):
        if not retrieval_results:
            return 0.0
        scores = [r["best_score"] for r in retrieval_results]
        avg = float(np.mean(scores))
        return max(0.0, min(1.0, avg)) * 100

    def keyword_overlap_score(self, resume_text, jd_text):
        vectorizer = TfidfVectorizer(stop_words="english", max_features=200)
        try:
            tfidf = vectorizer.fit_transform([jd_text, resume_text])
            jd_vec, resume_vec = tfidf[0], tfidf[1]
            vocab = vectorizer.get_feature_names_out()
            jd_terms = set(vocab[i] for i in jd_vec.nonzero()[1])
            resume_terms = set(vocab[i] for i in resume_vec.nonzero()[1])
            if not jd_terms:
                return 0.0
            overlap = jd_terms & resume_terms
            return (len(overlap) / len(jd_terms)) * 100
        except ValueError:
            return 0.0

    def skills_coverage(self, resume_text, jd_text):
        resume_low, jd_low = resume_text.lower(), jd_text.lower()
        jd_skills = [s for s in COMMON_SKILLS if s in jd_low]
        if not jd_skills:
            return 100.0, [], []  # no recognizable skills listed in JD -> don't penalize
        
        matched = [s for s in jd_skills if s in resume_low]
        missing = [s for s in jd_skills if s not in resume_low]
        return (len(matched) / len(jd_skills)) * 100, matched, missing

    def compute_semantic_similarity(self, jd_text, resume_text):
        """Compute similarity using Sentence Transformers and Cosine Similarity."""
        jd_embedding = self.get_embedding(jd_text)
        resume_embedding = self.get_embedding(resume_text)
        
        # Calculate cosine similarity
        similarity = np.dot(jd_embedding, resume_embedding) / (np.linalg.norm(jd_embedding) * np.linalg.norm(resume_embedding))
        return float(similarity)

    def compute_tfidf_similarity(self, jd_text, resume_text):
        """Compute similarity using TF-IDF for exact keyword matching."""
        vectorizer = TfidfVectorizer(stop_words='english')
        try:
            tfidf_matrix = vectorizer.fit_transform([jd_text, resume_text])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return float(similarity)
        except ValueError:
            return 0.0

    def compute_hybrid_score(self, jd_text, resume_text, weight_semantic=0.7, weight_tfidf=0.3):
        """Compute a combined score emphasizing both semantic meaning and keyword matches."""
        semantic_score = self.compute_semantic_similarity(jd_text, resume_text)
        tfidf_score = self.compute_tfidf_similarity(jd_text, resume_text)
        
        hybrid_score = (semantic_score * weight_semantic) + (tfidf_score * weight_tfidf)
        # Normalize to 0-100%
        return max(0.0, min(100.0, hybrid_score * 100))

    def analyze_skill_gap(self, jd_skills, resume_skills):
        """Identify missing skills."""
        jd_skills_lower = [s.lower() for s in jd_skills]
        resume_skills_lower = [s.lower() for s in resume_skills]
        
        missing_skills = [skill for skill in jd_skills_lower if skill not in resume_skills_lower]
        matched_skills = [skill for skill in jd_skills_lower if skill in resume_skills_lower]
        
        return {
            "missing": [s.title() for s in missing_skills],
            "matched": [s.title() for s in matched_skills]
        }
