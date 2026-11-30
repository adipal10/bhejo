# BUILD 2036 — Prototype submission form (copy-paste)

**Module closes:** 30 Nov 2026, 11:59 PM IST. Upload the **PDF** (`Bhejo_Build2036_Deck.pdf`, 464 KB).

---

### Challenges *(dropdown)*
Select **The Rise of New India** (Frontier 06). If the dropdown is worded differently, pick the New-India / MSME / Bharat option.

---

### Prototype Brief *(≤1024 chars)*
Bhejo is the operating layer for India's 100M+ WhatsApp/Instagram social-commerce sellers. Today they take orders in DMs, arrange delivery by calling random couriers, and track COD cash on paper. Bhejo turns a spoken, pasted, or screenshotted order into a priced, booked, tracked delivery — and keeps a COD ledger of the cash each courier still owes the seller. Flow: (1) capture by voice (browser Web Speech API), paste, or photo; (2) an AI agent extracts customer, items, COD, pincode and address from messy Hindi-English — an LLM when a key is set, an offline regex parser otherwise, so it never breaks on stage; (3) compare 5 couriers cheapest-first with COD rules and a platform fee; (4) book + track; (5) reconcile COD in a ledger (in-transit / collected-owed / settled). Frontier 06 — MSME digitization for Bharat's smallest merchants, starting in Tier-2/3 India.

---

### Tech stack *(≤1024 chars)*
Backend: Python 3, Flask, SQLite (standard library), server-rendered Jinja. AI extraction (ai_extract.py): pluggable LLM — Anthropic Claude / Google Gemini / OpenAI-compatible (xAI Grok) — called via Python stdlib urllib (zero extra deps), with automatic fallback to a rule-based regex parser (parser.py) so the app runs fully offline. Voice: browser Web Speech API (client-side, free). Vision: LLM image understanding turns an order screenshot into a structured order (when a key is set). Rate engine (couriers.py): one adapter per courier (Porter, Pidge, Shadowfax, Borzo, Dunzo) — swap the simulated get_quote() for a real courier API with no other change. Frontend: vanilla CSS, mobile-first, no JS framework. Only external dependency: Flask. Run: pip install -r requirements.txt; python app.py (port 5059).

---

### GitHub Public Repository Link *(required)*
`https://github.com/adipal10/bhejo`  ← this becomes live once you push (see `GIT_PUSH.md`).

### Demo Video Link *(required)*
A ready-made narrated explainer is at **`Bhejo_demo_explainer.mp4`** (~95s, voiceover + captions over the real app). Upload it to YouTube (Unlisted is fine) or Drive ("anyone with link"), paste the URL here. Or record your own screen demo using `VIDEO_SCRIPT.md` for a stronger, live walkthrough.

### Deployed Link *(optional)*
`https://bhejo-gxi9.onrender.com` — live on Render. Note: the Free plan sleeps after ~15 min idle, so open it a minute before judging to warm it up.

### Upload Solution Deck/PPT *(required, PDF ≤5MB)*
`C:\Users\ADITYA\Desktop\viet\bhejo\Bhejo_Build2036_Deck.pdf`

---

## Before you submit
- [ ] Deck slide 1: confirm **Team name** and **Team leader name** (currently "Bhejo" / "Aditya" — edit if needed; the .pptx is `Bhejo_Build2036_Deck.pptx`).
- [ ] Push the GitHub repo public (`GIT_PUSH.md`).
- [ ] Record + upload the demo video; paste the link.
- [ ] Upload the PDF.
- [ ] Submit before 11:59 PM IST.
