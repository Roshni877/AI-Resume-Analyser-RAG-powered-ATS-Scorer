import io
import re
import pdfplumber
import docx

def clean_text(text):
    """Clean extracted text by stripping bullet symbols, tabs, and excess newlines."""
    if not text:
        return ""
    text = re.sub(r"[\u2022\u25cf\u25aa\-\*]\s*", " ", text)
    text = re.sub(r"[\t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()

def chunk_text(text, max_words=50, overlap=10):
    """Split into overlapping word-window chunks - simple, robust, format-agnostic."""
    words = text.split()
    chunks = []
    step = max_words - overlap
    for i in range(0, len(words), step):
        chunk = " ".join(words[i:i + max_words])
        if len(chunk.split()) > 5:   # skip tiny fragments
            chunks.append(chunk)
        if i + max_words >= len(words):
            break
    return chunks

def split_jd_requirements(jd_text):
    """Split JD into individual requirement/responsibility lines."""
    lines = re.split(r"[\n\.\u2022]", jd_text)
    reqs = [l.strip(" -*\t") for l in lines if len(l.strip()) > 15]
    return reqs

def extract_text_from_pdf(file_bytes_or_path):
    """Extract text from a PDF file."""
    text = []
    # Check if it's a file path or bytes
    if isinstance(file_bytes_or_path, str):
        # file path
        with pdfplumber.open(file_bytes_or_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
    else:
        # bytes
        with pdfplumber.open(io.BytesIO(file_bytes_or_path)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
    return clean_text("\n".join(text))

def extract_text_from_docx(file_bytes_or_path):
    """Extract text from a DOCX file."""
    if isinstance(file_bytes_or_path, str):
        doc = docx.Document(file_bytes_or_path)
    else:
        doc = docx.Document(io.BytesIO(file_bytes_or_path))
    
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    return clean_text("\n".join(full_text))

def extract_contact_info(text):
    """Extract basic contact info like email and phone number."""
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    phone_pattern = r'\(?\b[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b'
    
    emails = re.findall(email_pattern, text)
    phones = re.findall(phone_pattern, text)
    
    return {
        "emails": list(set(emails)),
        "phones": list(set(phones))
    }

def extract_skills(text, curated_skills=None):
    """
    Extract skills from text based on a predefined dictionary.
    This is a naive matching for demonstration.
    """
    if curated_skills is None:
        curated_skills = [
            "python", "java", "c++", "javascript", "react", "node.js", "html", "css",
            "sql", "nosql", "mongodb", "postgresql", "mysql", "machine learning",
            "deep learning", "ai", "artificial intelligence", "nlp", "computer vision",
            "aws", "azure", "gcp", "docker", "kubernetes", "git", "linux", "agile",
            "scrum", "project management", "data analysis", "pandas", "numpy", "pytorch",
            "tensorflow", "scikit-learn", "keras", "fastapi", "flask", "django", "rest api",
            "graphql", "microservices", "ci/cd", "jenkins", "github actions", "jira"
        ]
        
    found_skills = []
    text_lower = text.lower()
    for skill in curated_skills:
        # Use regex boundary for exact word matching
        if re.search(r'\b' + re.escape(skill) + r'\b', text_lower):
            found_skills.append(skill.title())
            
    return list(set(found_skills))
