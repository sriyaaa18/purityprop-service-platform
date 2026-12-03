"""Every on-screen text key used in the app must exist in texts.py.

Run:  python -m pytest -v
"""

import re
from pathlib import Path

from core.booking import STATUSES
from core.db import CATEGORIES
from texts import TEXT, cat, status, t

ROOT = Path(__file__).resolve().parent.parent


def used_keys():
    """All literal keys passed to t("...") anywhere in the app code."""
    keys = set()
    for path in [ROOT / "app.py", ROOT / "ui_common.py", *(ROOT / "pages").glob("*.py")]:
        keys |= set(re.findall(r"""\bt\(\s*["']([a-z_]+\.[A-Za-z_ /0-9]+)["']""", path.read_text(encoding="utf-8")))
    return keys


def test_every_used_key_is_defined():
    missing = used_keys() - set(TEXT)
    assert not missing, f"Keys used in pages but missing from texts.TEXT: {sorted(missing)}"


def test_no_empty_text():
    assert all(v.strip() for v in TEXT.values())


def test_all_categories_and_statuses_have_labels():
    for c in CATEGORIES:
        assert f"cat.{c}" in TEXT
    for s in STATUSES:
        assert f"status.{s}" in TEXT and f"status_msg.{s}" in TEXT


def test_t_fills_placeholders_and_shows_unknown_keys():
    assert t("find.count", n=3) == "**3** professional(s) found"
    assert t("no.such.key") == "no.such.key"
    assert cat("Broker") == "Broker" and status("Confirmed") == "Confirmed"
