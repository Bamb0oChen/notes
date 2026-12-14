"""Six public presets exclude deletions and unpublished pages."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from xml.etree import ElementTree as ET


spec = importlib.util.spec_from_file_location(
    "rss_presets", Path(__file__).parents[1] / "hooks/rss_presets.py"
)
presets = importlib.util.module_from_spec(spec)
spec.loader.exec_module(presets)


def test_presets_keep_only_published_additions_and_modifications(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "feed_rss_updated.xml").write_text(
        "<rss><channel><title>Notes</title><description>Notes</description>"
        "<pubDate>old</pubDate></channel></rss>", encoding="utf-8"
    )
    config = SimpleNamespace(
        site_dir=str(site), config_file_path=str(tmp_path / "mkdocs.yml"),
        docs_dir=str(tmp_path / "docs"), site_url="https://example.test/notes/"
    )
    page = SimpleNamespace(url="essays/example/", title="Example",
                           content='<p><img src="cover.jpg"></p>')
    changes = [
        {"path": path, "status": status, "date": "2026-12-14T00:00:00+00:00"}
        for path, status in (
            ("杂谈文章/example.md", "add"),
            ("杂谈文章/deleted.md", "delete"),
            ("计算机科学/unpublished.md", "modify"),
        )
    ]
    with patch.object(presets, "_pages", {"杂谈文章/example.md": page}), patch.object(
        presets, "recent_changes", return_value=changes
    ):
        presets.on_post_build(config)
    catalog = json.loads((site / "rss/presets.json").read_text(encoding="utf-8"))
    assert len(catalog) == 6
    for preset in catalog:
        feed = ET.parse(site / "rss/feeds" / presets.preset_name(
            preset["folder"], preset["status"]))
        items = feed.findall("./channel/item")
        assert len(items) == (0 if preset["status"] == "modify" else 1)
        if items:
            assert items[0].findtext("title") == "Example"
            assert "https://example.test/notes/essays/example/cover.jpg" in items[0].findtext("description")
