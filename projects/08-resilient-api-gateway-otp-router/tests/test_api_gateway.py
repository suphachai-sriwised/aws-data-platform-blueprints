"""Unit tests for the Resilient API Gateway & OTP Router blueprint."""

import unittest

from api_gateway.otp_router import (
    ForbiddenScopeError,
    ValidationError422,
    dispatch_otp_with_fallback,
    resolve_sender_id,
)


class TestApiGatewayOtpRouter(unittest.TestCase):
    def test_country_sender_resolution(self) -> None:
        self.assertEqual(resolve_sender_id("+66812345678"), "ACMEAPP")
        self.assertIsNone(resolve_sender_id("+14155550100"))

    def test_missing_phone_raises_422_and_missing_scope_raises_forbidden(self) -> None:
        with self.assertRaises(ValidationError422):
            dispatch_otp_with_fallback(None, {"otp:send"}, lambda p, s: True)
        with self.assertRaises(ForbiddenScopeError):
            dispatch_otp_with_fallback("+66812345678", {"profile:read"}, lambda p, s: True)

    def test_retries_without_sender_when_carrier_rejects_alpha_sender(self) -> None:
        attempts: list[str | None] = []

        def fake_provider(phone: str, sender: str | None) -> bool:
            attempts.append(sender)
            return sender is None  # reject custom sender, accept fallback

        res = dispatch_otp_with_fallback("+66812345678", {"otp:send"}, fake_provider)
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.retried_without_sender)
        self.assertEqual(attempts, ["ACMEAPP", None])

    def test_strict_e164_normalized_phone_string_scopes_and_default_sender(self) -> None:
        for bad_phone in ("+0123456789", "+66-812-345678", "+66abc12345", "+123456", "+1234567890123456", "+66 812345678"):
            with self.assertRaises(ValidationError422):
                resolve_sender_id(bad_phone)

        with self.assertRaises(ValueError):
            resolve_sender_id("+447700900123", default_sender="BAD SENDER!")

        with self.assertRaises(TypeError):
            dispatch_otp_with_fallback("+66812345678", "otp:send", lambda p, s: True)

        received_phones: list[str] = []

        def capture_phone(phone: str, sender: str | None) -> bool:
            received_phones.append(phone)
            return True

        res = dispatch_otp_with_fallback("  +66812345678  ", {"otp:send"}, capture_phone)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(received_phones, ["+66812345678"])


if __name__ == "__main__":
    unittest.main()
