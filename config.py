import json
from pathlib import Path

config_path = Path(__file__).resolve().parent / "config.json"

with config_path.open("r", encoding="utf-8") as file:
    config = json.load(file)

if not config_path.is_file():
    raise FileNotFoundError(
        "Config file missing."
        "Copy config.example.json to config.json "
        "Update your directory paths."
    )

zotero_database = Path(config["zotero_database"]).expanduser()

if not zotero_database.is_file():
    raise FileNotFoundError(
        f"Zotero database not found: {zotero_database}"
    )


literature_directory = Path(config["literature_directory"]).expanduser()

if not literature_directory.is_dir():
    raise NotADirectoryError(
        f"Literature directory not found or invalid: {literature_directory}"
    )

if __name__ == "__main__":
    print(zotero_database)
    print(zotero_database.is_file())

    print(literature_directory)
    print(literature_directory.is_dir()) 