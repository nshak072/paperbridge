"""Run against a temporary configuration, fake HTTP responses and local fixtures."""

import importlib
import json
import logging
import shutil
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from file_utils import atomic_writer
from metadata import match_paper

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(tmp_path, monkeypatch):
    def reject_network(*args, **kwargs):
        pytest.fail("Unexpected HTTP request")

    monkeypatch.setattr(requests.sessions.Session, "request", reject_network)
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    monkeypatch.syspath_prepend(str(tmp_path))
    shutil.copyfile(ROOT / "config.py", tmp_path / "config.py")
    db = tmp_path / "fake.sqlite"
    db.touch()
    (tmp_path / "config.json").write_text(
        json.dumps(
            {
                "zotero_database": str(db),
                "literature_directory": str(tmp_path),
                "collection_mappings": {"TEST": str(tmp_path)},
                "unpaywall_email": "test@example.com",
            }
        )
    )
    names = ("config", "logger", "rename", "downloader", "zotero_api", "sync")
    old = {name: sys.modules.pop(name, None) for name in names}
    monkeypatch.delitem(logging.Logger.manager.loggerDict, "PaperBridge", raising=False)
    try:
        yield importlib.import_module("zotero_api")
    finally:
        for handler in logging.getLogger("PaperBridge").handlers:
            handler.close()
        for name in names:
            sys.modules.pop(name, None)
            if old[name] is not None:
                sys.modules[name] = old[name]


def paper():
    return {
        "key": "TEST",
        "meta": {"numChildren": 0},
        "data": {
            "itemType": "journalArticle",
            "title": "A study of fluid flow",
            "DOI": "10.48550/arXiv.2507.21244",
        },
    }


def test_interrupted_write(tmp_path):
    dest = tmp_path / "paper.pdf"
    with pytest.raises(OSError), atomic_writer(dest) as stream:
        stream.write(b"partial")
        raise OSError("disk full")
    assert not list(tmp_path.iterdir())


def test_collision_during_write(tmp_path):
    dest = tmp_path / "paper.pdf"
    with pytest.raises(FileExistsError), atomic_writer(dest) as stream:
        stream.write(b"second")
        dest.write_bytes(b"first")
    assert dest.read_bytes() == b"first"
    assert list(tmp_path.iterdir()) == [dest]


def test_matching():
    item = paper()["data"]
    text = "A STUDY of fluid\nflow"
    assert match_paper(text, {1: item}) == item
    assert match_paper(text, {1: item, 2: item}) is None


def test_sync_preview_and_repeat(app, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "get_collection_items", lambda key: [paper()])
    fetch = Mock(return_value=b"%PDF-test")
    monkeypatch.setattr(app, "fetch_pdf", fetch)
    app.sync_collection("TEST", tmp_path)
    fetch.assert_not_called()
    assert not list(tmp_path.glob("*.pdf"))
    for _ in range(2):
        app.sync_collection("TEST", tmp_path, dry_run=False)
    fetch.assert_called_once_with("https://arxiv.org/pdf/2507.21244")
    assert [p.read_bytes() for p in tmp_path.glob("*.pdf")] == [b"%PDF-test"]


def test_multiple_attachments(app, tmp_path, monkeypatch):
    item = paper()
    item["meta"]["numChildren"] = 2
    children = []
    for key in ("FIRST", "SECOND"):
        folder = tmp_path / "storage" / key
        folder.mkdir(parents=True)
        (folder / "a.pdf").write_bytes(key.encode())
        children.append(
            {
                "key": key,
                "data": {
                    "filename": "a.pdf",
                    "itemType": "attachment",
                    "contentType": "application/pdf",
                },
            }
        )
    monkeypatch.setattr(app, "get_collection_items", lambda key: [item])
    monkeypatch.setattr(app, "get_item_children", lambda key: children)
    for _ in range(2):
        app.sync_collection("TEST", tmp_path, dry_run=False)
        assert sorted(p.read_bytes() for p in tmp_path.glob("*.pdf")) == [
            b"FIRST",
            b"SECOND",
        ]


def test_retry_clock(app, monkeypatch):
    clock = Mock(return_value=0)
    monkeypatch.setattr(app.time, "monotonic", clock)
    for delay in [60, 120, 240, 480, 960, 1920, 3600, 3600]:
        app.record_failure("doi")
        assert not app.can_retry("doi")
        clock.return_value += delay
        assert app.can_retry("doi")
    app.record_failure("doi", retry_after=7200)
    assert app.failed_downloads["doi"]["retry_at"] == clock.return_value + 7200


def test_unavailable_cache(app, tmp_path, monkeypatch):
    item = paper()
    item["data"]["DOI"] = "10.1234/test"
    lookup = Mock(return_value=None)
    monkeypatch.setattr(app, "get_unpaywall_pdf_url", lookup)
    for _ in range(2):
        app.download_missing_pdf(item, tmp_path, dry_run=False)
    lookup.assert_called_once()
    assert not list(tmp_path.glob("*.pdf"))


def test_reconnect(app, monkeypatch):
    sync = importlib.import_module("sync")
    cycle = Mock(side_effect=[requests.ConnectionError(), None])
    monkeypatch.setattr(sync, "sync_collection", cycle)
    monkeypatch.setattr(
        sync.time, "sleep", Mock(side_effect=[None, KeyboardInterrupt()])
    )
    sync.run_sync()
    assert cycle.call_count == 2


@pytest.mark.parametrize(
    "location,expected",
    [
        (None, None),
        ({"url_for_pdf": "https://example.org/a.pdf"}, "https://example.org/a.pdf"),
    ],
)
def test_unpaywall(app, monkeypatch, location, expected):
    downloader = importlib.import_module("downloader")
    response = Mock()
    response.json.return_value = {"best_oa_location": location}
    monkeypatch.setattr(requests, "get", Mock(return_value=response))
    assert downloader.get_unpaywall_pdf_url("10.1234/test") == expected
    response.raise_for_status.assert_called_once()


def test_html_rejected(app, monkeypatch):
    downloader = importlib.import_module("downloader")
    monkeypatch.setattr(downloader.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(
        requests, "get", Mock(return_value=Mock(content=b"<html>error</html>"))
    )
    with pytest.raises(ValueError):
        downloader.fetch_pdf("https://example.org/a.pdf")


def test_log_rotation(app, tmp_path):
    module = importlib.import_module("logger")
    assert module.log_file.is_relative_to(tmp_path)
    assert module.file_handler.backupCount == 5
    module.file_handler.maxBytes = 100
    for i in range(12):
        module.logger.info("Rotation test %d", i)
    assert len(list(module.log_directory.glob("paperbridge.log*"))) == 6
    assert "Rotation test 11" in module.log_file.read_text()


def test_polling_default(app):
    assert sys.modules["config"].sync_interval == 10


def test_pdf_spacing(app, monkeypatch):
    downloader = importlib.import_module("downloader")
    clock = Mock(return_value=100)
    sleep = Mock()
    monkeypatch.setattr(downloader.time, "monotonic", clock)
    monkeypatch.setattr(downloader.time, "sleep", sleep)
    monkeypatch.setattr(requests, "get", Mock(return_value=Mock(content=b"%PDF-test")))
    downloader.fetch_pdf("https://example.org/one")
    sleep.assert_not_called()
    clock.return_value = 101
    downloader.fetch_pdf("https://example.org/two")
    sleep.assert_called_once_with(2)
    clock.return_value = 200
    downloader.fetch_pdf("https://example.org/three")
    assert sleep.call_count == 1
