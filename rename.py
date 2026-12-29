#Author - Year - Title.pdf
import re
from pathlib import Path

def generate_filename(paper):
    author = paper["author"]
    year = paper["year"]
    title = paper["title"]

    title = re.sub(r'[\\/:*?"<>|#\[\]^]', '', title)

    filename = f"{author} - {year} - {title}.pdf"

    return filename

def rename_pdf(file_path, paper):
    new_filename = generate_filename(paper)
    new_path = file_path.with_name(new_filename)

    if file_path == new_path: 
        print("File already named correctly.")
        return

    if new_path.exists():
        print("Filename already exists. Skipping.")
        return
    file_path.rename(new_path)

    print(f"Renamed to: {new_filename}")

if __name__ == "__main__":

    test_paper = {
        "author": "Hassan",
        "year": "2025",
        "title": "Bubbleformer: Forecasting Boiling with Transformers"
    }

    print(generate_filename(test_paper))