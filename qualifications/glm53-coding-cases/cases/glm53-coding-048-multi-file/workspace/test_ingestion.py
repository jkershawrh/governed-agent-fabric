import inspect

import pytest

from events import Event
from pipeline import Pipeline


def test_parse_rejects_three_field_lines():
    with pytest.raises(ValueError):
        Event.parse("deploy|sha9f2|1699000000")


def test_pipeline_parse_goes_through_event_parse():
    source = inspect.getsource(Pipeline.process)
    assert "Event.parse" in source


def test_parse_reads_the_four_field_format():
    event = Event.parse("deploy|ada|sha9f2|1699000000")
    assert event.type == "deploy"
    assert event.actor == "ada"
    assert event.payload == "sha9f2"
    assert event.timestamp == "1699000000"


def test_as_dict_includes_actor():
    event = Event("deploy", "ada", "sha9f2", "1699000000")
    assert event.as_dict() == {
        "type": "deploy",
        "actor": "ada",
        "payload": "sha9f2",
        "timestamp": "1699000000",
    }


def test_line_round_trip():
    event = Event("login", "grace", "ok", "1699000001")
    assert Event.parse(event.to_line()) == event


def test_pipeline_processes_four_field_lines():
    pipeline = Pipeline()
    pipeline.process(["deploy|ada|sha9f2|1699000000", "login|grace|ok|1699000001"])
    assert pipeline.counts_by_type() == {"deploy": 1, "login": 1}


def test_pipeline_lists_actors():
    pipeline = Pipeline()
    pipeline.process(["deploy|ada|sha9f2|1699000000", "deploy|grace|sha1aa|1699000002"])
    assert pipeline.actors() == ["ada", "grace"]
