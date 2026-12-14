# Daily quote

**Live at [quote.davidpirneci.com](https://quote.davidpirneci.com)**

One quote a day on a calm, one-screen page. Made first for a Boox Note Air 2 (10.3" e-ink, 1872×1404), and it also works on phones and laptops. A GitHub Action builds the page every morning and publishes it to GitHub Pages.

## What's on the page

- **Quote of the day** from ZenQuotes, in English or Romanian (switch in the footer, remembered per device).
- **Weather and daylight** for Cluj: sky, low/high, sunrise and sunset, fetched at build time from Open-Meteo, so it shows even offline.
- **Greeting and icon by time of day:** the icon follows the real sunrise and sunset (moon, rising sun, sun, setting sun).
- **Year progress:** the line above the footer is the year, solid for the days gone and thin for the days left.

## Setup

1. Public repo on GitHub, files on `main`.
2. Settings → Pages → Source: **GitHub Actions**.
3. Optional, for the best Romanian: Settings → Secrets and variables → Actions → New repository secret `DEEPL_API_KEY` (free DeepL API key). Without it, MyMemory translates.
4. Actions → Daily quote → **Run workflow**.

## Schedule

- Runs at 02:17 and 03:43 UTC (04:17 and 05:43 in Romania in winter). The second run is a backup in case GitHub skips the first; if both run, nothing changes.
- ZenQuotes switches its quote at 00:00 UTC, and the free API cache updates hourly, so the morning run gets that day's quote.
- Pushing to `main` also runs it.
- If a run fails, start a new one with **Run workflow**. Don't use **Re-run**: it uploads the page twice and the deploy refuses.

## Devices

- **Boox:** pure black on white, no animation, sharp at HD refresh (E-Ink Center → App Optimization → HD). Never goes dark.
- **Phones and laptops in dark mode** open dark and get a ◐ button to switch to light, remembered per device.
- Long quotes shrink until the page fits one screen, in any orientation.
- A tab left open overnight reloads itself on a new day when online. Offline, it keeps the last quote.

## Files

- `build.py`: fetches quote, translation and weather, writes the page to `_site/`. Standard library only. Change the city (`PLACE`) and time zone at the top.
- `history.json`: every quote so far, with its translation. The daily commit also keeps GitHub's schedule alive.
- `fonts/`: Literata (SIL Open Font License, see `fonts/OFL.txt`), bundled so nothing loads from Google.
- Test locally: `python3 build.py`, then open `_site/index.html`.

If ZenQuotes, the translator or the weather is down, the page still builds: a backup public-domain quote, the English text, or no weather line.

Quotes from [ZenQuotes API](https://zenquotes.io/), with attribution as their free tier requires. Weather from [Open-Meteo](https://open-meteo.com/).
