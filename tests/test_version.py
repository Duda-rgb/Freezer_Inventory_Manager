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


def test_changelog_starts_with_current_release_version():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    first_heading = re.search(r"^## (.+)$", changelog, re.MULTILINE)
    assert first_heading is not None
    assert first_heading.group(1).strip() == VERSION



def test_premium_call_api_uses_relative_path():
    panel = (ROOT / "custom_components/fagyaszto/www/fagyaszto-panel.js").read_text(encoding="utf-8")
    assert 'this.hass.callApi("GET", "fagyaszto_premium/license")' in panel
    assert 'callApi("GET", "/api/fagyaszto_premium/' not in panel

def test_readme_latest_release_matches_current_version():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"Latest release: {VERSION}." in readme
    assert f"Legfrissebb kiadás: {VERSION}" in readme


def test_premium_startup_failure_is_retried():
    panel = (ROOT / "custom_components/fagyaszto/www/fagyaszto-panel.js").read_text(encoding="utf-8")
    assert "this.premiumUnavailable = true" not in panel
    assert "this.premiumRetryTimer" in panel
    assert "this.premiumAttached = true" in panel
    assert "attach(this, entitlement)" in panel
