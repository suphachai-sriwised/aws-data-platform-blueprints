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


if __name__ == "__main__":
    unittest.main()
