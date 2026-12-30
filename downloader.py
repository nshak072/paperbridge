import re
import requests
import time
from config import unpaywall_email

def extract_arxiv_id(doi):
    if not doi:
        return None

    match = re.fullmatch(
    r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5})", doi, re.IGNORECASE 
    )

    if match:
        return match.group(1)

    return None

def get_arxiv_pdf_url(arxiv_id):
    return f"https://arxiv.org/pdf/{arxiv_id}"

def fetch_pdf(url):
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

def get_unpaywall_data(doi):
    if not unpaywall_email:
        return None

    url = f"https://api.unpaywall.org/v2/{doi}"

    response = requests.get(url, params={"email": unpaywall_email}, timeout=10)

    response.raise_for_status()

    return response.json()

def get_unpaywall_pdf_url(doi):
    data = get_unpaywall_data(doi)

    if not data:
        return None

    location = data.get("best_oa_location")

    if not location:
        return None

    return location.get("url_for_pdf")

if __name__ == "__main__":
    url = get_unpaywall_pdf_url("10.1038/s41467-023-37899-7")

    if url:
        pdf = fetch_pdf(url)

        print(type(pdf))
        print(len(pdf))
        print(pdf[:10])