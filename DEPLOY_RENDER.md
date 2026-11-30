# Deploy Bhejo on Render (live URL for the submission)

The repo is already pushed and **Render-ready**: `render.yaml` (blueprint), `gunicorn` in
`requirements.txt`, binds to Render's `$PORT`, and seeds demo data on boot.
Repo: **https://github.com/adipal10/bhejo**

## Fastest path — Blueprint (one click once connected)
1. Go to **https://dashboard.render.com** and sign in (sign up with GitHub if new — Free, no card).
2. Click **New +** → **Blueprint**.
3. If asked, **Connect GitHub** → authorize **Render** for the **adipal10** account and give it access to the **bhejo** repo.
4. Pick repository **adipal10/bhejo**. Render reads `render.yaml` and shows a Free web service named **bhejo** → click **Apply** / **Deploy**.
5. Wait ~2–5 min for the first build + deploy. You get a URL like **https://bhejo.onrender.com** (or `bhejo-xxxx.onrender.com`).
6. Paste that URL into the form's **Deployed Link** field.

## If Blueprint hiccups — manual Web Service
**New +** → **Web Service** → connect **adipal10/bhejo** →
- Runtime: **Python 3**
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`
- Instance type: **Free** → **Create Web Service**

## Good to know
- **Free plan sleeps** after ~15 min idle; the first request then takes ~30–60s to wake. Open the URL a minute before you demo so it's warm.
- **Demo data auto-seeds** on boot, so the dashboard and COD ledger are never empty. The DB is ephemeral (resets on redeploy) — fine for a demo.
- **Photo capture** needs an AI key: in Render → your service → **Environment** → add `ANTHROPIC_API_KEY` (or `GEMINI_API_KEY`) → Save (redeploys). Voice + paste work without any key.
- **Voice input** uses the browser mic — works on the deployed HTTPS URL in Chrome/Edge (allow mic when prompted).

Once it's live, send me the URL and I'll open it to confirm it works end-to-end.
