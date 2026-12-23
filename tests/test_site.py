"""Static checks of the website template, so broken controls are caught early.

``SITE_TEMPLATE`` can point the checks at another copy of the template.
"""

import os
import re
from pathlib import Path

DEFAULT = Path(__file__).parents[1] / "site" / "template.html"
TEMPLATE = Path(os.environ.get("SITE_TEMPLATE", DEFAULT)).read_text()


def _groups() -> dict[str, list[str]]:
    """Each static data-group and the attribute text of its pill buttons."""
    out = {}
    for m in re.finditer(r'data-group="([a-z0-9-]+)"', TEMPLATE):
        block = TEMPLATE[m.end() : TEMPLATE.index("</div>", m.end())]
        out[m.group(1)] = re.findall(r'<button class="pill[^"]*"([^>]*)>', block)
    return out


def test_every_pill_carries_a_value():
    for group, buttons in _groups().items():
        assert buttons, f"group {group} has no pills"
        for b in buttons:
            assert "data-v=" in b, f"pill without data-v in group {group}: {b}"


def test_every_pill_group_is_wired_up():
    groups = set(_groups())
    wired = set(re.findall(r'pills\("([a-z0-9-]+)"', TEMPLATE))
    for line in re.findall(r"\[([^\]]+)\]\.forEach\(g => pills", TEMPLATE):
        wired |= set(re.findall(r'"([a-z0-9-]+)"', line))
    assert groups == wired, (
        f"not wired: {groups - wired}; no such group: {wired - groups}"
    )


def test_data_subpage_pills_point_at_existing_subpages():
    values = re.findall(r'data-v="(d-[a-z]+)"', TEMPLATE)
    assert len(values) == 6
    for v in values:
        assert re.search(rf'class="subview[^"]*" id="{v}"', TEMPLATE), v


def test_every_element_the_script_uses_exists():
    script = TEMPLATE[TEMPLATE.index("<script>") :]
    ids = set(re.findall(r'id="([^"$]+)"', TEMPLATE))
    used = set(re.findall(r'\$\("#([a-zA-Z0-9_-]+)"\)', script))
    assert used <= ids, f"missing ids: {used - ids}"


def test_every_learning_note_has_a_card():
    folder = Path(__file__).parents[1] / "docs" / "learning"
    notes = sorted(f.name for f in folder.glob("*.md") if f.name != "README.md")
    cards = re.findall(r'\["([a-z0-9-]+\.md)", "', TEMPLATE)
    assert sorted(cards) == notes
    assert "openNote(" in TEMPLATE


def test_the_site_does_not_copy_the_notes():
    """The notes live in docs/learning/ only; the page reads them when served."""
    from realised_vol import site

    source = Path(site.__file__).read_text()
    assert "docs/learning" not in source.split('"""', 2)[2]  # only the docstring
    assert "D.notes" not in TEMPLATE and "D.drill" not in TEMPLATE
    assert '<script src="notes.js"></script>' in TEMPLATE
    assert 'fetch("../docs/learning/"' in TEMPLATE
