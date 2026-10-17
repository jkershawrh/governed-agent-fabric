import inspect

from clamps import clamp, rescale


def test_clamp_constrains_both_ends():
    assert clamp(5, 0, 10) == 5
    assert clamp(-3, 0, 10) == 0
    assert clamp(13, 0, 10) == 10


def test_rescale_maps_midpoint():
    assert rescale(5, 0, 10, 100, 200) == 150


def test_rescale_clamps_out_of_range_values():
    assert rescale(-5, 0, 10, 100, 200) == 100
    assert rescale(20, 0, 10, 100, 200) == 200


def test_rescale_of_degenerate_source_range_is_target_low():
    assert rescale(7, 5, 5, 100, 200) == 100


def test_clamping_logic_is_defined_once():
    # The bound-constraint branches are duplicated in clamp and rescale;
    # rescale must reuse the clamp helper instead of repeating them.
    rescale_source = inspect.getsource(rescale)
    assert "clamp(" in rescale_source, "rescale must call the clamp helper"
    module_source = inspect.getsource(__import__("clamps"))
    assert "if scaled < target_low:" not in module_source, (
        "duplicated bound branches must be removed"
    )
