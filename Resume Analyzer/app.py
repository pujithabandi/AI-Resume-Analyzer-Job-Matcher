from flask import Flask, render_template, request
import PyPDF2
import spacy

app = Flask(__name__)

# --- Load spaCy model safely (works locally + on Render) ---
def load_nlp():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        from spacy.cli import download
        download("en_core_web_sm")
        return spacy.load("en_core_web_sm")

nlp = load_nlp()


# --- Extract text from PDF ---
def extract_text_from_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""

    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content + " "

    if not text.strip():
        return "No readable text found in PDF."

    return text


# --- Extract skills using spaCy + keyword matching ---
def extract_skills(text):
    doc = nlp(text.lower())

    skill_keywords = [
        "python", "sql", "flask", "machine learning",
        "data analysis", "numpy", "pandas", "api",
        "html", "css", "javascript"
    ]

    found = set()

    # Token-based detection
    for token in doc:
        for skill in skill_keywords:
            if skill in token.text:
                found.add(skill)

    # Phrase / multi-word detection
    for chunk in doc.noun_chunks:
        for skill in skill_keywords:
            if skill in chunk.text:
                found.add(skill)

    # Fallback full-text check
    for skill in skill_keywords:
        if skill in text.lower():
            found.add(skill)

    return list(found)


# --- Extract education info ---
def extract_education(text):
    keywords = ["bachelor", "b.tech", "degree", "engineering", "master"]

    found = []
    text_lower = text.lower()

    for word in keywords:
        if word in text_lower:
            found.append(word)

    return list(set(found))


# --- Compare resume vs job description ---
def compare_with_job(resume_skills, job_desc):
    job_skills = extract_skills(job_desc)

    matched = list(set(resume_skills) & set(job_skills))
    missing = list(set(job_skills) - set(resume_skills))

    if not job_skills:
        score = 0
    else:
        score = int((len(matched) / len(job_skills)) * 100)

    return score, matched, missing


# --- Main analysis ---
def improve_resume(resume_text, job_desc):
    resume_skills = extract_skills(resume_text)
    education = extract_education(resume_text)

    score, matched, missing = compare_with_job(resume_skills, job_desc)

    return f"""
=== Resume Match Report ===

Score: {score}%

Matched Skills:
{', '.join(matched) if matched else "None"}

Missing Skills:
{', '.join(missing) if missing else "None"}

Detected Skills:
{', '.join(resume_skills) if resume_skills else "None"}

Education:
{', '.join(education) if education else "Not detected"}

Suggestions:
- Add missing skills from job description
- Quantify achievements (e.g., improved performance by 20%)
- Use action verbs (Developed, Built, Implemented)
- Include project outcomes and impact

Preview:
{resume_text[:200]}...
"""


# --- Flask route ---
@app.route("/", methods=["GET", "POST"])
def index():
    result = None

    if request.method == "POST":
        file = request.files.get("resume")
        job_desc = request.form.get("job_desc", "")

        if not file or file.filename == "":
            result = "⚠️ Please upload a PDF file."

        elif not file.filename.lower().endswith(".pdf"):
            result = "⚠️ Only PDF files are allowed."

        else:
            try:
                text = extract_text_from_pdf(file)
                result = improve_resume(text, job_desc)
            except Exception:
                result = "⚠️ Error reading PDF. Please try another file."

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run()