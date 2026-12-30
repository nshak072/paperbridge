import json
from pathlib import Path

config_path = Path(__file__).resolve().parent / "config.json"

if not config_path.is_file():
    raise FileNotFoundError(
        "Config file missing. "
        "Copy config.example.json to config.json "
        "and update your directory paths."
    )

with config_path.open("r", encoding="utf-8") as file:
    config = json.load(file)

unpaywall_email = config.get("unpaywall_email")

zotero_database = Path(config["zotero_database"]).expanduser()

if not zotero_database.is_file():
    raise FileNotFoundError(f"Zotero database not found: {zotero_database}")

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
        raise NotADirectoryError(f"Invalid directory for collection {key}: {directory}")

sync_interval = config.get("sync_interval", 10)
retry_interval = config.get("retry_interval", 86400)

if type(sync_interval) is not int or sync_interval < 10:
    raise ValueError("Sync interval must be at least 10 seconds.")

if type(retry_interval) is not int or retry_interval < 60:
    raise ValueError("Retry interval must be at least 60 seconds.")

initial_retry_delay = config.get("initial_retry_delay", 60)
max_retry_delay = config.get("max_retry_delay", 3600)

if type(initial_retry_delay) is not int or initial_retry_delay < 10:
    raise ValueError("Initial retry delay must be at least 10 seconds.")

if type(max_retry_delay) is not int or max_retry_delay < initial_retry_delay:
    raise ValueError("Maximum retry delay must be at least the initial retry delay.")
