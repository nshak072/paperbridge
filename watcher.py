from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from metadata import extract_metadata, match_paper
from zotero_api import get_references
from rename import rename_pdf
from config import literature_directory
from pypdf.errors import PyPdfError
import requests
import time

#script_path = Path(__file__).resolve()

#vault_path = script_path.parents[2]

#literature_review = vault_path / "03 - Literature" / "Literature Reviews"

#print(literature_review)
#print(literature_review.is_dir())


try:
    references = get_references()

    print(f"Loaded {len(references)} Zotero references.")

except requests.exceptions.Timeout:
    print("Connection Timed out.")
    raise SystemExit(1)

except requests.exceptions.ConnectionError:
    print("Could not connect to Zotero. Make sure Zotero is Running.")
    raise SystemExit(1)

except requests.exceptions.HTTPError as error:
    print(f"Zotero API returned an HTTP error: {error}")
    raise SystemExit(1)

class PDFHandler(FileSystemEventHandler):

    def on_created(self, event):

        file_path = Path(event.src_path)
        
        if not event.is_directory and file_path.suffix.lower() == ".pdf":
            print(f"New PDF detected: {event.src_path}")

            try:
                pdf_text = extract_metadata(file_path)

                match = match_paper(pdf_text, references)

                if match:
                    rename_pdf(file_path, match)
                else:
                    print("No matching reference found.")

            except (PyPdfError, OSError, IndexError) as error:
                print(f"Could not process {file_path.name}: {error}")

event_handler = PDFHandler()

observer = Observer()

observer.schedule(event_handler, str(literature_directory), recursive=False)

observer.start()

try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    observer.stop()
observer.join()
     
        





