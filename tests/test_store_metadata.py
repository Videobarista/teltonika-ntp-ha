"""Tests for the metadata the HACS default store and the Marketplace read."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from custom_components.teltonika_ntp.const import DOMAIN

ROOT = Path(__file__).parents[1]
INTEGRATION = ROOT / "custom_components" / DOMAIN
REFERENCE = re.compile(r"\[%key:component::" + DOMAIN + r"::([a-z0-9_:]+)%\]")


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _lookup(strings: dict[str, Any], path: str) -> str:
    value: Any = strings
    for part in path.split("::"):
        value = value[part]
    if not isinstance(value, str) or REFERENCE.fullmatch(value):
        raise ValueError(f"{path} does not point to a literal text")
    return value


def _resolve(node: Any, strings: dict[str, Any]) -> Any:
    """Replace every [%key:component::<domain>::...%] reference by the text it points to."""
    if isinstance(node, dict):
        return {key: _resolve(value, strings) for key, value in node.items()}
    if isinstance(node, str) and (match := REFERENCE.fullmatch(node)):
        return _lookup(strings, match.group(1))
    return node


def _keys(node: Any, prefix: str = "") -> set[str]:
    if not isinstance(node, dict):
        return {prefix}
    return {key for name, value in node.items() for key in _keys(value, f"{prefix}.{name}")}


def test_english_translation_matches_strings() -> None:
    """translations/en.json is strings.json with its references filled in.

    Custom integrations load translations/en.json at runtime, which cannot hold
    references; strings.json uses them so hassfest reports no duplicate texts.
    """
    strings = _load(INTEGRATION / "strings.json")
    assert "[%key:" in json.dumps(strings)
    assert _resolve(strings, strings) == _load(INTEGRATION / "translations" / "en.json")


def test_dutch_translation_has_the_same_keys() -> None:
    """The Dutch translation is complete and holds no references."""
    english = _load(INTEGRATION / "translations" / "en.json")
    dutch = _load(INTEGRATION / "translations" / "nl.json")
    assert _keys(dutch) == _keys(english)
    assert "[%key:" not in json.dumps(dutch)


def test_manifest_store_metadata() -> None:
    """Category and connectivity are set for the Marketplace and the HACS action."""
    manifest = _load(INTEGRATION / "manifest.json")
    assert manifest["categories"] == ["computers_network.routers_network"]
    assert manifest["connectivity"] == ["network"]
    assert manifest["codeowners"] == ["@Videobarista"]
    for key in ("documentation", "issue_tracker", "version"):
        assert manifest[key]


def test_readme_marketplace_markers_are_balanced() -> None:
    """Every section left out of the Marketplace is closed again.

    A start marker without an end marker would hide the rest of the README.
    """
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    markers = re.findall(r"<!--\s*ha-marketplace:exclude-(start|end)\s*-->", readme)
    assert markers
    assert markers == ["start", "end"] * (len(markers) // 2)


def test_badges_stay_visible_in_the_marketplace() -> None:
    """Only the GitHub installation steps are hidden from the Marketplace.

    Status, quality, licence and release badges must stay outside every exclude
    block; the only image allowed inside one is the my.home-assistant.io button.
    """
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    excluded = re.findall(
        r"<!--\s*ha-marketplace:exclude-start\s*-->(.*?)<!--\s*ha-marketplace:exclude-end\s*-->",
        readme,
        flags=re.DOTALL,
    )
    images = [url for block in excluded for url in re.findall(r"!\[[^\]]*\]\(([^)\s]+)", block)]
    assert all(url.startswith("https://my.home-assistant.io/badges/") for url in images)

    visible = re.sub(
        r"<!--\s*ha-marketplace:exclude-start\s*-->.*?<!--\s*ha-marketplace:exclude-end\s*-->",
        "",
        readme,
        flags=re.DOTALL,
    )
    assert "actions/workflows/tests.yml/badge.svg" in visible
    assert "img.shields.io/github/v/release/" in visible


def test_readme_asks_for_a_star() -> None:
    """The star request sits right under the title, outside any exclude block."""
    lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    assert lines[0].startswith("# ")
    assert lines[2].startswith("⭐ **Using or liking this integration? Give it a star on [GitHub]")
    assert "(https://github.com/Videobarista/teltonika-ntp-ha)" in lines[2]


def test_brand_folder_holds_only_images() -> None:
    """The brand folder only holds the image files Home Assistant uses."""
    allowed = {
        f"{prefix}{name}{size}.png"
        for prefix in ("", "dark_")
        for name in ("icon", "logo")
        for size in ("", "@2x")
    }
    files = {path.name for path in (INTEGRATION / "brand").iterdir()}
    assert {"icon.png", "icon@2x.png"} <= files <= allowed
