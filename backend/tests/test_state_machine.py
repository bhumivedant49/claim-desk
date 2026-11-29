import pytest
from app.errors import AppException
from app.state_machine import validate_transition


def test_valid_transitions():
    # SUBMITTED -> APPROVED
    validate_transition("SUBMITTED", "APPROVED")
    # SUBMITTED -> REJECTED
    validate_transition("SUBMITTED", "REJECTED")
    # APPROVED -> PAID
    validate_transition("APPROVED", "PAID")


def test_invalid_transitions():
    # REJECTED -> APPROVED
    with pytest.raises(AppException) as exc_info:
        validate_transition("REJECTED", "APPROVED")
    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "INVALID_STATUS_CHANGE"

    # PAID -> APPROVED
    with pytest.raises(AppException) as exc_info:
        validate_transition("PAID", "APPROVED")
    assert exc_info.value.status_code == 409

    # Double approve: APPROVED -> APPROVED
    with pytest.raises(AppException) as exc_info:
        validate_transition("APPROVED", "APPROVED")
    assert exc_info.value.status_code == 409

    # SUBMITTED -> PAID (cannot skip approval)
    with pytest.raises(AppException) as exc_info:
        validate_transition("SUBMITTED", "PAID")
    assert exc_info.value.status_code == 409
