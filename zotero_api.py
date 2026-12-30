import filecmp
import time

import requests

from config import (
    collection_mappings,
    initial_retry_delay,
    max_retry_delay,
    retry_interval,
    zotero_database,
)
from downloader import (
    extract_arxiv_id,
    fetch_pdf,
    get_arxiv_pdf_url,
    get_unpaywall_pdf_url,
    save_pdf,
)
from file_utils import atomic_copy
from logger import logger
from rename import generate_filename

failed_downloads = {}


def record_failure(doi, unavailable=False, retry_after=0):

    previous = failed_downloads.get(doi, {})

    attempts = previous.get("attempts", 0) + 1

    if unavailable:
        delay = retry_interval
        attempts = 0

    else:
        delay = min(initial_retry_delay * 2 ** min(attempts - 1, 30), max_retry_delay)

    delay = max(delay, retry_after)

    failed_downloads[doi] = {"attempts": attempts, "retry_at": time.monotonic() + delay}

    logger.warning(f"Retrying {doi} in {delay} seconds.")


base_url = "http://localhost:23119/api/users/0"


def get_collections():
    response = requests.get(f"{base_url}/collections", timeout=10)

    response.raise_for_status()

    return response.json()


def get_collection_items(collection_key):

    response = requests.get(
        f"{base_url}/collections/{collection_key}/items/top", timeout=10
    )

    response.raise_for_status()

    return response.json()


def get_item_children(item_key):
    response = requests.get(f"{base_url}/items/{item_key}/children", timeout=10)

    response.raise_for_status()

    return response.json()


def get_pdf_attachments(item_key):
    children = get_item_children(item_key)

    pdf_attachments = []

    for child in children:
        data = child["data"]

        if (
            data.get("itemType") == "attachment"
            and data.get("contentType") == "application/pdf"
        ):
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
    meta = item.get("meta") or {}

    creators = data.get("creators") or []
    if creators:
        author = creators[0].get("lastName") or creators[0].get("name") or "Unknown"
    else:
        author = "Unknown"

    date = meta.get("parsedDate")
    year = date[:4] if date else "Unknown"
    title = data.get("title") or "Untitled"

    return {"author": author, "year": year, "title": title}


def get_pdf_destination(source, destination, attachment_key):

    alternative = destination.with_name(
        f"{destination.stem} - {attachment_key}{destination.suffix}"
    )

    if alternative.exists():
        return alternative

    if not destination.exists():
        return destination

    if filecmp.cmp(source, destination, shallow=False):
        return destination

    return alternative


def copy_pdf(item, attachment, destination_directory, dry_run=True):

    source = get_attachment_path(attachment)
    paper = extract_paper_metadata(item)
    filename = generate_filename(paper)
    destination = destination_directory / filename

    if not source.is_file():
        logger.warning(f"Source not found: {source}")
        return

    destination = get_pdf_destination(source, destination, attachment["key"])

    if destination.exists():
        return

    if dry_run:
        print(f"Would copy: {destination.name}")
        return

    try:
        atomic_copy(source, destination)
        logger.info(f"Copied: {destination.name}")

    except FileExistsError:
        logger.debug(f"Already exists: {destination.name}")


def get_all_items():
    response = requests.get(f"{base_url}/items/top", timeout=10)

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
        return

    doi = item["data"].get("DOI")

    if not doi:
        return

    if not dry_run and not can_retry(doi):
        return

    arxiv_id = extract_arxiv_id(doi)

    try:
        if arxiv_id:
            url = get_arxiv_pdf_url(arxiv_id)
        else:
            url = get_unpaywall_pdf_url(doi)

        if not url:
            logger.info(f"No open-access PDF found: {filename}")

            if not dry_run:
                record_failure(doi, unavailable=True)

            return

        if dry_run:
            print(f"Would download: {filename}")
            print(f"URL: {url}")
            return

        pdf_content = fetch_pdf(url)
        save_pdf(pdf_content, destination)

        failed_downloads.pop(doi, None)

    except requests.exceptions.HTTPError as error:
        status = error.response.status_code

        logger.error(f"HTTP error {status} for {filename}")

        if not dry_run:
            retry_after = error.response.headers.get("Retry-After", "")

            if retry_after.isdigit():
                retry_after = int(retry_after)
            else:
                retry_after = 0

            record_failure(
                doi, unavailable=status in (403, 404), retry_after=retry_after
            )

    except requests.exceptions.RequestException as error:
        logger.error(f"Network error for {filename}: {type(error).__name__}")

        if not dry_run:
            record_failure(doi)

    except ValueError as error:
        logger.error(f"Invalid PDF or response for {filename}: {error}")

        if not dry_run:
            record_failure(doi)

    except OSError as error:
        logger.error(f"Filesystem error for {filename}: {error}")


def sync_collection(collection_key, destination_directory, dry_run=True):

    items = get_collection_items(collection_key)

    for item in items:
        try:
            if item["data"]["itemType"] in ("attachment", "note", "annotation"):
                continue

            num_children = item.get("meta", {}).get("numChildren")

            if num_children == 0:
                attachments = []
            else:
                attachments = get_pdf_attachments(item["key"])

            if not attachments:
                download_missing_pdf(item, destination_directory, dry_run=dry_run)
                continue

            for attachment in attachments:
                copy_pdf(item, attachment, destination_directory, dry_run=dry_run)

        except (
            requests.exceptions.RequestException,
            OSError,
            ValueError,
            KeyError,
        ) as error:
            logger.error(
                f"Could not process item {item.get('key')}: {type(error).__name__}"
            )


def can_retry(doi):

    if doi not in failed_downloads:
        return True

    retry_at = failed_downloads[doi]["retry_at"]

    return time.monotonic() >= retry_at


if __name__ == "__main__":
    for collection_key, destination_directory in collection_mappings.items():
        print(f"Syncing collection: {collection_key}")
        print(f"Destination: {destination_directory}")

        sync_collection(collection_key, destination_directory, dry_run=True)
