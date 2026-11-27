# Setup — how to publish this profile

1. **Put your photo** in `assets/photo.jpg` (square crop works best — 800×800 or larger).
   Then regenerate the cards:
   ```
   python3 generate.py
   ```
   (No third-party packages needed. If the photo is missing, cards render without it.)

2. **Create the special repo** on GitHub: a **public** repo named exactly `alirezamshk`.
   Add the profile photo as your GitHub avatar in Settings → Profile (optional but recommended).

3. **Push** from this folder:
   ```
   cd ~/alirezamshk-profile
   git init -b main
   git add -A
   git commit -m "feat: profile README with generated cards"
   git remote add origin git@github.com:alirezamshk/alirezamshk.git
   git push -u origin main
   ```

4. **Verify the Action**: repo → Actions → "Update profile stats" → run it manually
   (Run workflow). It fetches live stats via GraphQL and commits refreshed SVGs.
   `GITHUB_TOKEN` is used automatically — no secrets to configure.

## Editing content

Everything on the card lives in `config.json`: name, role, since year, focus,
stack, languages, colors. Edit → `python3 generate.py` → commit & push.
