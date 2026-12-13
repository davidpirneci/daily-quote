# Daily quote (e-ink)

One quote a day, typeset for a Boox Note Air 2 (10.3", 1872×1404, 226 ppi). A GitHub Action pulls the quote from ZenQuotes every morning and publishes a static page to GitHub Pages.

## Setup

1. Create a new **public** repo on GitHub (for example `daily-quote`) and push these files to `main`.
2. Repo → **Settings → Pages → Source: GitHub Actions**.
3. Repo → **Actions** → "Daily quote" → **Run workflow** (the first run).
4. Open `https://<your-username>.github.io/daily-quote/` on the Boox.

## On the Boox

- **Home screen:** in the browser menu, use *Add to Home screen* / *Install app*. The page ships a manifest, so in browsers that support it, it opens fullscreen with no address bar.
- **Refresh mode:** E-Ink Center / App Optimization → set the browser to **HD** mode. Text is sharpest there and there's nothing animated to slow it down.
- **Ghosting:** if the old page shows through after load, do one manual full refresh (or set the browser's full-refresh interval to 1).
- Leave the tab open if you like: when you come back on a new day with Wi-Fi on, it reloads itself to today's quote. Offline, it stays on the last quote instead of showing an error.

## Romanian

- Tap **Română / English** in the footer. The choice is remembered on the device. `?lang=ro` in the URL also sets it.
- Greeting, date, footer and the quote are translated. The quote goes through MyMemory (free, no account). For better Romanian, add a free DeepL API key: repo → Settings → Secrets and variables → Actions → New repository secret, named `DEEPL_API_KEY`. DeepL is then used first, with MyMemory as backup.

## What's tuned for e-ink

- Pure black on white only (greys dither on e-ink), no lines thinner than 3 device pixels, no animation.
- Literata, designed for e-reading, at weight 500 (crisper than 400 on e-ink). Bundled with the page, so no Google Fonts.
- Sizes scale with the screen. Long quotes shrink until the whole page fits on one screen, with no scrolling, in landscape (in the cover), portrait, and with or without the browser toolbar.
- Curly quotes and apostrophes, real dashes, and no single word stranded on the last line.

## Notes

- Runs daily at 03:00 UTC (05:00 Romania in winter). GitHub can delay scheduled runs by a few minutes to an hour.
- `history.json` keeps every quote. The daily commit also counts as repo activity, so GitHub doesn't pause the schedule after 60 days.
- If ZenQuotes is down, it uses a small built-in list of public-domain quotes.
- Change the time zone at the top of `build.py`.
- Test locally: `python3 build.py`, then open `_site/index.html`.

Quotes from [ZenQuotes API](https://zenquotes.io/), with attribution as their free tier requires. Font: Literata (SIL Open Font License, see `fonts/OFL.txt`).

