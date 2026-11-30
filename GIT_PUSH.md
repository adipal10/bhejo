# Push Bhejo to a public GitHub repo

The repo is already initialized and committed locally. `gh` is logged in as **adipal10**.
One command creates the public repo and pushes it:

```powershell
cd C:\Users\ADITYA\Desktop\viet\bhejo
gh repo create adipal10/bhejo --public --source=. --remote=origin --push
```

That gives you the submission link: **https://github.com/adipal10/bhejo**

### If the name `bhejo` is taken
```powershell
gh repo create adipal10/bhejo-build2036 --public --source=. --remote=origin --push
```
→ link becomes `https://github.com/adipal10/bhejo-build2036` (use that in the form).

### Manual alternative (if `gh repo create` errors)
```powershell
cd C:\Users\ADITYA\Desktop\viet\bhejo
git branch -M main
git remote add origin https://github.com/adipal10/bhejo.git   # create the empty repo on github.com first
git push -u origin main
```

### Notes
- `bhejo.db` and `__pycache__` are gitignored (runtime only).
- The deck PDF/PPTX and app screenshots ARE included — fine for a submission repo.
- If you'd rather keep your API keys private, they're never in the repo (read from env at runtime).
