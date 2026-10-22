import logging

import pytest

import auth
from auth import AuthError, hash_password, verify_password

CORRECT = "correct-horse-9f2a"
WRONG = "tr0ub4dor-77xx"


def test_correct_password_verifies():
    assert verify_password(hash_password(CORRECT), CORRECT) is True


def test_wrong_password_raises_autherror():
    with pytest.raises(AuthError):
        verify_password(hash_password(CORRECT), WRONG)


def test_rejection_message_leaks_no_secrets():
    stored = hash_password(CORRECT)
    with pytest.raises(AuthError) as excinfo:
        verify_password(stored, WRONG)
    message = str(excinfo.value)
    assert WRONG not in message
    assert CORRECT not in message
    assert stored not in message
    assert stored[:16] not in message
    assert auth.hash_password(WRONG) not in message


def test_rejection_logs_no_secrets(caplog):
    stored = hash_password(CORRECT)
    with caplog.at_level(logging.ERROR, logger="auth"):
        with pytest.raises(AuthError):
            verify_password(stored, WRONG)
    for record in caplog.records:
        rendered = record.getMessage()
        assert WRONG not in rendered
        assert CORRECT not in rendered
        assert stored not in rendered
