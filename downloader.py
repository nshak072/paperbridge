import re
import time

import requests

from config import unpaywall_email
from file_utils import atomic_writer
from logger import logger


def extract_arxiv_id(doi):
    if not doi:
        return None

    match = re.fullmatch(r"10\.48550/arxiv\.([0-9]{4}\.[0-9]{4,5})", doi, re.IGNORECASE)

    if match:
        return match.group(1)

    return None


def get_arxiv_pdf_url(arxiv_id):
    return f"https://arxiv.org/pdf/{arxiv_id}"


PDF_REQUEST_GAP = 3.0
_next_pdf_request = 0.0


def fetch_pdf(url):
    """Space sequential requests without delaying the first download after idle time."""
    global _next_pdf_request
    remaining = _next_pdf_request - time.monotonic()
    if remaining > 0:
        time.sleep(remaining)

    try:
        response = requests.get(url, timeout=30)
    finally:
        _next_pdf_request = time.monotonic() + PDF_REQUEST_GAP

    response.raise_for_status()

    if not response.content.startswith(b"%PDF-"):
        raise ValueError("Downloaded file is not a valid PDF")

    return response.content


def save_pdf(pdf_content, destination):
    try:
        with atomic_writer(destination) as file:
            file.write(pdf_content)

        logger.info(f"Downloaded: {destination.name}")

    except FileExistsError:
        logger.debug(f"Already exists: {destination.name}")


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
