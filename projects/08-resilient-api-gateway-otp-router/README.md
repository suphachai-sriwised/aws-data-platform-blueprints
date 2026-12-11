# 08 · Resilient API Gateway & Multi-Country Notification Router

A clean-room backend/integration blueprint demonstrating a **resilient API Gateway handler** for **multi-country SMS/OTP delivery**, **OAuth2 scope enforcement**, **rejected-sender automatic fallback**, and **strict HTTP 422 validation**.

## Key Patterns Demonstrated

1. **Country-Aware Sender ID Routing** — Resolves compliant alphanumeric sender IDs per destination country prefix (`+66`, `+65`, `+1`, etc.) and automatically retries without a custom sender ID if an upstream carrier rejects it.
2. **Strict Request Validation (HTTP 422)** — Returns structured 422 responses instead of unhandled exceptions when required fields (such as `phone_number`) are missing.
3. **OAuth2 Scope Guard** — Enforces required token scopes before dispatching downstream service calls.

## Run Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
