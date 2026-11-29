from app.errors import AppException

VALID_TRANSITIONS = {
    "SUBMITTED": ["APPROVED", "REJECTED"],
    "APPROVED": ["PAID"],
    "REJECTED": [],
    "PAID": [],
}


def validate_transition(current_status: str, target_status: str) -> None:
    """Validate that the state machine allows transition from `current_status` to `target_status`.

    Raises 409 INVALID_STATUS_CHANGE on disallowed transitions.
    """
    allowed_targets = VALID_TRANSITIONS.get(current_status, [])
    if target_status not in allowed_targets:
        raise AppException(
            status_code=409,
            code="INVALID_STATUS_CHANGE",
            message=f"Cannot transition claim status from '{current_status}' to '{target_status}'.",
            details={
                "current_status": current_status,
                "target_status": target_status,
                "allowed_transitions": allowed_targets,
            },
        )
