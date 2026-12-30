# PaperBridge

PaperBridge copies PDFs from Zotero collections into folders you choose, including folders inside an Obsidian vault. Add a reference in Zotero and PaperBridge checks for it on the next pass. On macOS it can run at login with Terminal closed.

For example, a Zotero attachment named `2507.21244v1.pdf` can appear in your reading folder as

```text
Hassan - 2025 - Bubbleformer Forecasting Boiling with Transformers.pdf
```

PaperBridge leaves Zotero's originals alone. Sync is one-way. Removing a reference from Zotero leaves the exported PDF in place. Deleting an exported PDF can cause it to reappear on the next pass.

## Quick start on macOS

Tested with Python 3.14, Zotero Desktop and a local filesystem that supports hard links. Obsidian is optional. Keep the project in a stable location if you plan to install the background service.

1. In Zotero, open **Settings → Advanced** and enable **Allow other applications on this computer to communicate with Zotero**. Leave Zotero running. PaperBridge uses the [local API](https://www.zotero.org/support/dev/web_api/v3/local_api) for your personal library.
2. Install PaperBridge and create an empty reading folder.

```bash
git clone https://github.com/nshak072/paperbridge.git
cd paperbridge
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p "$HOME/Documents/Literature Reviews"
cp config.example.json config.json
```

3. List your collection names and keys. This command works before you configure PaperBridge.

```bash
python - <<'PY'
import requests

response = requests.get("http://localhost:23119/api/users/0/collections", timeout=10)
response.raise_for_status()
for collection in response.json():
    print(collection["key"], collection["data"]["name"])
PY
```

4. Edit `config.json`. Replace `YOUR_COLLECTION_KEY` with a key from step 3. Set the paths to match your Mac. Use absolute paths or paths beginning with `~/`. All destination folders must already exist.

```json
{
    "zotero_database": "~/Zotero/zotero.sqlite",
    "literature_directory": "~/Documents/Literature Reviews",
    "collection_mappings": {
        "YOUR_COLLECTION_KEY": "~/Documents/Literature Reviews"
    },
    "unpaywall_email": "",
    "sync_interval": 10,
    "retry_interval": 86400,
    "initial_retry_delay": 60,
    "max_retry_delay": 3600
}
```

`collection_mappings` controls sync destinations. Add one key and folder per collection, including subcollections you want to sync. `literature_directory` is the folder for the separate rename watcher. The database path locates Zotero's adjacent `storage` folder. Both paths are validated at startup.

5. Preview proposed copies and downloads.

```bash
python zotero_api.py
```

The preview writes no PDFs. It contacts local Zotero and may query Unpaywall if enabled. If the preview looks right, start continuous sync.

```bash
python sync.py
```

Add a paper with a stored PDF to the mapped collection. Look for a `Copied` message and check the destination folder. Press **Ctrl+C** to stop. PaperBridge waits 10 seconds between completed passes by default. Download time varies with the server and file size.

## How PaperBridge finds PDFs

- **Zotero attachments** come first. Additional PDFs with different contents can receive an attachment key suffix. Keep stored files downloaded locally. Linked files outside Zotero storage and cloud-only attachments may be skipped.
- **arXiv** is used when there are no PDF attachments and the DOI matches a supported numeric arXiv identifier.
- **Unpaywall** is optional for other DOIs. Set `unpaywall_email` to your email to send eligible DOIs and that email to the [Unpaywall API](https://unpaywall.org/api). PaperBridge tries the direct PDF URL from the best open-access location. If no PDF is available, attach a copy you have access to in Zotero.

External downloads contact arXiv or the provider hosting the PDF. PaperBridge checks the PDF signature and uses temporary files to avoid publishing partial writes. It skips existing download filenames. Editing a title or year can produce another filename. This is a copy workflow, not a backup or version manager.

Keep `config.json` private. It is ignored by Git. Logs can contain filenames, paths and DOIs.

## Run at login

Stop any foreground sync first. From the project directory with the virtual environment active, run

```bash
python service.py install
python service.py start
python service.py status
```

The macOS LaunchAgent uses the Python interpreter and project path from installation. Keep Zotero open for syncing. If Zotero closes, PaperBridge tries again on the next cycle.

| Command | Effect |
|---|---|
| `python service.py status` | Check whether the agent is installed and loaded |
| `python service.py stop` | Unload it for this login |
| `python service.py start` | Load an installed agent |
| `python service.py uninstall` | Remove the agent and keep your PDFs, config and logs |

Restart after changing settings. Uninstall and reinstall if you move the project or virtual environment. Check activity with

```bash
tail -f ~/Library/Logs/PaperBridge/paperbridge.log
```

**Ctrl+C** exits the log viewer. The agent keeps running. Logs rotate at about 5 MiB with five backups.

## Other commands and troubleshooting

- **Rename PDFs manually added to a folder** with `python watcher.py`. This separate foreground tool reads the first page and renames a new PDF in place when it finds one matching Zotero title of at least four words. Restart it to refresh references. Scans and ambiguous titles may be skipped. Use a separate inbox to avoid processing the sync output twice.
- **No activity** — check Zotero's local API setting, collection key, and destination paths. An installed agent can be loaded while its script is failing. Stop it and run `python sync.py` in Terminal to see startup errors.
- **Retries** — all intervals are in seconds. The minimum sync interval is 10. Unavailable PDFs are retried after 24 hours by default. Transient download failures back off from 60 seconds to an hour. Restarting clears the in-memory retry history.

## Development

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Tests use temporary folders, simulated network responses and mocked macOS service commands.

## License

[MIT](LICENSE) © 2026 Nassar Shakir
