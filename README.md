# PaperBridge

PaperBridge is a Python application that automatically organizes
research PDFs using metadata from your local Zotero library.

Designed for researchers who use Zotero alongside Obsidian
or other directory-based literature management systems.

## Features

- Automatic detection of newly added PDFs
- Local Zotero database integration
- PDF text extraction and title matching
- Automatic filename generation
- Filename collision protection
- Configurable directories
- Offline operation

## Example

Before:

    2507.21244v1.pdf

After:

    Hassan - 2025 - Bubbleformer Forecasting Boiling with Transformers.pdf

## Installation

Clone the repository:

```bash
git clone https://github.com/nshak072/paperbridge.git
cd paperbridge
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

Copy the example configuration:

```bash
cp config.example.json config.json
```

Edit config.json to specify your directories:

```json
{
  "zotero_database": "~/Zotero/zotero.sqlite",
  "literature_directory": "~/Documents/Literature Reviews"
}
```

## Usage

```bash
python watcher.py
```

Add a PDF to the configured literature directory.
PaperBridge will attempt to match its contents against
your Zotero references and rename it automatically.

Press Ctrl+C to stop monitoring.

## Limitations

- Requires a matching reference in Zotero.
- Scanned PDFs without extractable text may fail to match.
- Short titles and ambiguous matches are skipped.
- Zotero database locking may interfere with startup.
- References are loaded at startup.
- Currently tested on macOS.

## Roadmap

- Zotero local API integration
- Automatic PDF retrieval
- Collection-to-directory mapping
- Customizable filename formats
- Improved reference matching
- Background execution
- Cross-platform support

## License

PaperBridge is distributed under the [MIT License](LICENSE).
