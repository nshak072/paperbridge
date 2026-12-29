from pypdf import PdfReader
from pathlib import Path
import unicodedata
import re

def extract_metadata(file_path):

    reader = PdfReader(file_path)

    text = reader.pages[0].extract_text()

    return text

def normalize_text(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    text = " ".join(text.split())

    return text

if __name__ == "__main__":
    text = "BUBBLEFORMER: Forecasting Boiling\nwith Transformers"

    print(normalize_text(text))

def match_paper(pdf_text, references):
    normalized_pdf = normalize_text(pdf_text)
    matches = []

    for item_id, paper in references.items():
        if not paper["title"]:
            continue

        normalized_title = normalize_text(paper["title"])

        if len(normalized_title.split()) < 4:
            continue

        if normalized_title in normalized_pdf:
            matches.append(paper)

    if len(matches) == 1:
        return matches[0]

    return None