# Bhejo — BUILD 2036 submission pack

**Frontier:** 06 · The Rise of New India (MSME digitization)
**Tagline:** *The operating layer for Bharat's WhatsApp-native sellers — speak or snap an order, get it priced, booked, and reconciled.*

---

## One-paragraph pitch (paste into the portal)
India has 100M+ social-commerce sellers — home bakers, boutique and thrift sellers, D2C micro-brands — who run their entire business inside WhatsApp and Instagram DMs. Every order is copied by hand, every delivery is arranged by calling random couriers, and the COD cash owed back is tracked on paper. **Bhejo** turns a spoken or forwarded order into a priced, booked, tracked delivery and keeps a running ledger of COD cash owed to the seller. You **speak the order** (or paste the DM, or snap a screenshot); an AI agent reads out the customer, items, COD and address; Bhejo compares five couriers and books the cheapest; and the COD Ledger shows exactly how much cash each courier still owes you. It starts with the smallest merchants in Tier-2/3 India and scales nationally.

## The problem (real, adoptable)
- Orders arrive as messy WhatsApp text or voice notes, often in Hindi-English. Sellers re-type them into courier apps — slow and error-prone.
- Sellers overpay because they can't compare hyperlocal courier rates in the moment.
- COD reconciliation is manual: which courier collected which cash, and what's still owed, lives in a notebook. This is the real financial pain.

## The solution / how it works
1. **Capture** — 🎤 speak the order, 📋 paste the DM, or 📸 upload a screenshot.
2. **AI reads it out** — extracts {name, phone, items, COD, pincode, address} from code-switched Hinglish. (LLM when a key is set; a built-in offline parser otherwise — so it always works.)
3. **Compare & book** — five couriers quoted cheapest-first, COD constraints respected, platform fee baked in (the revenue model).
4. **Track & reconcile** — order lifecycle + a COD Ledger: in-transit vs collected-owed-to-you vs settled.

## What makes it AI-enabled / the differentiator
- **Voice- and vision-native order capture** for the un-digitised micro-merchant — the agent turns natural speech or a screenshot into a structured, booked shipment. Most logistics aggregators assume clean typed input; Bhejo meets the seller where they actually work (WhatsApp, in Hinglish).
- **COD reconciliation ledger** — the seller's real pain and the product's wedge; no consumer-courier app solves cash-owed tracking for the seller.

## Why it fits Frontier 06
It's MSME digitization aimed squarely at Bharat's smallest merchants, the kind of fast-rising regional-hub commerce the frontier names — a practical, working tool, not a concept.

## Business / investability (for the TiE audience)
- **First customer:** individual Instagram/WhatsApp sellers doing 10–100 orders/month.
- **Revenue:** a small platform markup on every booked shipment (already in the quote engine) + future COD float/settlement services.
- **Market:** tens of millions of social-commerce sellers; social commerce is a multi-billion-dollar India segment growing fast.
- **Moat over time:** the COD ledger + seller relationship + order history become switching costs; courier rates become a negotiated advantage at scale.
- **Expansion:** multi-seller SaaS → WhatsApp Business API intake → automated COD settlement → working-capital advances against the ledger.

## Tech stack
Flask + SQLite (stdlib), server-rendered Jinja, vanilla CSS, mobile-first. Voice via the browser Web Speech API (free, client-side). AI extraction via `ai_extract.py` — Claude / Gemini / OpenAI-compatible (xAI Grok), dependency-free (stdlib `urllib`), with an offline regex fallback.

## Honesty / what's simulated (say this in the demo — judges respect it)
- Courier **prices/ETAs are realistic but simulated**; each courier is an adapter in `couriers.py` — swap `get_quote()` for the real Porter/Borzo/Shadowfax/Pidge API and nothing else changes.
- Distance is entered manually (wire Google Distance Matrix / Ola Maps next).
- Status advances via a button (replace with courier webhooks).
- Photo capture needs an AI key; voice + paste work offline.

## Run it
```powershell
cd bhejo
pip install -r requirements.txt
python seed.py        # optional demo orders
python app.py         # http://127.0.0.1:5059
# optional live AI:  $env:ANTHROPIC_API_KEY = "sk-ant-..."  (then python app.py)
```

## Pre-submit checklist
- [ ] Register on Hack2skill + confirm team-size and required artifacts in the portal.
- [ ] Record the 2–3 min demo video (see `VIDEO_SCRIPT.md`).
- [ ] (Optional) set an AI key and re-run so the badge shows "AI on · Claude" and the Hinglish/photo demo is crisp.
- [ ] Submit before 11:59pm, 30 Nov 2026.
