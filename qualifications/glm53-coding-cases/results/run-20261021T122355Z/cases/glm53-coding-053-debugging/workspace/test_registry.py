from registry import Registry


def test_register_without_tags_starts_empty():
    registry = Registry()
    registry.register("billing-v2")
    assert registry.tags("billing-v2") == []


def test_register_with_tags():
    registry = Registry()
    registry.register("billing-v2", ["finance", "staged"])
    assert registry.tags("billing-v2") == ["finance", "staged"]


def test_tags_do_not_leak_between_registrations():
    registry = Registry()
    registry.register("billing-v2")
    registry.add_tag("billing-v2", "finance")
    registry.register("search-v3")
    assert registry.tags("search-v3") == []
    assert registry.tags("billing-v2") == ["finance"]


def test_add_tag_appends():
    registry = Registry()
    registry.register("billing-v2", ["finance"])
    assert registry.add_tag("billing-v2", "staged") == ["finance", "staged"]


def test_registry_copies_the_callers_list():
    registry = Registry()
    caller_tags = ["finance"]
    registry.register("billing-v2", caller_tags)
    caller_tags.append("mutated-after-register")
    assert registry.tags("billing-v2") == ["finance"]


def test_returned_tags_are_a_copy():
    registry = Registry()
    registry.register("billing-v2", ["finance"])
    seen = registry.tags("billing-v2")
    seen.append("mutated-after-read")
    assert registry.tags("billing-v2") == ["finance"]
