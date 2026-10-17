import inspect

from messages import format_critical, format_warning


def test_critical_body_has_uppercase_header():
    body = format_critical("disk full", "worker-7 at 98%")
    assert body.splitlines()[0] == "[CRITICAL] DISK FULL"
    assert "worker-7 at 98%" in body


def test_warning_body_has_uppercase_header():
    body = format_warning("slow query", "took 4.2s")
    assert body.splitlines()[0] == "[WARNING] SLOW QUERY"
    assert "took 4.2s" in body


def test_bodies_end_with_a_single_newline():
    assert format_critical("t", "d").endswith("\n")
    assert not format_critical("t", "d").endswith("\n\n")


def test_body_assembly_is_defined_once():
    # The header/lines/join assembly is duplicated across the two
    # formatters; extract one shared body builder that both call.
    source = inspect.getsource(__import__("messages"))
    occurrences = source.count('"\\n".join(lines) + "\\n"')
    assert occurrences == 1, f"assembly appears {occurrences} times; extract one builder"
