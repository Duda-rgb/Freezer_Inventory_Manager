"""Keep the project version in sync across release metadata and frontend assets."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def test_release_version_is_consistent():
    manifest = json.loads((ROOT / "custom_components/fagyaszto/manifest.json").read_text(encoding="utf-8"))
    constants = (ROOT / "custom_components/fagyaszto/const.py").read_text(encoding="utf-8")
    panel = (ROOT / "custom_components/fagyaszto/www/fagyaszto-panel.js").read_text(encoding="utf-8")
    assert re.search(rf'^PANEL_VERSION = "{re.escape(VERSION)}"$', constants, re.MULTILINE)
    assert manifest["version"] == VERSION
    assert f'v={VERSION}' in panel
