"""Domain errors imported by acceptance checks."""


class NotAvailable(Exception):
    """Item is blocked by a CONFIRMED stay or unexpired PENDING hold."""


class ApprovalRequired(Exception):
    """confirm / refund-on-cancel called without a named approved_by."""


class InvalidTransition(Exception):
    """Illegal booking state change (e.g. confirm after expiry)."""


class NotFound(Exception):
    """Unknown booking_id."""
