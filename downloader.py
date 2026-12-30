import re
import requests
import time

def extract_arxiv_id(doi):
    if not doi:
        return None

    match = re.fullmatch(
    r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5})", doi, re.IGNORECASE 
    )

    if match:
        return match.group(1)

    return None

def fetch_arxiv_pdf(arxiv_id):
    url = f"https://arxiv.org/pdf/{arxiv_id}"

    time.sleep(3)

    response = requests.get(url, timeout=30)
    response.raise_for_status()

    if not response.content.startswith(b"%PDF-"):
        raise ValueError("Downladed file is not a valid PDF")

    return response.content

def save_pdf(pdf_content, destination):
    with destination.open("xb") as file:
        file.write(pdf_content)

    print(f"Downloaded: {destination.name}")


if __name__ == "__main__":
    pdf = fetch_arxiv_pdf("2507.21244")

    print(type(pdf))
    print(len(pdf))
    print(pdf[:10])