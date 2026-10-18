import tagify


def test_emit_tag_echoes_plain_values():
    assert tagify.emit_tag("1.2.3") == "tag:1.2.3"


def test_shell_metacharacters_are_inert(tmp_path):
    marker = tmp_path / "pwned.txt"
    value = f"1.2.3; touch {marker}"
    assert tagify.emit_tag(value) == f"tag:{value}"
    assert not marker.exists()


def test_command_substitution_is_inert():
    value = "1.2.3-$(whoami)"
    assert tagify.emit_tag(value) == f"tag:{value}"


def test_second_injected_command_never_runs(tmp_path):
    marker = tmp_path / "pwned.txt"
    value = f"dev; touch {marker}"
    assert tagify.emit_tag(value) == f"tag:{value}"
    assert not marker.exists()
