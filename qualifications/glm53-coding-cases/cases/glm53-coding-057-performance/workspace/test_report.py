import time

from report import HEADER, render


def test_render_small_reports():
    assert render(["a", "b"]) == "nightly digest\na\nb"


def test_render_empty_lines():
    assert render([]) == HEADER


def test_render_preserves_line_content():
    lines = ["line one", "line two with spaces", ""]
    assert render(lines).split("\n") == [HEADER] + lines


def test_timing_large_report_fits_the_budget():
    lines = [f"entry-{i:07d} " + "x" * 40 for i in range(60000)]
    started = time.perf_counter()
    text = render(lines)
    elapsed = time.perf_counter() - started
    assert text.count("\n") == 60000
    assert elapsed < 0.75, (
        f"rendering 60k lines took {elapsed:.3f}s; exceeds time budget of 0.75s"
    )
