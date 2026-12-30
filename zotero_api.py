import requests
from pathlib import Path
from config import zotero_database, collection_mappings
from rename import generate_filename
import shutil
from downloader import (
    extract_arxiv_id,
    get_arxiv_pdf_url,
    get_unpaywall_pdf_url,
    fetch_pdf,
    save_pdf
)

base_url = "http://localhost:23119/api/users/0"

def get_collections():
    response = requests.get(f"{base_url}/collections",timeout=10)

    response.raise_for_status()

    return response.json()

def get_collection_items(collection_key):

    response = requests.get(f"{base_url}/collections/{collection_key}/items/top", timeout=10)

    response.raise_for_status()

    return response.json()
    """
    for collection in response.json():
        name = collection["data"]["name"]
        key = collection["key"]
        num_items = collection["meta"]["numItems"]

        print(f"{name} | {key} | {num_items}")
    """
def get_item_children(item_key):
    response = requests.get(f"{base_url}/items/{item_key}/children", timeout=10)

    response.raise_for_status()

    return response.json()


def get_pdf_attachments(item_key):
    children = get_item_children(item_key)

    pdf_attachments = []

    for child in children:
        data = child["data"]

        if data.get("itemType") == "attachment" and data.get("contentType") == "application/pdf":
            pdf_attachments.append(child)
    return pdf_attachments

def get_attachment_path(attachment):
    storage_directory = zotero_database.parent / "storage"
    attachment_key = attachment["key"]
    filename = attachment["data"]["filename"]

    file_path = storage_directory / attachment_key / filename

    return file_path

def extract_paper_metadata(item):
    data = item["data"]
    meta = item["meta"]

    creators = data.get("creators") or []
    if creators:
        author = creators[0].get("lastName") or creators[0].get("name") or "Unknown"
    else:
        author = "Unknown"

    date = meta.get("parsedDate")
    year = date[:4] if date else "Unknown"
    title = data.get("title") or "Untitled"

    return {
        "author": author,
        "year": year,
        "title": title
    }

def copy_pdf(item, attachment, destination_directory, dry_run=True):
    source = get_attachment_path(attachment)
    paper = extract_paper_metadata(item)
    filename = generate_filename(paper)
    destination = destination_directory / filename

    if not source.is_file():
        print(f"Source not found: {source}")
        return

    if destination.exists():
        print(f"Already exists: {filename}")
        return

    if dry_run:
        print(f"Would copy: {filename}")
        return
    
    shutil.copy2(source, destination)
    print(f"Copied: {filename}")

def get_all_items():
    response =  requests.get(f"{base_url}/items/top", timeout=10)

    response.raise_for_status()

    return response.json()

def get_references():
    items = get_all_items()
    papers = {}

    for item in items:
        if item["data"]["itemType"] in ("attachment", "note", "annotation"):
            continue
        item_key = item["key"]
        paper = extract_paper_metadata(item)

        papers[item_key] = paper

    return papers

def download_missing_pdf(item, destination_directory, dry_run=True):

    paper = extract_paper_metadata(item)
    filename = generate_filename(paper)
    destination = destination_directory / filename

    if destination.exists():
        print(f"Already exists: {filename}")
        return

    doi = item["data"].get("DOI")

    if not doi:
        print(f"No DOI available: {filename}")
        return

    arxiv_id = extract_arxiv_id(doi)

    try:
        if arxiv_id:
            url = get_arxiv_pdf_url(arxiv_id)
        else:
            url = get_unpaywall_pdf_url(doi)

        if not url:
            print(f"No open-access PDF found: {filename}")
            return

        if dry_run:
            print(f"Would download: {filename}")
            print(f"URL: {url}")
            return

        pdf_content = fetch_pdf(url)
        save_pdf(pdf_content, destination)

    except (requests.exceptions.RequestException, ValueError, OSError) as error:
        print(f"Download failed for {filename}: {error}")

def sync_collection(collection_key, destination_directory, dry_run=True):
    items = get_collection_items(collection_key)

    for item in items:
        attachments = get_pdf_attachments(item["key"])

        if not attachments:
            download_missing_pdf(item, destination_directory, dry_run=dry_run)
            continue

        for attachment in attachments:
            copy_pdf(item, attachment, destination_directory, dry_run=dry_run)


if __name__ == "__main__":
    for collection_key, destination_directory in collection_mappings.items():
        print(f"Syncing collection: {collection_key}")
        print(f"Destination: {destination_directory}")

        sync_collection(collection_key, destination_directory, dry_run=True)

