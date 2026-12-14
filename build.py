#!/usr/bin/env python3
"""Daily quote page, tuned for a Boox Note Air 2 (10.3" e-ink, 1872x1404, 226 ppi).

Pulls today's quote from ZenQuotes server-side, translates it to
Romanian (DeepL if DEEPL_API_KEY is set, else MyMemory), keeps a history, and writes a static
page to _site/. Standard library only.
"""

import html
import json
import os
import re
import shutil
import sys
import urllib.parse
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
UA = {"User-Agent": "daily-quote-eink/1.1"}

# Used only if the API is down. Public-domain translations: (en, ro, author_en, author_ro)
FALLBACK = [
    (
        "No longer talk at all about the kind of man that a good man ought to be, but be such.",
        "Nu mai vorbi deloc despre cum ar trebui să fie un om bun, ci fii unul.",
        "Marcus Aurelius",
        "Marcus Aurelius",
    ),
    (
        "The best way of avenging thyself is not to become like the wrong doer.",
        "Cea mai bună răzbunare este să nu devii asemenea celui care ți-a greșit.",
        "Marcus Aurelius",
        "Marcus Aurelius",
    ),
    (
        "We suffer more often in imagination than in reality.",
        "Suferim mai des în închipuire decât în realitate.",
        "Seneca",
        "Seneca",
    ),
    (
        "While we are postponing, life speeds by.",
        "Cât timp amânăm, viața trece în grabă.",
        "Seneca",
        "Seneca",
    ),
    (
        "Of things some are in our power, and others are not.",
        "Dintre lucruri, unele sunt în puterea noastră, altele nu.",
        "Epictetus",
        "Epictet",
    ),
    (
        "Our life is frittered away by detail. Simplify, simplify.",
        "Viața ne este risipită în mărunțișuri. Simplifică, simplifică.",
        "Henry David Thoreau",
        "Henry David Thoreau",
    ),
    (
        "Trust thyself: every heart vibrates to that iron string.",
        "Ai încredere în tine: fiecare inimă vibrează la acea coardă de fier.",
        "Ralph Waldo Emerson",
        "Ralph Waldo Emerson",
    ),
    (
        "Lost time is never found again.",
        "Timpul pierdut nu se mai găsește niciodată.",
        "Benjamin Franklin",
        "Benjamin Franklin",
    ),
    (
        "A journey of a thousand miles begins with a single step.",
        "O călătorie de o mie de mile începe cu un singur pas.",
        "Lao Tzu",
        "Lao Tse",
    ),
]

RO_DAYS = ["Luni", "Marți", "Miercuri", "Joi", "Vineri", "Sâmbătă", "Duminică"]
RO_MONTHS = [
    "ianuarie",
    "februarie",
    "martie",
    "aprilie",
    "mai",
    "iunie",
    "iulie",
    "august",
    "septembrie",
    "octombrie",
    "noiembrie",
    "decembrie",
]


def fetch_quote():
    req = urllib.request.Request(API, headers=UA)
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    q, a = data[0]["q"].strip(), data[0]["a"].strip()
    # ZenQuotes returns its own message as a "quote" when rate limited
    if not q or a.lower() == "zenquotes.io":
        raise ValueError("no usable quote")
    return q, a


def translate_deepl(text):
    key = os.environ.get("DEEPL_API_KEY", "").strip()
    if not key:
        return None
    host = "api-free.deepl.com" if key.endswith(":fx") else "api.deepl.com"
    body = json.dumps(
        {"text": [text], "source_lang": "EN", "target_lang": "RO"}
    ).encode()
    req = urllib.request.Request(
        f"https://{host}/v2/translate",
        data=body,
        headers={
            **UA,
            "Authorization": f"DeepL-Auth-Key {key}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["translations"][0]["text"].strip()


def translate_mymemory(text):
    """Free, no account needed (about 5000 characters a day)."""
    qs = urllib.parse.urlencode({"q": text, "langpair": "en|ro"})
    req = urllib.request.Request(
        f"https://api.mymemory.translated.net/get?{qs}", headers=UA
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.load(r)
    out = html.unescape(
        (data.get("responseData") or {}).get("translatedText") or ""
    ).strip()
    if (
        str(data.get("responseStatus")) != "200"
        or not out
        or "MYMEMORY WARNING" in out.upper()
    ):
        raise ValueError(f"bad response: {str(data)[:200]}")
    return out


def translate_ro(text):
    """EN -> RO. DeepL if DEEPL_API_KEY is set, else MyMemory. Returns (text, provider) or (None, None)."""
    for name, fn in (("DeepL", translate_deepl), ("MyMemory", translate_mymemory)):
        try:
            out = fn(text)
            if out:
                return out, name
        except Exception as e:
            print(f"{name} failed ({e})", file=sys.stderr)
    return None, None


def no_widow(t):
    head, _, last = t.rpartition(" ")
    return f"{head}\u00a0{last}" if head and len(last) < 12 else t


def typeset_en(t):
    t = re.sub(r"\s+", " ", t)
    t = t.replace("...", "\u2026").replace(" -- ", " \u2014 ").replace("--", "\u2014")
    t = re.sub(r'(^|[\s(\[\u2014-])"', "\\1\u201c", t).replace('"', "\u201d")
    t = re.sub(r"(^|[\s(\[\u2014-])'", "\\1\u2018", t).replace("'", "\u2019")
    return no_widow(t)


def typeset_ro(t):
    t = re.sub(r"\s+", " ", t)
    t = t.replace("...", "\u2026").replace(" -- ", " \u2013 ").replace("--", "\u2013")
    t = re.sub(r'"([^"]*)"', "\u201e\\1\u201d", t).replace("'", "\u2019")  # „...”
    t = t.replace("\u015f", "\u0219").replace(
        "\u0163", "\u021b"
    )  # cedilla -> comma-below
    t = t.replace("\u015e", "\u0218").replace("\u0162", "\u021a")
    return no_widow(t)


def size_class(text):
    n = len(text)
    return (
        "xl"
        if n < 60
        else "l"
        if n < 120
        else "m"
        if n < 200
        else "s"
        if n < 300
        else "xs"
    )


def days_left_ro(n):
    if n == 0:
        return "ultima zi a anului"
    if n == 1:
        return "mai e o zi din an"
    de = "de " if n % 100 >= 20 or n % 100 == 0 else ""
    return f"mai sunt {n} {de}zile din an"


# Weather and daylight for the header (Open-Meteo: free, no key, no tracking)
PLACE = (46.77, 23.59)  # Cluj-Napoca. Change to your own latitude, longitude
WMO = {
    0: ("Clear sky", "Senin"), 1: ("Mostly clear", "Predominant senin"), 2: ("Partly cloudy", "Parțial noros"),
    3: ("Overcast", "Înnorat"), 45: ("Fog", "Ceață"), 48: ("Freezing fog", "Ceață cu chiciură"),
    51: ("Light drizzle", "Burniță slabă"), 53: ("Drizzle", "Burniță"), 55: ("Heavy drizzle", "Burniță densă"),
    56: ("Freezing drizzle", "Burniță înghețată"), 57: ("Freezing drizzle", "Burniță înghețată"),
    61: ("Light rain", "Ploaie slabă"), 63: ("Rain", "Ploaie"), 65: ("Heavy rain", "Ploaie puternică"),
    66: ("Freezing rain", "Ploaie înghețată"), 67: ("Freezing rain", "Ploaie înghețată"),
    71: ("Light snow", "Ninsoare slabă"), 73: ("Snow", "Ninsoare"), 75: ("Heavy snow", "Ninsoare puternică"),
    77: ("Snow grains", "Ninsoare măruntă"), 80: ("Light showers", "Averse slabe"), 81: ("Showers", "Averse"),
    82: ("Heavy showers", "Averse puternice"), 85: ("Snow showers", "Averse de ninsoare"),
    86: ("Heavy snow showers", "Averse puternice de ninsoare"), 95: ("Thunderstorm", "Furtună"),
    96: ("Thunderstorm, hail", "Furtună cu grindină"), 99: ("Thunderstorm, hail", "Furtună cu grindină"),
}


def fetch_weather():
    """Today's forecast. Returns (line_en, line_ro, sunrise, sunset), or None if it fails."""
    qs = urllib.parse.urlencode({
        "latitude": PLACE[0], "longitude": PLACE[1], "timezone": "Europe/Bucharest", "forecast_days": 1,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset",
    })
    try:
        req = urllib.request.Request(f"https://api.open-meteo.com/v1/forecast?{qs}", headers=UA)
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)["daily"]
        sky_en, sky_ro = WMO.get(int(d["weather_code"][0]), ("", ""))
        deg = lambda t: f"{round(t)}°".replace("-", "−")
        lo, hi = deg(d["temperature_2m_min"][0]), deg(d["temperature_2m_max"][0])
        hm = lambda t: t[11:16].lstrip("0") if t[11] == "0" else t[11:16]
        rise, sset = hm(d["sunrise"][0]), hm(d["sunset"][0])
    except Exception as e:
        print(f"Weather failed ({e}), header without weather", file=sys.stderr)
        return None
    en = " · ".join(x for x in (sky_en, f"{lo} to {hi}", f"Sunrise {rise}", f"Sunset {sset}") if x)
    ro = " · ".join(x for x in (sky_ro, f"{lo} … {hi}", f"Răsărit {rise}", f"Apus {sset}") if x)
    return en, ro, rise, sset


LATIN = (
    "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,"
    "U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
)
LATIN_EXT = (
    "U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+1D00-1DBF,U+1E00-1E9F,"
    "U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C0,U+2113,U+2C60-2C7F,U+A720-A7FF"
)


def font_faces():
    out = []
    for sub, rng in (("latin", LATIN), ("latin-ext", LATIN_EXT)):
        for w, style in ((500, "normal"), (600, "normal"), (500, "italic")):
            out.append(
                f'@font-face{{font-family:L;src:url(fonts/literata-{sub}-{w}-{style}.woff2) format("woff2");'
                f"font-weight:{w};font-style:{style};font-display:block;unicode-range:{rng}}}"
            )
    return "\n".join(out)


PAGE = Template("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="#ffffff" id="tc">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="icon-192.png">
<link rel="apple-touch-icon" href="icon-192.png">
<link rel="preload" href="fonts/literata-latin-500-normal.woff2" as="font" type="font/woff2" crossorigin>
<title>Daily quote</title>
<script>
/* Language before first paint, so e-ink never redraws twice. ?lang=ro or ?lang=en sets it. */
var L = 'en';
try { var p = new URLSearchParams(location.search).get('lang'); if (p === 'ro' || p === 'en') localStorage.setItem('lang', p); L = localStorage.getItem('lang') || 'en'; } catch (e) {}
if (L === 'ro') { document.documentElement.classList.add('ro'); document.documentElement.lang = 'ro'; }
/* Dark only on devices whose system is dark, and only if not switched to light. Light devices (the Boox) never go dark. */
var T = null, SD = !!(window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
try { T = localStorage.getItem('theme'); } catch (e) {}
if (SD) { document.documentElement.classList.add('sysdark'); if (T !== 'light') document.documentElement.classList.add('dark'); }
</script>
<style>
$fonts
/* Boox first: pure black on white (grey dithers on e-ink), thick lines, no motion.
   Phones and laptops get a dark version only when the device asks for it. */
:root{--bg:#fff;--ink:#000;--line:max(2px,.45vmin)}
html.dark{--bg:#0e0e0e;--ink:#efede8;color-scheme:dark}
*{box-sizing:border-box;margin:0;min-width:0}
html{background:var(--bg);color:var(--ink);-webkit-text-size-adjust:100%;-webkit-tap-highlight-color:transparent}
html.ro .en,html:not(.ro) .ro{display:none!important}
body{font-family:L,Georgia,serif;font-weight:500;height:100vh;height:100dvh;overflow:hidden;
  display:grid;grid-template-rows:auto minmax(0,1fr) auto;
  padding:max(3.6vmin,14px,env(safe-area-inset-top)) max(6vmin,18px,env(safe-area-inset-right)) max(3vmin,12px,env(safe-area-inset-bottom)) max(6vmin,18px,env(safe-area-inset-left));
  font-kerning:normal;font-variant-ligatures:common-ligatures;text-rendering:optimizeLegibility}
header{font-weight:600;font-size:clamp(14px,2.6vmin,28px);padding-bottom:.7em;border-bottom:var(--line) solid var(--ink)}
.top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.4em 1.5em}
.wx{font-weight:500;font-size:.8em;margin-top:.45em;padding-left:2.05em}
.hi{display:flex;align-items:center;gap:.55em}
.hi svg{width:1.5em;height:1.5em;flex:none}
footer{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;gap:.75em 1.6em;
  font-size:clamp(12px,1.9vmin,19px)}
/* The year: solid for the days gone, thin for the days left */
.year{grid-column:1/-1;display:flex;align-items:center;height:max(7px,1.15vmin)}
.year i{height:100%;background:var(--ink);flex:none}
.year::after{content:"";flex:1;border-top:var(--line) solid var(--ink)}
.src{justify-self:end;text-align:end}
footer a{color:inherit;text-decoration-thickness:max(1.5px,.16vmin);text-underline-offset:.2em}
.btns{display:flex;align-items:center;gap:.6em}
#theme{display:none;align-items:center;justify-content:center;width:40px;height:40px;padding:0;color:var(--ink);background:var(--bg);
  border:max(2px,.3vmin) solid var(--ink);border-radius:99px;cursor:pointer}
html.sysdark #theme{display:inline-flex}
#theme svg{width:20px;height:20px}
#theme:focus-visible{outline:max(2px,.3vmin) solid var(--ink);outline-offset:3px}
#lang{font:600 1em/1 L,Georgia,serif;color:var(--ink);background:var(--bg);border:max(2px,.3vmin) solid var(--ink);
  border-radius:99px;padding:.65em 1.15em;min-height:40px;cursor:pointer}
#lang:active{background:var(--ink);color:var(--bg)}
#lang:focus-visible{outline:max(2px,.3vmin) solid var(--ink);outline-offset:3px}
main{display:flex;flex-direction:column;justify-content:center;width:fit-content;max-width:min(100%,84vw);margin:0 auto;padding:2.5vmin 0;overflow:hidden}
.mark{font-weight:600;font-size:13vmin;line-height:1;height:.55em;margin-left:-.06em;overflow:hidden}
blockquote{font-size:var(--fs);max-width:21em;line-height:1.24;letter-spacing:-.01em;text-wrap:pretty;hyphens:manual;overflow-wrap:break-word}
.xl{--fs:7.4vmin}.l{--fs:6.6vmin}.m{--fs:5.6vmin}.s{--fs:4.7vmin}.xs{--fs:4vmin}
.by{margin-top:.9em;font-style:italic;font-size:clamp(15px,3.4vmin,38px);display:flex;align-items:center;gap:.6em}
.by::before{content:"";width:1.7em;border-top:var(--line) solid var(--ink)}
@media (orientation:portrait){main{max-width:100%}.mark{font-size:15vmin}}
/* Phones: bigger quote, footer in two rows */
@media (max-width:600px){
  .xl{--fs:9.6vmin}.l{--fs:8.2vmin}.m{--fs:7vmin}.s{--fs:6vmin}.xs{--fs:5.2vmin}
  .mark{font-size:18vmin}
  footer{grid-template-columns:minmax(0,1fr) auto}
  .src{grid-column:1/-1;grid-row:3;justify-self:start;text-align:start}
  .wx{padding-left:0}
  #lang{min-height:44px}#theme{width:44px;height:44px}
}
/* Short landscape screens (phone on its side) */
@media (max-height:500px) and (orientation:landscape){.mark{display:none}main{padding:1vmin 0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
</head>
<body data-date="$iso" data-rise="$rise" data-set="$sset">
<header>
<div class="top">
<span class="hi"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path id="sky" d="M2 18h20M6 18a6 6 0 0 1 12 0M12 5v3M4.2 10.2l2 2M19.8 10.2l-2 2M2.5 21.5h19"/></svg><span class="en" id="hi-en">Good morning</span><span class="ro" id="hi-ro">Bună dimineața</span></span>
<span><span class="en">$date_en</span><span class="ro">$date_ro</span></span>
</div>
$weather
</header>
<main>
<div class="mark" aria-hidden="true">$mark</div>
<blockquote class="q en $size_en" lang="en">$quote_en</blockquote>
<blockquote class="q ro $size_ro" lang="$quote_ro_lang">$quote_ro</blockquote>
<p class="by"><span class="en">$author_en</span><span class="ro">$author_ro</span></p>
</main>
<footer>
<div class="year" role="img" aria-label="$pct% of the year has passed"><i style="width:$pct%"></i></div>
<span><span class="en">Day $doy &middot; $left_en</span><span class="ro">Ziua $doy &middot; $left_ro</span></span>
<span class="src"><span class="en">$source_en</span><span class="ro">$source_ro</span></span>
<span class="btns"><button id="theme" type="button" aria-label="Light or dark"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M12 3.5a8.5 8.5 0 0 1 0 17z" fill="currentColor"/></svg></button><button id="lang" type="button"><span class="en">Română</span><span class="ro">English</span></button></span>
</footer>
<script>
{
  const root = document.documentElement, b = document.body;
  const today = () => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); };
  // Greeting by local time
  const h = new Date().getHours();
  document.getElementById('hi-en').textContent = h < 5 ? 'Good night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  document.getElementById('hi-ro').textContent = h < 5 ? 'Noapte bună' : h < 12 ? 'Bună dimineața' : h < 18 ? 'Bună ziua' : 'Bună seara';
  // Icon follows today's real sunrise and sunset (from the weather data; 7:00 and 17:00 if missing)
  const mins = t => { const m = /^([0-9]{1,2}):([0-9]{2})$$/.exec(t || ''); return m ? +m[1] * 60 + +m[2] : null; };
  const now = new Date(), n = now.getHours() * 60 + now.getMinutes();
  const rise = mins(b.dataset.rise) ?? 420, set = mins(b.dataset.set) ?? 1020;
  const SKY = {
    moon: 'M20.5 14.2A8.5 8.5 0 1 1 9.8 3.5a7 7 0 0 0 10.7 10.7z',
    rise: 'M2 18h20M6 18a6 6 0 0 1 12 0M12 5v3M4.2 10.2l2 2M19.8 10.2l-2 2M2.5 21.5h19',
    sun: 'M16 12a4 4 0 1 1-8 0a4 4 0 1 1 8 0M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4',
    set: 'M2 18h20M6 18a6 6 0 0 1 12 0M12 3v6M9 6.5l3 3 3-3M2.5 21.5h19'
  };
  const phase = n < rise || n >= set + 30 ? 'moon' : n < Math.max(720, rise + 120) && n < set - 60 ? 'rise' : n < set - 60 ? 'sun' : 'set';
  document.getElementById('sky').setAttribute('d', SKY[phase]);
  // Light/dark switch, only shown on devices whose system is dark
  const tc = document.getElementById('tc');
  const paintTheme = () => { tc.content = root.classList.contains('dark') ? '#0e0e0e' : '#ffffff'; };
  paintTheme();
  document.getElementById('theme').addEventListener('click', () => {
    const dark = !root.classList.contains('dark');
    root.classList.toggle('dark', dark);
    try { localStorage.setItem('theme', dark ? 'dark' : 'light'); } catch (e) {}
    paintTheme();
  });
  if (window.matchMedia) matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', e => {
    root.classList.toggle('sysdark', e.matches);
    let t = null; try { t = localStorage.getItem('theme'); } catch (x) {}
    root.classList.toggle('dark', e.matches && t !== 'light');
    paintTheme();
  });
  // Shrink the visible quote until everything fits on one screen (no scrolling on e-ink)
  const fit = () => {
    const q = [...document.querySelectorAll('.q')].find(e => e.offsetParent !== null);
    if (!q) return;
    q.style.fontSize = '';
    let fs = parseFloat(getComputedStyle(q).fontSize), min = Math.min(innerWidth, innerHeight) * 0.03;
    const m = document.querySelector('main');
    while ((root.scrollHeight > innerHeight + 1 || m.scrollHeight > m.clientHeight + 1) && fs > min) { fs *= 0.94; q.style.fontSize = fs + 'px'; }
  };
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(fit);
  addEventListener('resize', fit);
  // Language switch, remembered on this device
  document.getElementById('lang').addEventListener('click', () => {
    const ro = !root.classList.contains('ro');
    root.classList.toggle('ro', ro); root.lang = ro ? 'ro' : 'en';
    try { localStorage.setItem('lang', ro ? 'ro' : 'en'); } catch (e) {}
    fit();
  });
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
        {
            "src": "icon-512.png",
            "sizes": "512x512",
            "type": "image/png",
            "purpose": "any maskable",
        },
    ],
}


def main():
    now = datetime.now(TZ)
    today = now.date()
    iso = today.isoformat()
    doy = now.timetuple().tm_yday
    left = (date(today.year, 12, 31) - today).days
    year_days = (date(today.year, 12, 31) - date(today.year, 1, 1)).days + 1
    pct = round(doy / year_days * 100, 1)
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []
    earlier = next((h for h in history if h.get("date") == iso), {})

    try:
        q_en, a_en = fetch_quote()
        a_ro = a_en
        # Reuse today's translation on reruns, so DeepL is called once a day
        same = earlier.get("quote") == q_en and earlier.get("ro")
        q_ro, via = (
            (earlier["ro"], earlier.get("ro_via", "DeepL"))
            if same
            else translate_ro(q_en)
        )
        src_en = 'Quote via <a href="https://zenquotes.io/">ZenQuotes API</a>'
        src_ro = 'Citat prin <a href="https://zenquotes.io/">ZenQuotes API</a>' + (
            f" &middot; tradus cu {via}" if q_ro else ""
        )
    except Exception as e:  # network, JSON, rate limit
        print(f"API failed ({e}), using fallback", file=sys.stderr)
        q_en, q_ro, a_en, a_ro = FALLBACK[doy % len(FALLBACK)]
        via = None
        src_en, src_ro = "Offline quote", "Citat offline"

    history = [h for h in history if h.get("date") != iso]
    entry = {"date": iso, "quote": q_en, "author": a_en}
    if q_ro:
        entry["ro"] = q_ro
        if via:
            entry["ro_via"] = via
    history.append(entry)
    HISTORY.write_text(json.dumps(history, indent=1, ensure_ascii=False) + "\n")

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "fonts", OUT / "fonts")
    for icon in ROOT.glob("icon-*.png"):
        shutil.copy(icon, OUT / icon.name)
    (OUT / "manifest.webmanifest").write_text(json.dumps(MANIFEST, indent=1))
    (OUT / "history.json").write_text(HISTORY.read_text(), encoding="utf-8")

    en = typeset_en(q_en)
    ro = (
        typeset_ro(q_ro) if q_ro else en
    )  # no translation: Romanian page shows the English quote
    esc = lambda s: html.escape(s, quote=False)
    wx = fetch_weather()
    weather = (f'<p class="wx"><span class="en">{esc(wx[0])}</span><span class="ro">{esc(wx[1])}</span></p>' if wx else "")
    (OUT / "index.html").write_text(
        PAGE.substitute(
            fonts=font_faces(),
            iso=iso,
            mark="&ldquo;",
            date_en=f"{now:%A}, {now.day} {now:%B}",
            date_ro=f"{RO_DAYS[now.weekday()]}, {now.day} {RO_MONTHS[now.month - 1]}",
            quote_en=esc(en),
            size_en=size_class(en),
            quote_ro=esc(ro),
            size_ro=size_class(ro),
            quote_ro_lang="ro" if q_ro else "en",
            author_en=esc(a_en),
            author_ro=esc(a_ro),
            doy=doy,
            pct=pct,
            rise=wx[2] if wx else "",
            sset=wx[3] if wx else "",
            weather=weather,
            left_en="last day of the year"
            if left == 0
            else f"{left} day{'s' if left != 1 else ''} left this year",
            left_ro=days_left_ro(left),
            source_en=src_en,
            source_ro=src_ro,
        ),
        encoding="utf-8",
    )
    print(f"{iso}: {q_en} — {a_en}" + (f"\n   RO: {q_ro}" if q_ro else ""))


if __name__ == "__main__":
    main()
