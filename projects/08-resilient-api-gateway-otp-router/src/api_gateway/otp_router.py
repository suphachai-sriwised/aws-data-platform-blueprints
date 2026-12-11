"""Country-aware SMS/OTP sender routing, scope validation, and retry fallback."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


class ValidationError422(ValueError):
    """Structured HTTP 422 validation error."""


class ForbiddenScopeError(PermissionError):
    """Raised when caller token lacks required OAuth2 scopes."""


COUNTRY_SENDER_MAP: dict[str, str | None] = {
    "+66": "ACMEAPP",
    "+65": "ACMESG",
    "+1": None,  # US/CA carriers require toll-free/10DLC rather than alpha sender IDs
}


def resolve_sender_id(phone_e164: str, default_sender: str = "ACMEAPP") -> str | None:
    """Resolve the compliant sender ID for an E.164 phone number."""
    cleaned = phone_e164.strip()
    if not cleaned.startswith("+") or len(cleaned) < 8:
        raise ValidationError422("phone_number must be a valid E.164 string (e.g. +66812345678).")
    for prefix, sender in COUNTRY_SENDER_MAP.items():
        if cleaned.startswith(prefix):
            return sender
    return default_sender


@dataclass(frozen=True)
class OtpDispatchResult:
    status_code: int
    used_sender_id: str | None
    retried_without_sender: bool


def dispatch_otp_with_fallback(
    phone_number: str | None,
    caller_scopes: set[str],
    send_fn: Callable[[str, str | None], bool],
    required_scope: str = "otp:send",
) -> OtpDispatchResult:
    """Validate scopes & phone number, then send OTP with sender-rejection fallback."""
    if required_scope not in caller_scopes:
        raise ForbiddenScopeError(f"Missing required scope: '{required_scope}'")
    if not phone_number or not phone_number.strip():
        raise ValidationError422("Missing phone_number for SMS OTP dispatch.")

    sender = resolve_sender_id(phone_number)
    if send_fn(phone_number, sender):
        return OtpDispatchResult(status_code=200, used_sender_id=sender, retried_without_sender=False)

    # Carrier rejected custom sender ID -> retry once with default carrier pool (sender=None)
    if sender is not None and send_fn(phone_number, None):
        return OtpDispatchResult(status_code=200, used_sender_id=None, retried_without_sender=True)

    return OtpDispatchResult(status_code=502, used_sender_id=sender, retried_without_sender=False)
