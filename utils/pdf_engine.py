import os
import PyPDF2

pdf_text = ""

for file in os.listdir("pdfs"):
    if file.endswith(".pdf"):
        with open(os.path.join("pdfs", file), "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                pdf_text += page.extract_text()


def search_pdf(query):
    if query.lower() in pdf_text.lower():
        return "Information found in company document."
    return None