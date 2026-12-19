# Portfolio AI Proxy (Cloudflare Worker)

Hardened, zero-cost proxy keeping `GEMINI_API_KEY` server-side so visitors can ask questions about the 7 case studies on the portfolio without entering their own key.

## Deploy (3 commands)

```bash
cd ai-worker
npx wrangler login
npx wrangler secret put GEMINI_API_KEY
npx wrangler deploy
```

Copy your deployed `https://portfolio-ai-proxy.<your-subdomain>.workers.dev` URL into `AI_ENDPOINT` in `docs/index.html`, and **pin `connect-src`** in the `<meta http-equiv="Content-Security-Policy">` tag to that exact Worker origin (replace `https://*.workers.dev`).

## Security Controls (Post Red-Team Audit)
- API key stored exclusively in Cloudflare Worker Secrets (`env.GEMINI_API_KEY`), sent via `x-goog-api-key` header with `redirect: "error"`.
- **Single-turn strict schema**: accepts only `{ question }` (or a 1-element `user` message), rejecting client-supplied `model`/`assistant` history to prevent multi-turn poisoning.
- **Streaming byte cap**: cancels incoming chunked bodies immediately past 4 KB (`413`).
- **Origin & CORS allowlist**: URL-parsed (`https:` only except `localhost`).
- **Rate limiting**: IPv6 `/64` prefix bucketing + bounded map eviction + fail-closed `env.RATE_LIMITER` binding hook + optional Cloudflare Turnstile (`env.TURNSTILE_SECRET_KEY`).
- **Prompt defense**: NFKC normalization, zero-width/bidi/C1 control stripping, iterative delimiter tag neutralization, explicit model allowlist (no `429` cost-amplifying fallback), `thinkingBudget: 0`, and HTML-tag stripping.
- **Operational guidance**: restrict `GEMINI_API_KEY` in Google AI Studio / GCP to the Generative Language API and set daily quota/billing caps.
