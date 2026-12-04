# Morning Byte - my daily tech digest

Every morning at 6:00 AM IST this:

1. reads TechCrunch, The Verge, Ars Technica, Hacker News, MIT Technology Review,
   OpenAI, Google AI, Google DeepMind, Inc42 and YourStory, plus remote tech jobs from Remote OK
2. keeps only the last ~30 hours and merges the same story from different sites
3. has Claude pick what matters and write short, straight-to-the-point summaries
4. publishes one reading page and sends a notification to your phone

No server is needed. GitHub Actions does the work and GitHub Pages hosts the page, both free.

```
backend/sources.py        <- the list of sites (edit to add/remove)
backend/build_digest.py   <- fetch -> dedupe -> summarise -> save JSON
frontend/                 <- React (Vite) reading page
frontend/public/data/     <- one JSON per day (last 30 days kept)
.github/workflows/        <- the 6 AM schedule
```

## One-time setup (about 15 minutes)

0. **Move the schedule file into place** (from inside this folder):
   ```bash
   mkdir -p .github/workflows && mv daily-digest.yml .github/workflows/
   ```
1. **Put it on GitHub.** Make a new repository (private is fine if you have GitHub Pro,
   otherwise public, since Pages on a free account needs a public repo), then from this folder:
   ```bash
   git init && git add . && git commit -m "Morning Byte"
   git branch -M main
   git remote add origin https://github.com/<you>/tech-digest.git
   git push -u origin main
   ```
2. **Turn on Pages.** Repo → Settings → Pages → Source: **GitHub Actions**.
3. **Add your AI key.** Get a key at console.anthropic.com, then go to Repo → Settings →
   Secrets and variables → Actions → New secret, named `ANTHROPIC_API_KEY`.
   One digest a day with the Haiku model costs a few cents a day at most.
   *Without a key it still works, but you get headlines and snippets instead of summaries.*
4. **Phone notifications.** Install the free **ntfy** app (iOS/Android) and subscribe to a
   topic name nobody would guess, e.g. `ayush-digest-7k2p9`. Add that same name as a secret
   called `NTFY_TOPIC`.
5. **Test it now.** Go to the Actions tab → Daily tech digest → Run workflow. In 2-3 minutes
   your phone pings and the page is live at `https://<you>.github.io/tech-digest/`.

## Run it on your laptop

```bash
pip install -r backend/requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...     # optional
python backend/build_digest.py          # writes frontend/public/data/

cd frontend && npm install && npm run dev   # open the link it prints
```

## Tweaks

- **Different time:** change the `cron` line in `.github/workflows/daily-digest.yml`
  (it's in UTC, so IST minus 5:30).
- **More or fewer sources:** edit `backend/sources.py`. If a site breaks, it's skipped and
  the rest still run.
- **What counts as important:** edit `PROMPT` in `backend/build_digest.py`.
