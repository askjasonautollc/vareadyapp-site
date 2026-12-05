#!/usr/bin/env python3
"""VA Updates / Federal Register Rule Tracker for vareadyapp.com.

Pulls VA regulatory actions from the Federal Register public API (no key,
primary source) and bakes a single rich hub at /va-updates.html, original
framing + the official government abstract + Proposed/Final flag + a link to
the primary source. NOT a raw feed republish: one curated, regularly-rebuilt
page (run on a schedule via CI) so it's fresh without thin/duplicate pages.

Filters to Rules + Proposed Rules whose title/abstract touch claim-relevant
topics, so the page surfaces rate-schedule / presumptive / PACT / rating
changes, not Privacy-Act notices and info-collection chatter.
"""
import json, re, os, html, urllib.request, urllib.parse
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
def esc(s): return html.escape(s or "", quote=True)

# reuse canonical CSS + add a little for the updates list
gtext = open(os.path.join(HERE, "gen_guides.py")).read()
CSS = re.search(r'CSS = """(.*?)"""', gtext, re.S).group(1)
CSS += """
    .upd { border-bottom:1px solid var(--line); padding:20px 0; }
    .upd-top { display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:8px; }
    .badge { font-size:13px; font-weight:700; }
    .b-prop { color:#e0a030; }
    .b-final { color:var(--green); }
    .b-notice { color:var(--gray); }
    .upd-date { font-size:12px; color:var(--gray); }
    .upd h3 { font-size:17px; font-weight:800; color:var(--white); line-height:1.35; margin-bottom:6px; }
    .upd p { color:var(--tan); font-size:14px; line-height:1.6; margin-bottom:8px; }
    .upd .why { color:var(--white); font-size:14px; margin:8px 0; }
    .upd a.src { font-size:13px; font-weight:700; }
    .upd-note { font-size:14px; color:var(--gray); line-height:1.7; margin:16px 0; }
"""
NAV = re.search(r'NAV = """(.*?)"""', gtext, re.S).group(1)
FOOTER = re.search(r'FOOTER = """(.*?)"""', gtext, re.S).group(1)

# ---------- fetch Federal Register (VA) ----------
API = ("https://www.federalregister.gov/api/v1/documents.json?"
       "conditions[agencies][]=veterans-affairs-department"
       "&conditions[type][]=RULE&conditions[type][]=PRORULE"
       "&conditions[publication_date][gte]=2022-06-01&order=newest&per_page=400"
       "&fields[]=title&fields[]=type&fields[]=publication_date&fields[]=abstract"
       "&fields[]=html_url&fields[]=document_number&fields[]=action")

KEYWORDS = ["disabilit", "rating", "ratings", "compensation", "presumpt", "pension",
            "herbicide", "agent orange", "pact", "burn pit", "radiation", "schedule for rating",
            "examination", "dbq", "tinnitus", "mental disorder", "musculoskeletal", "neurolog",
            "convulsive", "respiratory", "sleep apnea", "hearing loss", "service connection",
            "toxic exposure", "camp lejeune", "gulf war", "special monthly", "evaluation of",
            "cost-of-living", "cost of living", "1151", "effective date", "nehmer"]

def relevant(doc):
    t = doc.get("type", "")
    if t not in ("Rule", "Proposed Rule"):
        return False
    blob = ((doc.get("title") or "") + " " + (doc.get("abstract") or "")).lower()
    return any(k in blob for k in KEYWORDS)

def fetch():
    req = urllib.request.Request(API, headers={"Accept": "application/json", "User-Agent": "vareadyapp-news/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("results", [])

def trim(s, n=320):
    s = re.sub(r"\s+", " ", (s or "").strip())
    return (s[:n].rsplit(" ", 1)[0] + "…") if len(s) > n else s

def fmt_date(d):
    try:
        dt = datetime.strptime(d, "%Y-%m-%d")
        return f"{dt.strftime('%B')} {dt.day}, {dt.year}", d
    except Exception:
        return d, d

def badge(t):
    if t == "Proposed Rule": return '<span class="badge b-prop">Proposed Rule</span>'
    if t == "Rule": return '<span class="badge b-final">Final Rule</span>'
    return '<span class="badge b-notice">Notice</span>'

def why_line(doc):
    t = doc.get("type")
    if t == "Proposed Rule":
        return ("This is a proposal, not law yet. Nothing changes for your claim "
                "until it is finalized. You cannot claim under a proposed rule.")
    return ("This is a final rule, in effect as of its stated date. Check whether it touches "
            "a condition or exposure on your claim.")

def updates_page(docs, generated):
    cards = ""
    for d in docs:
        label, iso = fmt_date(d.get("publication_date"))
        cards += f"""<div class="upd">
    <div class="upd-top">{badge(d.get('type'))}<span class="upd-date">Federal Register &middot; {esc(label)}</span></div>
    <h3>{esc(d.get('title'))}</h3>
    <p>{esc(trim(d.get('abstract')) or 'No summary provided by the Federal Register for this action.')}</p>
    <div class="why">{why_line(d)}</div>
    <a class="src" href="{esc(d.get('html_url'))}" rel="nofollow noopener" target="_blank">Read the official document on FederalRegister.gov &rarr;</a>
</div>"""
    desc = ("Track the latest U.S. Department of Veterans Affairs regulatory actions, proposed and final "
            "rules on disability ratings, presumptive conditions, the PACT Act, and toxic exposure, "
            "from the Federal Register.")
    breadcrumb = json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"Home","item":"https://vareadyapp.com/"},
        {"@type":"ListItem","position":2,"name":"VA Updates","item":"https://vareadyapp.com/va-updates.html"}]})
    collection = json.dumps({"@context":"https://schema.org","@type":"CollectionPage",
        "name":"VA Rule & Policy Updates","url":"https://vareadyapp.com/va-updates.html",
        "description":desc,"dateModified":generated,
        "publisher":{"@type":"Organization","name":"VA Ready","logo":{"@type":"ImageObject","url":"https://vareadyapp.com/logo.png"}}})
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>VA Rule &amp; Policy Updates: Disability, PACT Act &amp; Presumptive Changes | VA Ready</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a0f1a">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#F3F5F9">
<meta name="color-scheme" content="dark light">
<link rel="canonical" href="https://vareadyapp.com/va-updates.html">
<meta property="og:type" content="website">
<meta property="og:site_name" content="VA Ready">
<meta property="og:title" content="VA Rule &amp; Policy Updates">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="https://vareadyapp.com/va-updates.html">
<meta property="og:image" content="https://vareadyapp.com/logo.png">
<meta name="twitter:card" content="summary">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<script type="application/ld+json">{breadcrumb}</script>
<script type="application/ld+json">{collection}</script>
<style>{CSS}</style>
<script src="/theme-init.js"></script>
<link rel="stylesheet" href="/theme.css">
<script defer src="/theme-toggle.js"></script>
</head>
<body>
{NAV}
<div class="wrap">
    <div class="crumb"><a href="/index.html">Home</a> / VA Updates</div>
    <h1>VA Rule &amp; Policy Updates</h1>
    <p class="lede">VA regulatory actions that can affect your claim: disability ratings, presumptive conditions, the PACT Act and toxic exposure, from the Federal Register.</p>
    <p class="upd-note">These updates come from the Federal Register, the government's official record of rules and proposed rules. We summarize each one and link to the source. A proposed rule is not law, and you cannot claim under it until it is finalized. Verify current rules at VA.gov and with an accredited VSO.</p>
    {cards if cards else '<p class="lede">No qualifying VA rule actions found in the latest pull. Check back soon.</p>'}
    <p class="upd-note">Most recent VA action shown: {esc(fmt_date(generated)[0])}. The page refreshes as new rules publish.</p>
</div>
{FOOTER}
</body>
</html>"""

TICKER_CSS = """<style>
.va-ticker{display:flex;align-items:stretch;background:#0e1626;border-top:1px solid rgba(255,255,255,.07);border-bottom:1px solid rgba(255,255,255,.07);overflow:hidden;font-size:13px;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.va-ticker__label{flex:0 0 auto;display:flex;align-items:center;gap:7px;background:#d9a621;color:#1a1205;font-weight:900;letter-spacing:1px;text-transform:uppercase;padding:9px 14px;font-size:11px;white-space:nowrap;text-decoration:none;z-index:2}
.va-ticker__label .dot{width:7px;height:7px;border-radius:50%;background:#1a1205;animation:vablink 1.6s ease-in-out infinite}
@keyframes vablink{0%,100%{opacity:1}50%{opacity:.25}}
.va-ticker__win{flex:1;overflow:hidden;position:relative}
.va-ticker__track{display:inline-flex;white-space:nowrap;align-items:center;animation:vascroll 80s linear infinite;will-change:transform}
.va-ticker__win:hover .va-ticker__track,.va-ticker__win:focus-within .va-ticker__track,.va-ticker.is-paused .va-ticker__track{animation-play-state:paused}
.va-ticker__pause{flex:0 0 auto;min-width:44px;min-height:44px;border:0;border-left:1px solid var(--sep,rgba(255,255,255,.07));background:transparent;color:var(--t2,#c8bda5);font:inherit;font-size:13px;font-weight:600;padding:0 14px;cursor:pointer}
.va-ticker__pause:hover{color:var(--t1,#fff)}
.va-ticker__pause:focus-visible{outline:2px solid var(--gold-text,#d9a621);outline-offset:-4px}
@keyframes vascroll{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.va-ticker__item{display:inline-flex;align-items:center;gap:8px;color:#c8bda5;text-decoration:none;padding:9px 0;margin:0 20px}
.va-ticker__item:hover{color:#fff}
.va-ticker__item .tb{font-size:9px;font-weight:900;letter-spacing:.5px;text-transform:uppercase;padding:2px 7px;border-radius:4px;flex:0 0 auto}
.va-ticker__item .tb.p{background:rgba(217,166,33,.9);color:#1a1205}
.va-ticker__item .tb.f{background:rgba(52,168,83,.9);color:#06210f}
@media (max-width:700px){.va-ticker__label span.txt{display:none}}
@media (prefers-reduced-motion:reduce){.va-ticker__track{animation:none}.va-ticker__pause{display:none}}
</style>"""

# Pause control: the ticker moves for more than 5 seconds, so people need a way to stop it.
PAUSE_BTN = '<button type="button" class="va-ticker__pause" aria-pressed="false" onclick="var t=this.parentNode,p=t.classList.toggle(\'is-paused\');this.setAttribute(\'aria-pressed\',p);this.textContent=p?\'Play\':\'Pause\'">Pause</button>'

def ticker_block(docs):
    if not docs:
        return ""
    items = ""
    for d in docs[:10]:
        cls = "p" if d.get("type") == "Proposed Rule" else "f"
        lbl = "Proposed" if cls == "p" else "Final"
        title = re.sub(r"\s+", " ", (d.get("title") or "").strip())
        title = (title[:74].rsplit(" ", 1)[0] + "…") if len(title) > 76 else title
        items += f'<a class="va-ticker__item" href="/va-updates.html"><span class="tb {cls}">{lbl}</span>{esc(title)}</a>'
    # duplicate the run so the -50% scroll loops seamlessly
    return (TICKER_CSS +
            '<div class="va-ticker" aria-label="Latest VA rule and policy updates">'
            '<a class="va-ticker__label" href="/va-updates.html"><span class="dot"></span><span class="txt">VA Updates</span></a>'
            '<div class="va-ticker__win"><div class="va-ticker__track">' + items + items +
            '</div></div>' + PAUSE_BTN + '</div>')

# ---------- run ----------
try:
    raw = fetch()
except Exception as e:
    raise SystemExit(f"Federal Register fetch failed: {e}")
docs = [d for d in raw if relevant(d)][:20]
# "Updated" = the newest rule's actual publication date, NOT today, so the page
# (and dateModified/sitemap) only change when real new content appears, avoiding
# fake daily freshness + pointless redeploys.
generated = max((d.get("publication_date") for d in docs if d.get("publication_date")),
                default=datetime.now(timezone.utc).strftime("%Y-%m-%d"))
open(os.path.join(SITE, "va-updates.html"), "w", encoding="utf-8").write(updates_page(docs, generated))

# sitemap: update lastmod if present, else add
sp = os.path.join(SITE, "sitemap.xml")
xml = open(sp).read()
u = "https://vareadyapp.com/va-updates.html"
if u in xml:
    xml = re.sub(r'(<loc>' + re.escape(u) + r'</loc>\s*<lastmod>)[^<]*(</lastmod>)',
                 r'\g<1>' + generated + r'\g<2>', xml)
else:
    xml = xml.replace("</urlset>", f'  <url>\n    <loc>{u}</loc>\n    <lastmod>{generated}</lastmod>\n    <priority>0.7</priority>\n  </url>\n</urlset>')
open(sp, "w").write(xml)

# inject the homepage scrolling ticker (between markers in index.html)
idx_path = os.path.join(SITE, "index.html")
idx = open(idx_path, encoding="utf-8").read()
tb = ticker_block(docs)
new_idx = re.sub(r'<!-- VATICKER:START -->.*?<!-- VATICKER:END -->',
                 lambda m: '<!-- VATICKER:START -->' + tb + '<!-- VATICKER:END -->',
                 idx, count=1, flags=re.S)
if new_idx != idx:
    open(idx_path, "w", encoding="utf-8").write(new_idx)
    print(f"index.html ticker: injected {len(docs[:10])} items")
else:
    print("index.html ticker: no change (markers missing or identical)")

# validate JSON-LD
page = open(os.path.join(SITE, "va-updates.html")).read()
for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
    json.loads(blk)
print(f"va-updates.html: {len(docs)} claim-relevant VA rules from {len(raw)} fetched; JSON-LD valid")
print("sample:", [ (d['type'], d['title'][:50]) for d in docs[:3] ])
