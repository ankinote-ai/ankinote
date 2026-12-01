"""Markdown in STEM card fields, written to Anki as HTML."""

import pytest

from ankinote.collections.stem.markup import escape_math, render, render_lines


def test_plain_text_stays_as_written():
    assert render("Entropy?") == "Entropy?"
    assert render('What does "p-value" mean?') == 'What does "p-value" mean?'
    assert render("") == ""


def test_one_paragraph_has_no_wrapper_but_two_do():
    assert render("**Duration** is a weighted time.") == (
        "<strong>Duration</strong> is a weighted time."
    )
    assert render("First.\n\nSecond.") == "<p>First.</p>\n<p>Second.</p>"


def test_a_single_newline_is_a_line_break_not_a_space():
    assert render("Line one.\nLine two.") == "Line one.<br>\nLine two."


@pytest.mark.parametrize(
    "math",
    [
        r"\(a_1 * b_2 * c\)",
        r"\(D^* = D/(1+y)\)",
        r"\[\sum_{t=1}^{n} t \cdot w_t\]",
        r"\(\{x \mid x > 0\}\)",
    ],
)
def test_formulas_pass_through_untouched(math):
    assert render(f"See {math} here.") == f"See {escape_math(math)} here."


def test_less_than_in_a_formula_is_escaped_for_html():
    assert render(r"If \(x<y\) then") == r"If \(x&lt;y\) then"


def test_table_cells_keep_formulas_with_bars():
    html = render("| Name | Value |\n|---|---|\n| norm | \\(|x_1|\\) |\n| ratio | 3 |")
    assert "<table>" in html
    assert "<td>\\(|x_1|\\)</td>" in html
    assert html.count("<tr>") == 3


def test_code_blocks_and_inline_code():
    html = render("Use `heapq`:\n\n```python\nheapq.heappush(h, x)\n```")
    assert "<code>heapq</code>" in html
    assert (
        '<pre><code class="language-python">heapq.heappush(h, x)\n</code></pre>' in html
    )


def test_lists():
    assert render("- one\n- two") == "<ul>\n<li>one</li>\n<li>two</li>\n</ul>"


def test_images_and_raw_html_are_not_rendered():
    html = render("![plot](http://example.com/a.png) and <b>bold</b>")
    assert "<img" not in html
    assert "<b>" not in html
    assert "&lt;b&gt;" in html


def test_dollar_amounts_are_text():
    assert render("It costs $100, not $200.") == "It costs $100, not $200."


def test_render_lines_makes_each_line_a_paragraph():
    assert render_lines("What decides it? The last move.\nSo? f(4) + f(3).") == (
        "<p>What decides it? The last move.</p>\n<p>So? f(4) + f(3).</p>"
    )


def test_render_lines_keeps_a_table_whole():
    html = render_lines("Compare them:\n| a | b |\n|---|---|\n| 1 | 2 |\nDone.")
    assert html.count("<table>") == 1
    assert html.startswith("<p>Compare them:</p>")
    assert html.endswith("<p>Done.</p>")
