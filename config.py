import json
from pathlib import Path

config_path = Path(__file__).resolve().parent / "config.json"

with config_path.open("r", encoding="utf-8") as file:
    config = json.load(file)

zotero_database = Path(config["zotero_database"]).expanduser()

literature_directory = Path(config["literature_directory"]).expanduser()


if __name__ == "__main__":
    print(zotero_database)
    print(zotero_database.is_file())

    print(literature_directory)
    print(literature_directory.is_dir()) 