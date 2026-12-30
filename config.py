import json
from pathlib import Path

config_path = Path(__file__).resolve().parent / "config.json"

if not config_path.is_file():
    raise FileNotFoundError(
        "Config file missing."
        "Copy config.example.json to config.json "
        "Update your directory paths."
    )

with config_path.open("r", encoding="utf-8") as file:
    config = json.load(file)

unpaywall_email = config.get("unpaywall_email")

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

collection_mappings = {
    key: Path(directory).expanduser()
    for key, directory in config["collection_mappings"].items()
}

for key, directory in collection_mappings.items():
    if not directory.is_dir():
        raise NotADirectoryError(
            f"Invalid directory for collection {key}: {directory}"
        )
