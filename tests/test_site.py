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


def test_every_note_card_has_a_rendered_note():
    from realised_vol import site

    cards = re.findall(r'\["([a-z0-9-]+\.md)", "', TEMPLATE)
    assert sorted(cards) == sorted(name for name, _ in site.NOTE_FILES)
    assert "openNote(" in TEMPLATE


def test_render_note_turns_maths_into_mathml():
    from realised_vol.site import render_note

    html = render_note(
        "Variance $\\sigma^2$ and code `a$b$`.\n\n$$\nRV = \\sum r_i^2\n$$\n"
    )
    assert html.count("<math") == 2
    assert '<div class="math"><math' in html
    assert "<code>a$b$</code>" in html
    assert "$" not in html.replace("<code>a$b$</code>", "")


def test_render_note_keeps_answers_folded_and_rendered():
    from realised_vol.site import render_note

    html = render_note(
        "**Q1.** Why?\n\n<details><summary>Answer</summary>\n\n"
        "Because **logs** add, $a + b$.\n\n</details>\n"
    )
    assert "<details" in html and "<summary>Answer</summary>" in html
    assert "<strong>logs</strong>" in html and "<math" in html


def test_render_note_links():
    from realised_vol.site import render_note

    html = render_note("[a](03-garch.md) [b](../decision-log.md) [c](https://x.org)")
    assert 'href="03-garch.md"' in html
    assert 'href="../docs/learning/../decision-log.md"' in html
    assert 'href="https://x.org"' in html


def test_all_notes_render_without_leftover_maths():
    from realised_vol import site

    for name, html in site.notes_section().items():
        text = re.sub(r"<math.*?</math>|<code>.*?</code>", "", html, flags=re.S)
        assert "$" not in text, name
        assert "merror" not in html, name
        assert "MATHX" not in html, name
