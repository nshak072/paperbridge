# Author - Year - Title.pdf
import re

from logger import logger


def clean_filename(text):
    text = re.sub(r'[\\/:*?"<>|#\[\]^]', "", text)
    text = re.sub(r"\s+", " ", text)
    text = text.strip(" .")

    return text


def generate_filename(paper):
    author = clean_filename(paper["author"])
    year = clean_filename(paper["year"])
    title = clean_filename(paper["title"])

    filename = f"{author} - {year} - {title}.pdf"

    return filename


def rename_pdf(file_path, paper):
    new_filename = generate_filename(paper)
    new_path = file_path.with_name(new_filename)

    if file_path == new_path:
        logger.debug("File already named correctly.")
        return

    if new_path.exists():
        logger.debug("Filename already exists. Skipping.")
        return
    file_path.rename(new_path)

    logger.info(f"Renamed to: {new_filename}")


if __name__ == "__main__":
    test_paper = {
        "author": "../Hassan",
        "year": "2025",
        "title": "Bubbleformer: Forecasting   Boiling with Transformers?",
    }

    print(generate_filename(test_paper))

    assert generate_filename(test_paper) == (
        "Hassan - 2025 - Bubbleformer Forecasting Boiling with Transformers.pdf"
    )

    print("Test Passed!")
