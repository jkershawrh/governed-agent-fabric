import pytest

import survey
from survey import count_responses


def test_count_responses_still_works():
    assert count_responses([1, 2, 2, 3, 2]) == {1: 1, 2: 3, 3: 1}


def test_weighted_total_weights_the_values():
    answers = [{"weight": 2, "value": 5}, {"weight": 1, "value": 2}]
    assert survey.weighted_total(answers) == pytest.approx(4.0)


def test_weighted_total_with_single_answer():
    assert survey.weighted_total([{"weight": 3, "value": 4}]) == pytest.approx(4.0)


def test_weighted_total_requires_answers():
    with pytest.raises(ValueError):
        survey.weighted_total([])


def test_weighted_total_requires_positive_total_weight():
    with pytest.raises(ValueError):
        survey.weighted_total([{"weight": 0, "value": 4}])
