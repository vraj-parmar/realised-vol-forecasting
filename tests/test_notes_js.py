"""Checks of site/notes.js, the in-browser renderer for the learning notes.

Run under Node; skipped when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")


def _node(script: str) -> dict:
    prelude = f"const N = require({json.dumps(str(ROOT / 'site' / 'notes.js'))});\n"
    out = subprocess.run(
        [NODE, "-e", prelude + script],
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    return json.loads(out.stdout)


def test_inline_maths_code_and_emphasis():
    r = _node(
        "console.log(JSON.stringify({h: N.render("
        '"Variance $\\\\sigma^2$, code `a$b$`, **bold\\nacross** and _it_.")}))'
    )
    h = r["h"]
    assert h.count("<math") == 1 and "<msup><mi>σ</mi><mn>2</mn></msup>" in h
    assert "<code>a$b$</code>" in h
    assert "<strong>bold\nacross</strong>" in h and "<em>it</em>" in h


def test_display_maths_fractions_and_sums():
    r = _node(
        "console.log(JSON.stringify({h: N.render("
        '"$$\\n\\\\text{RV}_t = \\\\sum_{i=1}^{M} r_{t,i}^2 + \\\\frac{1}{2}\\n$$")}))'
    )
    h = r["h"]
    assert '<div class="math"><math' in h and 'display="block"' in h
    assert "<munderover><mo>∑</mo>" in h and "<mfrac>" in h
    assert "<mtext>RV</mtext>" in h


def test_unknown_command_is_flagged():
    r = _node(
        'N.tex("\\\\nosuchthing x", false);'
        "console.log(JSON.stringify({e: N.texErrors}))"
    )
    assert r["e"] == ["nosuchthing"]


def test_tables_lists_and_folded_answers():
    md = (
        "| a | b |\\n|---|---:|\\n| 1 | $x$ |\\n\\n"
        "- one\\n  - nested\\n- two\\n\\n"
        "1. first\\n2. second\\n\\n"
        "**Q1.** Why?\\n\\n<details><summary>Answer</summary>\\n\\n"
        "Because **logs** add.\\n\\n</details>\\n"
    )
    r = _node(
        f'const md = "{md}";'
        "console.log(JSON.stringify({h: N.render(md), q: N.questions(md)}))"
    )
    h = r["h"]
    assert "<table>" in h and 'style="text-align:right"' in h
    assert "<ul><li>one<ul><li>nested</li></ul></li><li>two</li></ul>" in h
    assert "<ol><li>first</li><li>second</li></ol>" in h
    assert "<details><summary>Answer</summary><p>Because <strong>logs</strong>" in h
    assert len(r["q"]) == 1 and r["q"][0]["q"] == "Why?"


def test_links_can_be_rewritten():
    r = _node(
        'const o = {link: h => h.endsWith("03-garch.md") ? h : "../docs/" + h};'
        'console.log(JSON.stringify({h: N.render("[a](03-garch.md) [b](x.md)", o)}))'
    )
    assert 'href="03-garch.md"' in r["h"] and 'href="../docs/x.md"' in r["h"]


def test_every_note_renders_cleanly():
    """No unknown LaTeX, no leftover $ or ** and every question is found."""
    r = _node(
        f"""
        const fs = require("fs"), dir = {json.dumps(str(ROOT / "docs" / "learning"))};
        const out = {{}};
        for (const f of fs.readdirSync(dir).filter(f => /\\.md$/.test(f))) {{
          if (f === "README.md") continue;
          const md = fs.readFileSync(dir + "/" + f, "utf8");
          const html = N.render(md);
          const text = html.replace(/<math[\\s\\S]*?<\\/math>/g, "")
                           .replace(/<code>[\\s\\S]*?<\\/code>/g, "");
          out[f] = {{
            dollars: (text.match(/\\$/g) || []).length,
            stars: (text.match(/\\*\\*/g) || []).length,
            questions: N.questions(md).length,
            marked: (md.match(/\\*\\*Q\\d+\\.\\*\\*/g) || []).length,
          }};
        }}
        console.log(JSON.stringify({{notes: out, errors: N.texErrors}}));
        """
    )
    assert r["errors"] == []
    assert len(r["notes"]) == 13
    for name, n in r["notes"].items():
        assert n["dollars"] == 0, name
        assert n["stars"] == 0, name
        assert n["questions"] == n["marked"] > 0, name
