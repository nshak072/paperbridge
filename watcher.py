from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from metadata import extract_metadata, match_paper
from zotero import get_references
from rename import rename_pdf
from config import literature_directory
import time

#script_path = Path(__file__).resolve()

#vault_path = script_path.parents[2]

#literature_review = vault_path / "03 - Literature" / "Literature Reviews"

#print(literature_review)
#print(literature_review.is_dir())

references = get_references()

print(f"Loaded {len(references)} Zotero references.")

class PDFHandler(FileSystemEventHandler):

    def on_created(self,event):

        file_path = Path(event.src_path)
        
        if not event.is_directory and file_path.suffix.lower() == ".pdf":
                print(f"New PDF detected: {event.src_path}")

                pdf_text = extract_metadata(file_path)

                match = match_paper(pdf_text, references)

                if match:
                    rename_pdf(file_path, match)
                else:
                     print("No matching reference found.")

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
     
        





