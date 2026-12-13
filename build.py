#!/usr/bin/env python3
"""Daily quote page, tuned for a Boox Note Air 2 (10.3" e-ink, 1872x1404, 226 ppi).

Pulls today's quote from ZenQuotes server-side, keeps a history, and writes
a static page to _site/. Standard library only.
"""
import html
import json
import re
import shutil
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Bucharest")
API = "https://zenquotes.io/api/today"
ROOT = Path(__file__).parent
OUT = ROOT / "_site"
HISTORY = ROOT / "history.json"

# Used only if the API is down. Public-domain translations.
FALLBACK = [
    ("No longer talk at all about the kind of man that a good man ought to be, but be such.", "Marcus Aurelius"),
    ("The best way of avenging thyself is not to become like the wrong doer.", "Marcus Aurelius"),
    ("We suffer more often in imagination than in reality.", "Seneca"),
    ("While we are postponing, life speeds by.", "Seneca"),
    ("Of things some are in our power, and others are not.", "Epictetus"),
    ("Our life is frittered away by detail. Simplify, simplify.", "Henry David Thoreau"),
    ("Trust thyself: every heart vibrates to that iron string.", "Ralph Waldo Emerson"),
    ("Lost time is never found again.", "Benjamin Franklin"),
    ("A journey of a thousand miles begins with a single step.", "Lao Tzu"),
]


def fetch_quote():
    req = urllib.request.Request(API, headers={"User-Agent": "daily-quote-eink/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    q, a = data[0]["q"].strip(), data[0]["a"].strip()
    # ZenQuotes returns its own message as a "quote" when rate limited
    if not q or a.lower() == "zenquotes.io":
        raise ValueError("no usable quote")
    return q, a


def typeset(t):
    """Typographic quotes and dashes, and no lonely last word."""
    t = re.sub(r"\s+", " ", t)
    t = t.replace("...", "\u2026").replace(" -- ", " \u2014 ").replace("--", "\u2014")
    t = re.sub(r'(^|[\s(\[\u2014-])"', "\\1\u201c", t).replace('"', "\u201d")
    t = re.sub(r"(^|[\s(\[\u2014-])'", "\\1\u2018", t).replace("'", "\u2019")
    head, _, last = t.rpartition(" ")
    return f"{head}\u00a0{last}" if head and len(last) < 12 else t


def size_class(text):
    n = len(text)
    return "xl" if n < 60 else "l" if n < 120 else "m" if n < 200 else "s" if n < 300 else "xs"


PAGE = Template("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light only">
<meta name="theme-color" content="#ffffff">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon-192.png">
<link rel="apple-touch-icon" href="icon-192.png">
<link rel="preload" href="fonts/literata-latin-500-normal.woff2" as="font" type="font/woff2" crossorigin>
<title>Daily quote</title>
<style>
@font-face{font-family:L;src:url(fonts/literata-latin-500-normal.woff2) format("woff2");font-weight:500;font-display:block}
@font-face{font-family:L;src:url(fonts/literata-latin-600-normal.woff2) format("woff2");font-weight:600;font-display:block}
@font-face{font-family:L;src:url(fonts/literata-latin-500-italic.woff2) format("woff2");font-weight:500;font-style:italic;font-display:block}
/* E-ink rules: pure #000 on #fff only (grey dithers), no hairlines, no motion. */
*{box-sizing:border-box;margin:0;min-width:0}
html{background:#fff;color:#000;-webkit-text-size-adjust:100%;-webkit-tap-highlight-color:transparent}
body{font-family:L,Georgia,serif;font-weight:500;height:100vh;height:100dvh;overflow:hidden;
  display:grid;grid-template-rows:auto minmax(0,1fr) auto;
  padding:max(3.6vmin,env(safe-area-inset-top)) 6vmin max(3vmin,env(safe-area-inset-bottom));
  font-kerning:normal;font-variant-ligatures:common-ligatures;text-rendering:optimizeLegibility}
header,footer{display:flex;justify-content:space-between;align-items:center;gap:3vmin;white-space:nowrap}
header{font-weight:600;font-size:max(15px,2.6vmin);padding-bottom:1.8vmin;border-bottom:max(3px,.5vmin) solid #000}
.hi{display:flex;align-items:center;gap:1.4vmin}
.hi svg{width:1.5em;height:1.5em;flex:none}
footer{font-size:max(13px,1.9vmin);padding-top:1.5vmin;border-top:max(3px,.5vmin) solid #000}
footer a{color:#000;text-decoration-thickness:max(1.5px,.18vmin);text-underline-offset:.2em}
main{display:flex;flex-direction:column;justify-content:center;width:min(100%,80vw);margin:0 auto;padding:2.5vmin 0;overflow:hidden}
.mark{font-weight:600;font-size:17vmin;line-height:1;height:.55em;margin-left:-.06em;overflow:hidden}
blockquote{font-size:var(--fs);line-height:1.24;letter-spacing:-.01em;text-wrap:pretty;hyphens:manual;overflow-wrap:break-word}
.xl{--fs:10vmin}.l{--fs:7.8vmin}.m{--fs:6.2vmin}.s{--fs:5vmin}.xs{--fs:4.1vmin}
.by{margin-top:.9em;font-style:italic;font-size:max(17px,3.6vmin);display:flex;align-items:center;gap:.6em}
.by::before{content:"";width:1.7em;border-top:max(3px,.45vmin) solid #000}
@media (orientation:portrait){main{width:100%}.mark{font-size:20vmin}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
</head>
<body class="$size" data-date="$iso">
<header>
<span class="hi"><svg viewBox="0 0 24 24" fill="none" stroke="#000" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M2 18h20M6 18a6 6 0 0 1 12 0M12 5v3M4.2 10.2l2 2M19.8 10.2l-2 2M2.5 21.5h19"/></svg><span id="hi">Good morning</span></span>
<span>$date</span>
</header>
<main>
<div class="mark" aria-hidden="true">&ldquo;</div>
<blockquote id="q">$quote</blockquote>
<p class="by">$author</p>
</main>
<footer><span>Day $doy &middot; $left</span><span>$source</span></footer>
<script>
{
  const b = document.body, q = document.getElementById('q');
  const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  // Greeting by local time
  const h = new Date().getHours();
  document.getElementById('hi').textContent = h < 5 ? 'Good night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  // Shrink the quote until everything fits on one screen (no scrolling on e-ink)
  const fit = () => {
    q.style.fontSize = '';
    let fs = parseFloat(getComputedStyle(q).fontSize), min = Math.min(innerWidth, innerHeight) * 0.03;
    while (document.documentElement.scrollHeight > innerHeight + 1 && fs > min) { fs *= 0.94; q.style.fontSize = fs + 'px'; }
    const m = document.querySelector('main');
    while (m.scrollHeight > m.clientHeight + 1 && fs > min) { fs *= 0.94; q.style.fontSize = fs + 'px'; }
  };
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(fit);
  addEventListener('resize', fit);
  // A tab left open overnight shows yesterday: reload once when it comes back, if online
  const fresh = () => {
    if (b.dataset.date === today() || !navigator.onLine) return;
    try { if (sessionStorage.getItem('reloaded') === today()) return; sessionStorage.setItem('reloaded', today()); } catch (e) {}
    location.replace(location.pathname + '?d=' + today());
  };
  fresh();
  document.addEventListener('visibilitychange', () => { if (!document.hidden) fresh(); });
  addEventListener('online', fresh);
}
</script>
</body>
</html>
""")

MANIFEST = {
    "name": "Daily quote",
    "short_name": "Quote",
    "start_url": "./",
    "scope": "./",
    "display": "fullscreen",
    "orientation": "any",
    "background_color": "#ffffff",
    "theme_color": "#ffffff",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
    ],
}


def main():
    now = datetime.now(TZ)
    today = now.date()
    doy = now.timetuple().tm_yday
    left = (date(today.year, 12, 31) - today).days

    try:
        quote, author = fetch_quote()
        source = 'Quote via <a href="https://zenquotes.io/">ZenQuotes API</a>'
    except Exception as e:  # network, JSON, rate limit
        print(f"API failed ({e}), using fallback", file=sys.stderr)
        quote, author = FALLBACK[doy % len(FALLBACK)]
        source = "Offline quote"

    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    history = [h for h in history if h.get("date") != today.isoformat()]
    history.append({"date": today.isoformat(), "quote": quote, "author": author})
    HISTORY.write_text(json.dumps(history, indent=1, ensure_ascii=False) + "\n")

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "fonts", OUT / "fonts")
    for icon in ROOT.glob("icon-*.png"):
        shutil.copy(icon, OUT / icon.name)
    (OUT / "manifest.webmanifest").write_text(json.dumps(MANIFEST, indent=1))
    (OUT / "history.json").write_text(HISTORY.read_text(), encoding="utf-8")
    (OUT / "index.html").write_text(PAGE.substitute(
        size=size_class(quote),
        iso=today.isoformat(),
        date=f"{now:%A}, {now.day} {now:%B}",
        doy=doy,
        left="last day of the year" if left == 0 else f"{left} day{'s' if left != 1 else ''} left this year",
        quote=html.escape(typeset(quote), quote=False),
        author=html.escape(author, quote=False),
        source=source,
    ), encoding="utf-8")
    print(f"{today}: {quote} — {author}")


if __name__ == "__main__":
    main()
