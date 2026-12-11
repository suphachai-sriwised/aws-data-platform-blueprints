"""Country-aware SMS/OTP sender routing, scope validation, and retry fallback."""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Callable, Collection

_E164_RE = re.compile(r"^\+[1-9]\d{6,14}\Z")
_SENDER_ID_RE = re.compile(r"^[A-Za-z0-9]{1,11}\Z")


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
    if not isinstance(default_sender, str) or not _SENDER_ID_RE.fullmatch(default_sender):
        raise ValueError(f"Invalid default_sender: {default_sender!r}")
    if not isinstance(phone_e164, str):
        raise ValidationError422("phone_number must be a valid E.164 string (e.g. +66812345678).")
    cleaned = phone_e164.strip()
    if not _E164_RE.fullmatch(cleaned):
        raise ValidationError422("phone_number must be a valid E.164 string (e.g. +66812345678).")
    for prefix, sender in sorted(COUNTRY_SENDER_MAP.items(), key=lambda kv: len(kv[0]), reverse=True):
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
    caller_scopes: Collection[str],
    send_fn: Callable[[str, str | None], bool],
    required_scope: str = "otp:send",
) -> OtpDispatchResult:
    """Validate scopes & phone number, then send OTP with sender-rejection fallback."""
    if isinstance(caller_scopes, (str, bytes)):
        raise TypeError("caller_scopes must be a collection of scope strings, not a bare string.")
    if required_scope not in caller_scopes:
        raise ForbiddenScopeError(f"Missing required scope: '{required_scope}'")
    if not isinstance(phone_number, str) or not phone_number.strip():
        raise ValidationError422("Missing phone_number for SMS OTP dispatch.")

    cleaned = phone_number.strip()
    sender = resolve_sender_id(cleaned)
    if send_fn(cleaned, sender):
        return OtpDispatchResult(status_code=200, used_sender_id=sender, retried_without_sender=False)

    # Carrier rejected custom sender ID -> retry once with default carrier pool (sender=None)
    if sender is not None and send_fn(cleaned, None):
        return OtpDispatchResult(status_code=200, used_sender_id=None, retried_without_sender=True)

    return OtpDispatchResult(status_code=502, used_sender_id=sender, retried_without_sender=False)
