# Bhejo — courier aggregation for social-commerce sellers

Instagram / WhatsApp sellers (home bakers, boutiques, thrift stores) get orders
in DMs and arrange same-city delivery manually via random couriers, then chase
the courier for the COD cash. **Bhejo** turns a pasted WhatsApp message into a
priced, booked, tracked delivery — and keeps a ledger of COD cash owed back.

This is the validation MVP: one seller, simulated courier rates, no real money.

## Run

```bash
pip install -r requirements.txt
python seed.py       # optional: demo orders
python app.py        # http://127.0.0.1:5059
```

## What works today

- **Capture an order by voice, paste, or photo** (`/orders/new`):
  - 🎤 **Speak it** — browser voice input (Web Speech API, free, client-side) turns
    a spoken/forwarded order into text. Works in Chrome/Edge.
  - 📋 **Paste the DM** — rule-based parser (`parser.py`) extracts name, phone,
    items, COD, pincode, address. No LLM, runs **offline** — demo never breaks.
  - 📸 **Snap a screenshot** — Instagram/WhatsApp order screenshot → vision model
    extracts the order (requires an AI key; see below).
- **AI extraction with one env var** (`ai_extract.py`): set `ANTHROPIC_API_KEY`
  (Claude), `GEMINI_API_KEY`, or an OpenAI-compatible key (xAI Grok) and the same
  capture flow uses an LLM that handles code-switched Hindi-English (Hinglish),
  typos, and free-form phrasing — and unlocks photo capture. **No key? It falls
  back to the offline regex parser automatically.** A badge shows which engine ran.

### Enable live AI (optional — the app works without it)
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."     # Claude (text + photo)
# or
$env:GEMINI_API_KEY = "..."               # Gemini (text + photo)
# or an OpenAI-compatible endpoint (xAI Grok):
$env:OPENAI_API_KEY = "xai-..."; $env:OPENAI_BASE_URL = "https://api.x.ai/v1"; $env:OPENAI_MODEL = "grok-2-latest"
python app.py
```
- **Rate comparison** across 5 couriers (`couriers.py`) — cheapest first,
  respects constraints (e.g. Borzo shown as no-COD in the sim).
- **Book** the chosen courier → tracking id + status timeline.
- **COD ledger** (`reconciliation.html`) — in-transit vs collected-owed-to-you
  vs settled. This is the seller's real pain and the product's wedge.
- **Platform fee** baked into every quote (`PLATFORM_MARKUP_PCT`) = the revenue model.

## What is simulated (swap for real before launch)

- Courier prices/ETAs are realistic **but not live**. Each courier is an adapter
  in `couriers.py`; replace `get_quote()` with the real Porter / Borzo (Wefast) /
  Shadowfax / Pidge / Dunzo API and nothing else changes.
- Distance is entered manually — wire Google Distance Matrix / Ola Maps to
  auto-fill from pickup+drop pincodes.
- Status advances via a button — replace with courier webhooks.

## Next build steps

1. Real courier API for **one** partner (Porter or Pidge have the friendliest onboarding).
2. Auto-distance from pincodes.
3. WhatsApp Business API intake (Meta approval) so orders flow in without pasting.
4. Multi-seller + login.
5. Automated COD reconciliation against courier settlement reports.

## Stack

Flask + SQLite (stdlib), server-rendered Jinja, vanilla CSS. Mobile-first.
