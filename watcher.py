import time
from pathlib import Path

import requests
from pypdf.errors import PyPdfError
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from config import literature_directory
from logger import logger
from metadata import extract_metadata, match_paper
from rename import rename_pdf
from zotero_api import get_references


class PDFHandler(FileSystemEventHandler):
    def __init__(self, references):
        super().__init__()
        self.references = references

    def on_created(self, event):

        file_path = Path(event.src_path)

        if not event.is_directory and file_path.suffix.lower() == ".pdf":
            logger.info(f"New PDF detected: {event.src_path}")

            try:
                pdf_text = extract_metadata(file_path)

                match = match_paper(pdf_text, self.references)

                if match:
                    rename_pdf(file_path, match)
                else:
                    logger.info("No matching reference found.")

            except (PyPdfError, OSError, IndexError) as error:
                logger.error(f"Could not process {file_path.name}: {error}")


def main():
    try:
        references = get_references()

        logger.info(f"Loaded {len(references)} Zotero references.")

    except requests.exceptions.Timeout:
        logger.error("Zotero connection timed out.")
        raise SystemExit(1)

    except requests.exceptions.ConnectionError:
        logger.error("Could not connect to Zotero. Make sure Zotero is running.")
        raise SystemExit(1)

    except requests.exceptions.HTTPError as error:
        logger.error(f"Zotero API returned an HTTP error: {error}")
        raise SystemExit(1)

    event_handler = PDFHandler(references)

    observer = Observer()

    observer.schedule(event_handler, str(literature_directory), recursive=False)

    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        observer.stop()
        observer.join()


if __name__ == "__main__":
    main()
