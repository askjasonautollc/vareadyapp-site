#!/usr/bin/env python3
import json, re, os, html

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(HERE)
COND_DIR = os.path.join(SITE, "conditions")
os.makedirs(COND_DIR, exist_ok=True)
DATA = {c["diagnostic_code"]: c for c in json.load(open(os.path.join(HERE,"data","conditions.json")))}
STUDIES = json.load(open(os.path.join(HERE,"data","studies.json"))) if os.path.exists(os.path.join(HERE,"data","studies.json")) else {}

# DC -> (slug, friendly H1 name, intro lede). Order = most-claimed.
META = [
 ("6260","tinnitus","Tinnitus","Tinnitus is a persistent ringing, buzzing, or hissing in the ears. It is common after exposure to loud weapons, aircraft, and engine noise."),
 ("9411","ptsd","PTSD","The VA rates post-traumatic stress disorder on how much the symptoms impair your work and daily functioning."),
 ("5237","back-pain","Back Pain (Lumbosacral Strain)","Lower-back and neck strain is rated primarily on your range of motion and flare-ups."),
 ("5260","knee-pain","Knee Pain (Limited Flexion)","Limited knee bending is rated on how far you can flex the joint."),
 ("6847","sleep-apnea","Sleep Apnea","Sleep apnea that requires a CPAP rates 50%. It is frequently service-connected, including as secondary to PTSD, sinus, or weight conditions."),
 ("8100","migraines","Migraines","Migraines are rated by how often you get prostrating attacks and whether they interfere with your ability to work."),
 ("9434","depression","Depression (MDD)","Major depressive disorder is rated on occupational and social impairment, using the same scale as other VA mental-health conditions."),
 ("5003","arthritis","Arthritis (Degenerative)","Degenerative arthritis is rated on X-ray joint involvement and the limitation of motion it causes."),
 ("5201","shoulder","Shoulder / Arm Limitation","Limited shoulder and arm motion is rated by how high you can raise the arm, with higher ratings for the dominant side."),
 ("5271","ankle","Ankle (Limited Motion)","Limited ankle motion is rated as moderate or marked based on how restricted the joint is."),
 ("5257","knee-instability","Knee Instability","Knee instability, buckling, giving way, or recurrent subluxation, is rated separately from limited motion, so many veterans can claim both."),
 ("7806","eczema","Eczema / Dermatitis","Eczema and dermatitis are rated on how much body or exposed skin is affected and the treatment required."),
 ("6602","asthma","Asthma","Bronchial asthma is rated on your pulmonary function tests (FEV-1) and the medication you require."),
 ("8520","sciatica","Sciatica","Sciatic-nerve radiculopathy is a common secondary to back conditions, rated by the severity of the nerve impairment, and it qualifies for the bilateral factor when it affects both legs."),
 ("5242","degenerative-disc-disease","Degenerative Disc Disease (Spine)","Degenerative disc disease and spinal arthritis are rated on range of motion or incapacitating episodes, whichever gives the higher rating."),
 ("6100","hearing-loss","Hearing Loss","Bilateral sensorineural hearing loss is rated from a table that combines your audiogram results and speech-recognition scores."),
 ("7101","hypertension","Hypertension","High blood pressure is rated on your diastolic and systolic readings and whether you require continuous medication."),
 ("7346","gerd-acid-reflux","GERD / Acid Reflux","GERD and hiatal hernia are rated on symptoms like reflux, regurgitation, and pain, and are a frequent secondary to other conditions and medications."),
 ("7913","diabetes","Diabetes (Type 2)","Type 2 diabetes is rated on the treatment it requires, diet, oral medication, insulin, and activity restriction, and is an Agent Orange presumptive condition."),
 ("7805","scars","Scars","Scars are rated on their size, whether they are painful or unstable, and any functional limitation they cause, and can be claimed in addition to the underlying injury."),
 ("9905","tmj","TMJ / Temporomandibular Disorder","Temporomandibular disorder (TMJ/TMD), jaw pain, clicking, locking, and limited opening, is rated on how far you can open your jaw (inter-incisal range) and any dietary restrictions. It is commonly claimed secondary to PTSD-related teeth grinding (bruxism) or jaw trauma."),
]

BOARD = {r["diagnostic_code"]: r for r in json.load(open(os.path.join(HERE,"data","board_evidence.json")))} if os.path.exists(os.path.join(HERE,"data","board_evidence.json")) else {}

BOARD_CSS = """
    .board { margin:28px 0; }
    .bd-intro, .bd-foot { color:var(--muted,#9aa4b2); font-size:15px; line-height:1.55; }
    .bd-cols { display:grid; grid-template-columns:1fr 1fr; gap:18px; margin:14px 0; }
    @media (max-width:720px){ .bd-cols{ grid-template-columns:1fr; } }
    .bd-col h3 { margin:0 0 8px; font-size:16px; }
    .bd-col ul { list-style:none; margin:0; padding:0; }
    .bd-col li { padding:10px 0; border-bottom:1px solid var(--line); }
    .bd-t { display:block; font-size:15px; line-height:1.45; }
    .bd-n { display:block; margin-top:4px; font-size:12px; color:var(--muted,#9aa4b2); word-break:break-word; }
    .bd-cta { margin-top:10px; font-size:15px; }
"""

def esc(s): return html.escape(s or "", quote=True)

def prose_name(n):
    """Condition display name for running prose: acronyms keep their case, other words lowercase."""
    out = []
    for w in re.split(r"(\s+)", n):
        core = re.sub(r"[^A-Za-z]", "", w)
        out.append(w if (len(core) >= 2 and core.isupper()) or not core or re.search(r"\d", w) and core.isupper() else w.lower())
    return "".join(out)

# Map secondary-condition names to our existing condition pages (most specific rule first).
VALID_SLUGS = {sl for _, sl, *_ in META}
SEC_RULES = [
 ("knee instability","knee-instability"),("instability","knee-instability"),
 ("degenerative disc","degenerative-disc-disease"),("disc disease","degenerative-disc-disease"),
 ("herniat","degenerative-disc-disease"),("ivds","degenerative-disc-disease"),
 ("sleep apnea","sleep-apnea"),("post-traumatic","ptsd"),("ptsd","ptsd"),
 ("major depress","depression"),("depress","depression"),("migraine","migraines"),
 ("tinnitus","tinnitus"),("hearing loss","hearing-loss"),("sciatic","sciatica"),
 ("lumbosacral","back-pain"),("lumbar strain","back-pain"),("low back","back-pain"),("back strain","back-pain"),
 ("hypertension","hypertension"),("blood pressure","hypertension"),
 ("gerd","gerd-acid-reflux"),("acid reflux","gerd-acid-reflux"),("reflux","gerd-acid-reflux"),
 ("diabet","diabetes"),("eczema","eczema"),("dermatitis","eczema"),("asthma","asthma"),
 ("shoulder","shoulder"),("ankle","ankle"),("scar","scars"),("knee","knee-pain"),("arthritis","arthritis"),
]
def sec_pill(name, current):
    n = (name or "").lower()
    for kw, sl in SEC_RULES:
        if kw in n and sl in VALID_SLUGS and sl != current:
            return f'<a href="/conditions/{sl}.html">{esc(name)}</a>'
    return f'<span>{esc(name)}</span>'

CSS = open(os.path.join(HERE,"css.txt")).read() if os.path.exists(os.path.join(HERE,"css.txt")) else ""
# Reuse the guide stylesheet by importing the constant from the guide generator.
import importlib.util
spec = importlib.util.spec_from_file_location("gguides", os.path.join(HERE,"gen_guides.py"))
# guide gen.py runs on import (writes files); avoid that, instead read its CSS via regex.
gtext = open(os.path.join(HERE,"gen_guides.py")).read()
m = re.search(r'CSS = """(.*?)"""', gtext, re.S)
CSS = m.group(1) if m else ""
# add condition-specific styles
CSS += """
    .tbl-wrap table.rt { margin:0; }
    table.rt { width:100%; border-collapse:collapse; margin:8px 0 18px; }
    table.rt th, table.rt td { text-align:left; padding:11px 12px; border-bottom:1px solid var(--line); font-size:15px; vertical-align:top; }
    table.rt th { color:var(--gray); font-size:13px; font-weight:600; }
    table.rt td.pct { color:var(--white); font-weight:700; white-space:nowrap; width:74px; font-variant-numeric:tabular-nums; }
    table.rt td { color:var(--tan); }
    .pillrow { display:flex; flex-wrap:wrap; gap:4px 18px; margin:6px 0 16px; }
    .pillrow a, .pillrow span { font-size:15px; color:var(--tan); padding:8px 0; }
    .pillrow a { color:var(--white); }
    .evidence { margin:30px 0 8px; }
    .evidence > p.evintro { color:var(--tan); margin:2px 0 18px; max-width:68ch; }
    ol.evlist { list-style:none; padding:0; margin:0; }
    ol.evlist > li.evi { border-top:1px solid var(--line); padding:16px 0; margin:0; }
    .evi-top { display:flex; flex-wrap:wrap; align-items:center; gap:4px 12px; margin-bottom:5px; font-size:13px; color:var(--gray); }
    .evi-type, .evi-rel { font-size:13px; color:var(--gray); }
    .evi-yr { margin-left:auto; color:var(--gray); font-size:13px; font-variant-numeric:tabular-nums; }
    a.evi-title { display:block; color:var(--white); font-weight:700; font-size:16px; line-height:1.4; margin-bottom:3px; }
    .evi-jrnl { color:var(--gray); font-size:13px; font-style:italic; margin-bottom:8px; }
    ul.evi-find { margin:6px 0 8px; padding-left:18px; }
    ul.evi-find li { color:var(--tan); font-size:14.5px; margin-bottom:4px; }
    .evi-why { color:var(--tan); font-size:14.5px; margin:6px 0 10px; max-width:68ch; }
    a.evi-link { display:inline-block; font-size:14px; padding:8px 0; }
    .evi-foot { color:var(--gray); font-size:13px; margin:14px 0 4px; max-width:68ch; }
    .trustline { font-size:14.5px; color:var(--tan); margin:14px 0 4px; max-width:68ch; }
    .grid-eyebrow { margin:18px 0 12px; }
    .page-cta { margin:26px 0; }
"""

NAV = """<nav>
    <a href="/index.html" class="nav-brand"><img src="/logo-96.png" alt="VA Ready logo" width="34" height="34"><span>VA Ready <span style="color:var(--gray);font-weight:400;">/</span> Vet Ready</span></a>
    <input type="checkbox" id="nv" class="nv-cb">
    <label for="nv" class="nv-burger" aria-label="Open menu">&#9776;</label>
    <div class="nav-links"><a href="/features.html">Features</a><a href="/va-disability-calculator.html">Calculator</a><a href="/conditions.html">Conditions</a><a href="/mos.html">MOS</a><a href="/va-disability-pay-rates.html">Pay Rates</a><a href="/federal-benefits.html">Federal Benefits</a><a href="/guides.html">Guides</a><a href="/blog.html">Blog</a><a href="/find-a-vso.html">Find a VSO</a><a href="/index.html#download" class="nav-cta">Get the App</a></div>
</nav>"""
FOOTER = """<footer>
    <p>&copy; 2026 JDL Software LLC. VA Ready (iOS and Windows) &amp; Vet Ready (Android) are not affiliated with the U.S. Department of Veterans Affairs.</p>
    <div class="footer-links"><a href="/index.html">Home</a><a href="/features.html">Features</a><a href="/conditions.html">Conditions</a><a href="/exposures.html">Exposures</a><a href="/mos.html">By MOS</a><a href="/va-disability-pay-rates.html">Pay Rates</a><a href="/states.html">State Benefits</a><a href="/federal-benefits.html">Federal Benefits</a><a href="/guides.html">Guides</a><a href="/blog.html">Blog</a><a href="/videos.html">Videos</a><a href="/va-updates.html">VA Updates</a><a href="/va-disability-calculator.html">Calculator</a><a href="/va-back-pay-calculator.html">Back Pay</a><a href="/va-claim-evidence.html">Document Your Claim</a><a href="/reserve-national-guard-va-disability.html">Reserve &amp; Guard</a><a href="/find-a-vso.html">Find a VSO</a><a href="/va-disability-app-for-windows.html">Windows App</a><a href="/va-disability-app-for-android.html">Android App</a><a href="/founders.html">Our Story</a><a href="/community.html">In the Community</a><a href="/privacy.html">Privacy</a><a href="/terms.html">Terms</a><a href="/accessibility.html">Accessibility</a></div>
    <div class="footer-social" style="display:flex;justify-content:center;gap:0;margin:10px 0 0;"><a href="https://www.tiktok.com/@vareadyapp" target="_blank" rel="me noopener" aria-label="VA Ready on TikTok" style="color:var(--tan);display:inline-flex;padding:11px;"><svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.6 5.82a4.28 4.28 0 0 1-1.01-2.82h-3.3v13.2a2.59 2.59 0 1 1-1.78-2.46V10.2a5.9 5.9 0 1 0 5.09 5.85V8.96a7.56 7.56 0 0 0 4.4 1.41V7.06a4.28 4.28 0 0 1-3.4-1.24Z"/></svg></a><a href="https://www.instagram.com/vareadyapp/" target="_blank" rel="me noopener" aria-label="VA Ready on Instagram" style="color:var(--tan);display:inline-flex;padding:11px;"><svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2.16c3.2 0 3.58.01 4.85.07 1.17.05 1.8.25 2.23.41.56.22.96.48 1.38.9.42.42.68.82.9 1.38.16.42.36 1.06.41 2.23.06 1.27.07 1.65.07 4.85s-.01 3.58-.07 4.85c-.05 1.17-.25 1.8-.41 2.23a3.7 3.7 0 0 1-.9 1.38 3.7 3.7 0 0 1-1.38.9c-.42.16-1.06.36-2.23.41-1.27.06-1.65.07-4.85.07s-3.58-.01-4.85-.07c-1.17-.05-1.8-.25-2.23-.41a3.7 3.7 0 0 1-1.38-.9 3.7 3.7 0 0 1-.9-1.38c-.16-.42-.36-1.06-.41-2.23-.06-1.27-.07-1.65-.07-4.85s.01-3.58.07-4.85c.05-1.17.25-1.8.41-2.23.22-.56.48-.96.9-1.38.42-.42.82-.68 1.38-.9.42-.16 1.06-.36 2.23-.41C8.42 2.17 8.8 2.16 12 2.16M12 0C8.74 0 8.33.01 7.05.07 5.78.13 4.9.33 4.14.63a5.86 5.86 0 0 0-2.12 1.38A5.86 5.86 0 0 0 .64 4.13C.34 4.9.14 5.77.08 7.05.01 8.33 0 8.74 0 12s.01 3.67.07 4.95c.06 1.28.26 2.15.56 2.91a5.86 5.86 0 0 0 1.38 2.12 5.86 5.86 0 0 0 2.12 1.38c.76.3 1.63.5 2.91.56C8.33 23.99 8.74 24 12 24s3.67-.01 4.95-.07c1.28-.06 2.15-.26 2.91-.56a5.86 5.86 0 0 0 2.12-1.38 5.86 5.86 0 0 0 1.38-2.12c.3-.76.5-1.63.56-2.91.06-1.28.07-1.69.07-4.95s-.01-3.67-.07-4.95c-.06-1.28-.26-2.15-.56-2.91a5.86 5.86 0 0 0-1.38-2.12A5.86 5.86 0 0 0 19.87.63c-.76-.3-1.63-.5-2.91-.56C15.67.01 15.26 0 12 0Zm0 5.84A6.16 6.16 0 1 0 18.16 12 6.16 6.16 0 0 0 12 5.84Zm0 10.16A4 4 0 1 1 16 12a4 4 0 0 1-4 4Zm6.41-10.4a1.44 1.44 0 1 0 1.44 1.44 1.44 1.44 0 0 0-1.44-1.44Z"/></svg></a><a href="https://www.facebook.com/vareadyapp" target="_blank" rel="me noopener" aria-label="VA Ready on Facebook" style="color:var(--tan);display:inline-flex;padding:11px;"><svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M24 12.07C24 5.4 18.63 0 12 0S0 5.4 0 12.07c0 6.03 4.39 11.03 10.13 11.93v-8.44H7.08v-3.49h3.05V9.41c0-3.02 1.79-4.69 4.53-4.69 1.31 0 2.68.24 2.68.24v2.97h-1.51c-1.49 0-1.96.93-1.96 1.89v2.25h3.33l-.53 3.49h-2.8V24C19.61 23.1 24 18.1 24 12.07Z"/></svg></a></div>
</footer>
<script defer src="/_vercel/insights/script.js"></script>
<script defer src="/track.js"></script>"""
APP_CTA = """<div class="cta cta-line"><p>The full 38 CFR rating criteria for every condition are Pro in <a href="https://apps.apple.com/app/id6761733758">VA Ready for iOS</a>, <a href="https://play.google.com/store/apps/details?id=com.vaready.app&hl=en_US">Vet Ready for Android</a> and <a href="https://apps.microsoft.com/detail/9p8xfcqvfjhf">VA Ready for Windows</a>; the combined-rating calculator is free.</p></div>"""
DISCLAIMER = """<div class="disclaimer">This page is for general informational purposes only and is not legal or medical advice. Rating criteria are summarized from 38 CFR Part 4; the VA determines actual ratings based on your evidence and exam. VA Ready is not affiliated with the U.S. Department of Veterans Affairs. Always verify current criteria at VA.gov and consult a VA-accredited representative.</div>"""

def max_label(c, prefix="up to "):
    m = c.get("max_rating")
    if m in (0, "0", None): return "0% only"
    return f"{prefix}{m}%"

def rating_table(crit):
    rows = sorted(crit, key=lambda x: -int(x.get("percentage", 0)))
    body = "".join(f'<tr><td class="pct">{int(r["percentage"])}%</td><td>{esc(r.get("description",""))}</td></tr>' for r in rows)
    return f'<div class="tbl-wrap"><table class="rt"><thead><tr><th>Rating</th><th>When it applies</th></tr></thead><tbody>{body}</tbody></table></div>'

REL_LBL = {"primary":"Primary","supporting":"Supporting","tangential":"Background"}
TYPE_LBL = {"meta-analysis":"Meta-analysis","systematic-review":"Systematic review","rct":"Randomized trial",
 "cohort":"Cohort study","case-control":"Case-control","cross-sectional":"Cross-sectional",
 "narrative-review":"Review","clinical-guideline":"Clinical guideline","case-series":"Case series","other":"Study"}

def evidence_section(dc, fname, fclean):
    fname = fclean = prose_name(fclean)
    studs = STUDIES.get(dc) or []
    if not studs: return "", []
    items, cites = [], []
    for s in studs:
        yr = s.get("year") or ""
        tl = TYPE_LBL.get(s.get("type"), "Study")
        finds = "".join(f"<li>{esc(f)}</li>" for f in (s.get("kf") or []) if f)
        finds_html = f'<ul class="evi-find">{finds}</ul>' if finds else ""
        why = s.get("why") or ""
        why_html = f'<p class="evi-why">{esc(why)}</p>' if why else ""
        jrnl = esc(s.get("journal") or "")
        jline = " &middot; ".join([x for x in [jrnl, str(yr)] if x])
        url = esc(s.get("url"))
        items.append(
            f'<li class="evi"><div class="evi-top"><span class="evi-type">{esc(tl)}</span>'
            f'</div>'
            f'<a class="evi-title" href="{url}" target="_blank" rel="noopener">{esc(s.get("title"))}</a>'
            f'<div class="evi-jrnl">{jline}</div>{finds_html}{why_html}'
            f'<a class="evi-link" href="{url}" target="_blank" rel="noopener">View on PubMed &#8599;</a></li>')
        cites.append({"@type":"ScholarlyArticle","name":s.get("title"),"url":s.get("url"),
                      "datePublished":str(yr) if yr else None,
                      "publisher":{"@type":"Organization","name":s.get("journal")} if s.get("journal") else None})
    for c in cites:
        for k in [k for k,v in c.items() if v is None]: del c[k]
    html_block = (
        f'<section class="evidence"><h2>Peer-reviewed research on {fname}</h2>'
        f'<p class="evintro">{len(studs)} peer-reviewed studies linked to {fclean} (diagnostic code {dc}), '
        f'from PubMed and the U.S. National Library of Medicine. Each citation links to its source.</p>'
        f'<ol class="evlist">{"".join(items)}</ol>'
        f'<p class="evi-foot">Citations are provided for general educational use and are not medical advice.</p></section>')
    return html_block, cites

def board_section(dc, fclean):
    """What decided Board of Veterans' Appeals cases: top-condition pages only (data/board_evidence.json)."""
    r = BOARD.get(dc)
    if not r: return ""
    name = prose_name(fclean)
    def block(label, rows):
        if not rows: return ""
        lis = "".join(
            f'<li><span class="bd-t">{esc(b["text"])}</span>'
            f'<span class="bd-n">Decisions: {esc(", ".join(b.get("decisions") or []))}</span></li>' for b in rows)
        return f'<div class="bd-col"><h3>{label}</h3><ul>{lis}</ul></div>'
    n = r.get("decisions_read") or 0
    return (
        f'<section class="board" id="board-cases"><h2>What decided Board of Veterans&rsquo; Appeals cases on {esc(name)}</h2>'
        f'<p class="bd-intro">We read {n} decisions of the Board of Veterans&rsquo; Appeals on {esc(name)} (diagnostic code {dc}). '
        f'Below is what the Board pointed to when it helped or hurt a veteran&rsquo;s claim. Each finding lists the decision numbers behind it, '
        f'which you can look up on the Board&rsquo;s public decision search at va.gov.</p>'
        f'<div class="bd-cols">{block("Helped", r.get("helped"))}{block("Hurt", r.get("hurt"))}</div>'
        f'<p class="bd-foot">From Board of Veterans&rsquo; Appeals decisions. Cases differ. This is not legal advice and does not predict how your claim will be decided.</p>'
        f'<p class="bd-cta">VA Ready shows this breakdown, with the same decision numbers, on the condition cards in your claim, for more than 170 conditions. '
        f'<a href="/index.html#download">Get the app</a>.</p></section>')


# ---- 2026-11-27: key facts, pay at each level, condition CTA ----
PAY_YEAR = os.environ.get("PAY_YEAR", "2026")
_PSUF = "" if PAY_YEAR == "2026" else f"_{PAY_YEAR}"
PAY = {r["rating_pct"]: r["veteran_alone"] for r in json.load(open(os.path.join(HERE, "data", f"compensation_rates{_PSUF}.json")))}
PAY_EFFECTIVE = {"2026": "December 1, 2025", "2027": "December 1, 2026"}[PAY_YEAR]
MODIFIED = os.environ.get("COND_MODIFIED", "2026-11-27")
PAY_LADDER = {"scars": "7804"}   # 7805 is a pointer code; painful or unstable scars (7804) carry the ladder
BILATERAL = {"knee-pain", "knee-instability", "ankle", "shoulder", "sciatica"}

def money(v): return "${:,.2f}".format(float(v))

# slug: (title, meta lead, [key facts]). Facts checked against the stored 38 CFR criteria (conditions table).
KEY = {
 "tinnitus": ("Tinnitus VA rating: 10%, one ear or both, {Y} pay",
   "Tinnitus (DC 6260) rates a single 10%, whether you hear it in one ear or both: {p10} a month in {Y}.",
   ["Tinnitus rates 10%, and only 10%. VA assigns a single rating whether you hear it in one ear, both ears or in your head (38 CFR 4.87, DC 6260, Note 2).",
    "Hearing loss is a separate claim with its own rating, so claim both if you have both.",
    "Your own account counts. Tell the examiner when the ringing started and what noise you worked around."]),
 "ptsd": ("PTSD VA rating: 0% to 100% criteria and {Y} pay",
   "PTSD (DC 9411) rates 0, 10, 30, 50, 70 or 100% on work and social impairment. {Y} pay runs {plo} to {phi} a month.",
   ["VA rates PTSD on the General Rating Formula for Mental Disorders: 0, 10, 30, 50, 70 or 100%, based on how much your symptoms affect work and social life (38 CFR 4.130).",
    "With depression or anxiety too, you get one mental health rating that covers all of them, not one per diagnosis.",
    "A single condition rated 60% or more meets the TDIU threshold (38 CFR 4.16(a)) if it keeps you from steady work."]),
 "depression": ("Depression VA rating: 0% to 100% and {Y} pay",
   "Major depressive disorder (DC 9434) rates 0 to 100% on the same scale as PTSD. {Y} pay runs {plo} to {phi} a month.",
   ["Depression uses the same General Rating Formula for Mental Disorders as PTSD: 0, 10, 30, 50, 70 or 100% (38 CFR 4.130).",
    "Depression and PTSD together get one combined mental health rating, based on all your symptoms.",
    "Depression is often claimed secondary to chronic pain or another service-connected condition. That needs a medical nexus."]),
 "back-pain": ("Back pain VA rating: 10% to 100% and {Y} pay",
   "Back strain (DC 5237) is rated on forward bending: 10% past 60 degrees, 20% at 31 to 60, 40% at 30 or less. {Y} pay from {plo}.",
   ["Back strain is rated mainly on forward flexion of the lower spine: more than 60 up to 85 degrees is 10%, more than 30 up to 60 is 20%, 30 or less is 40%.",
    "Leg nerve pain from the back (radiculopathy, often sciatica) is rated separately, on top of the back rating.",
    "Describe your flare-ups at the exam. The examiner should estimate how much motion you lose during one."]),
 "degenerative-disc-disease": ("Degenerative disc disease VA rating and {Y} pay",
   "Degenerative disc disease (DC 5242) is rated on spinal motion, 10% to 100%. {Y} pay runs {plo} to {phi} a month.",
   ["Spine conditions are rated on forward flexion of the lower spine: more than 60 up to 85 degrees is 10%, more than 30 up to 60 is 20%, 30 or less is 40%.",
    "With intervertebral disc syndrome (DC 5243) and bed rest prescribed by a doctor, VA can rate on incapacitating episodes instead: at least 6 weeks in the past 12 months is 60%. You get the higher of the two.",
    "Nerve pain into the legs or arms is rated separately from the spine."]),
 "knee-pain": ("Knee pain VA rating: flexion, 0% to 30%, {Y} pay",
   "Limited knee flexion (DC 5260): 45 degrees is 10%, 30 is 20%, 15 is 30%. {Y} pay {plo} to {phi} a month, before the bilateral factor.",
   ["Flexion limited to 45 degrees is 10%, to 30 degrees is 20%, to 15 degrees is 30%. Flexion to 60 degrees is 0%.",
    "Limited straightening (extension, DC 5261) and instability (DC 5257) can each be rated separately on the same knee.",
    "Both knees rated? The bilateral factor adds 10% of the pair's combined value before it joins your other ratings (38 CFR 4.26)."]),
 "knee-instability": ("Knee instability VA rating: 10% to 30% and {Y} pay",
   "Knee instability (DC 5257) rates 10% to 30% on ligament damage and a prescribed cane or brace. {Y} pay {plo} to {phi} a month.",
   ["Instability rates 10% for a sprain or ligament tear causing persistent instability, 20% when an unrepaired or failed-repair tear needs a prescribed cane, crutches, walker or brace, and 30% when both a device and a brace are prescribed.",
    "Instability is rated separately from limited bending, so one knee can carry more than one rating.",
    "Both knees rated? The bilateral factor applies (38 CFR 4.26)."]),
 "ankle": ("Ankle VA rating: 10% or 20% and {Y} pay",
   "Limited ankle motion (DC 5271) rates 10% when moderate and 20% when marked. {Y} pay {plo} to {phi} a month.",
   ["Moderate limitation (less than 15 degrees up or less than 30 degrees down) is 10%. Marked limitation (less than 5 up or less than 10 down) is 20%, the top rating.",
    "A joint with painful motion is entitled to at least the minimum compensable rating (38 CFR 4.59).",
    "Both ankles rated? The bilateral factor applies (38 CFR 4.26)."]),
 "shoulder": ("Shoulder VA rating: 20% to 40% and {Y} pay",
   "Limited shoulder motion (DC 5201) rates 20% to 40%, higher on your dominant arm. {Y} pay {plo} to {phi} a month.",
   ["Motion limited to shoulder level (90 degrees) is 20% on either arm. Midway (45 degrees) is 30% on your dominant arm and 20% on the other. Limited to 25 degrees from your side is 40% dominant, 30% other.",
    "Your dominant arm is rated as the major arm, so the same limitation pays more there.",
    "Both shoulders rated? The bilateral factor applies (38 CFR 4.26)."]),
 "arthritis": ("Arthritis VA rating: how VA rates it and {Y} pay",
   "Degenerative arthritis (DC 5003) is rated on the joint's motion, or 10% to 20% on X-ray findings. {Y} pay {plo} to {phi} a month.",
   ["Arthritis that limits motion is rated under that joint's own code. If the motion loss is too slight to rate, each major joint or group of minor joints with limited motion still gets 10%.",
    "Without limited motion, X-ray evidence in 2 or more major joints or minor joint groups rates 10%, or 20% with occasional incapacitating flare-ups.",
    "Arthritis is often claimed secondary to an old injury in the same joint."]),
 "sleep-apnea": ("Sleep apnea VA rating: 50% with CPAP, and {Y} pay",
   "Sleep apnea (DC 6847) rates 50% when you need a CPAP or other breathing device: {p50} a month in {Y}.",
   ["Needing a CPAP or other breathing device rates 50% under the current criteria (DC 6847).",
    "VA proposed changing this rule in 2022 and 2024. As of November 2026 no final rule has been published, so CPAP still rates 50%.",
    "Sleep apnea is often claimed secondary to PTSD or another service-connected condition. That needs a medical nexus."]),
 "migraines": ("Migraine VA rating: 0% to 50% and {Y} pay",
   "Migraines (DC 8100) rate on prostrating attacks: once every 2 months is 10%, monthly is 30%, very frequent is 50%. {Y} pay {plo} to {phi}.",
   ["Ratings turn on the word prostrating. Attacks averaging once every 2 months are 10%, once a month 30%. Very frequent, completely prostrating, prolonged attacks causing severe economic inadaptability are 50%.",
    "Keep a headache log: the date, how long it lasted and whether you had to lie down. That is the evidence these criteria ask for.",
    "Migraines are often claimed secondary to TBI, neck conditions or PTSD."]),
 "eczema": ("Eczema VA rating: 0% to 60% and {Y} pay",
   "Eczema (DC 7806) rates on skin area or systemic medication: 5 to 20% of skin is 10%, 20 to 40% is 30%, over 40% is 60%. {Y} pay from {plo}.",
   ["5% to under 20% of your body or exposed skin is 10%, 20 to 40% is 30%, more than 40% is 60%.",
    "Systemic drugs such as oral steroids raise the rating: 6 weeks or more in the past 12 months is 30%, constant or near-constant use is 60%.",
    "Photograph your flare-ups. Your skin may be clear on exam day."]),
 "asthma": ("Asthma VA rating: 10% to 100% and {Y} pay",
   "Asthma (DC 6602): daily inhaled medication rates 30%. Otherwise your FEV-1 sets 10% to 100%. {Y} pay {plo} to {phi} a month.",
   ["Daily inhaled or oral bronchodilator therapy, or inhaled anti-inflammatory medication, rates 30% on its own.",
    "Otherwise your breathing test sets the rating: FEV-1 of 71 to 80% predicted is 10%, 56 to 70% is 30%, 40 to 55% is 60%, under 40% is 100%.",
    "Asthma is on the PACT Act presumptive list for veterans with qualifying burn pit and particulate exposure."]),
 "sciatica": ("Sciatica VA rating: 10% to 80% per leg and {Y} pay",
   "Sciatica (DC 8520) rates 10% to 80% per leg by nerve severity, with the bilateral factor if both legs. {Y} pay {plo} to {phi} a month.",
   ["Sciatic nerve involvement rates by severity: mild 10%, moderate 20%, moderately severe 40%, severe with marked muscle atrophy 60%, complete paralysis 80%.",
    "Each leg is rated separately, and when both legs are affected the bilateral factor applies (38 CFR 4.26).",
    "Sciatica from a back condition is rated on top of the back rating."]),
 "hearing-loss": ("Hearing loss VA rating: audiogram rules and {Y} pay",
   "Hearing loss (DC 6100) is rated from your audiogram and speech score, 0% to 100%. Many veterans with hearing aids rate 0%. {Y} pay from {plo}.",
   ["Hearing loss is rated mechanically: your pure tone average at 1000 to 4000 Hz and your Maryland CNC speech score go through Tables VI and VII (38 CFR 4.85).",
    "Many veterans with hearing aids still rate 0%. A 0% service-connected rating still matters, because it can rise as your hearing gets worse.",
    "Tinnitus is a separate 10% claim."]),
 "hypertension": ("Hypertension VA rating: 10% to 60% and {Y} pay",
   "Hypertension (DC 7101): diastolic 100+ or systolic 160+ rates 10%, as does a 100+ history on daily medication. {Y} pay {plo} to {phi}.",
   ["Diastolic readings predominantly 100 or more, or systolic 160 or more, rate 10%. So does a history of diastolic 100 or more that now needs continuous medication.",
    "Higher ratings need diastolic 110 or more or systolic 200 or more (20%), diastolic 120 or more (40%), or 130 or more (60%).",
    "VA confirms hypertension with readings taken two or more times on at least three different days."]),
 "gerd-acid-reflux": ("GERD VA rating: the 2024 criteria and {Y} pay",
   "Since May 19, 2024, GERD (DC 7206) is rated on esophageal stricture criteria, 0% to 80%. {Y} pay {plo} to {phi} a month.",
   ["Since May 19, 2024, GERD has its own code (DC 7206) and is rated on the esophageal stricture criteria (DC 7203). Hiatal hernia (DC 7346, shown below) uses the same criteria.",
    "10% needs a documented stricture that requires daily medication to control trouble swallowing. 30% and up need repeated dilation (stretching) of the esophagus.",
    "GERD is often claimed secondary to medications for other service-connected conditions, such as NSAIDs."]),
 "diabetes": ("Diabetes VA rating: 10% to 100% and {Y} pay",
   "Type 2 diabetes (DC 7913): diet alone is 10%, medication or insulin plus diet is 20%, add activity limits for 40%. {Y} pay {plo} to {phi}.",
   ["Restricted diet alone rates 10%. Insulin or an oral medication plus a restricted diet rates 20%. Add regulation of activities for 40%.",
    "Type 2 diabetes is presumptive for veterans exposed to herbicides such as Agent Orange (38 CFR 3.309(e)).",
    "Complications such as neuropathy are rated separately when they reach a compensable level."]),
 "scars": ("Painful scars VA rating: 10% to 30% and {Y} pay",
   "Painful or unstable scars (DC 7804) rate by count: 1 or 2 is 10%, 3 or 4 is 20%, 5 or more is 30%. {Y} pay {plo} to {phi} a month.",
   ["Painful or unstable scars rate by count under DC 7804: 1 or 2 scars is 10%, 3 or 4 is 20%, 5 or more is 30%.",
    "Deep or large scars and scars of the head, face or neck have their own codes (7800, 7801, 7802).",
    "A scar can be rated in addition to the injury or surgery that caused it."]),
 "tmj": ("TMJ VA rating: 10% to 50% and {Y} pay",
   "TMJ (DC 9905) rates on how far your jaw opens and your diet: 30 to 34 mm is 10%, up to 50% with severe limits. {Y} pay {plo} to {phi}.",
   ["TMJ rates on your maximum jaw opening (inter-incisal range) and diet: 30 to 34 mm is 10%, 21 to 29 mm is 20%. Smaller openings or soft, pureed or liquid diets rate higher, up to 50%.",
    "Limited opening and limited side-to-side motion are not combined; you get the higher rating.",
    "TMJ is often claimed secondary to PTSD-related teeth grinding (bruxism)."]),
}

def ladder(slug, dc):
    src = DATA.get(PAY_LADDER.get(slug, dc), DATA[dc])
    return sorted({int(r["percentage"]) for r in (src.get("rating_criteria") or []) if int(r["percentage"]) > 0})

def fill(t, slug, dc):
    L = ladder(slug, dc)
    vals = {"Y": PAY_YEAR, "plo": money(PAY[L[0]]) if L else "", "phi": money(PAY[L[-1]]) if L else ""}
    for p in L: vals[f"p{p}"] = money(PAY[p])
    return t.format(**vals)

def key_html(slug, dc):
    k = KEY.get(slug)
    if not k: return ""
    lis = "".join(f"<li>{esc(fill(f, slug, dc))}</li>" for f in k[2])
    return f'<div class="keyfacts"><h2>Key facts</h2><ul>{lis}</ul></div>'

def pay_html(slug, dc, fclean):
    L = ladder(slug, dc)
    if not L: return ""
    rows = "".join(f'<tr><td class="pct">{p}%</td><td>{money(PAY[p])}</td></tr>' for p in L)
    note = " Code 7805 itself has no ladder, so this uses painful or unstable scars (DC 7804)." if slug in PAY_LADDER else ""
    bil = " If the same condition is rated on both sides, the bilateral factor raises the combined value." if slug in BILATERAL else ""
    return (f'<h2>{PAY_YEAR} monthly pay at each rating</h2>'
            f'<p>Veteran alone, tax-free, effective {PAY_EFFECTIVE}, if this is your only rating.{note}</p>'
            f'<div class="tbl-wrap"><table class="rt"><thead><tr><th>Rating</th><th>Monthly pay</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p>A spouse or children add to the amount from 30% up: see <a href="/va-disability-pay-rates.html">every rate with dependents</a>. '
            f'With other ratings, VA combines them with its own math, so 30% and 20% make 40%, not 50%.{bil}</p>')

def cond_cta(fclean):
    return (f'<div class="cond-cta"><p><strong>See your own number.</strong> Add {esc(fclean)} to My Claim in VA Ready with your other conditions. '
            f'It shows your combined rating and monthly pay, applies the bilateral factor, and, with Pro, opens the exact criteria for each level before your exam. '
            f'<a href="/index.html#download">Download VA Ready</a>.</p></div>')

KEY_CSS = """
    .keyfacts { background:rgba(212,175,55,.07); border:1px solid rgba(212,175,55,.28); border-radius:12px; padding:4px 18px 6px; margin:18px 0 6px; }
    .keyfacts h2 { margin-top:14px; }
    .keyfacts ul { padding-left:20px; }
    .keyfacts li { margin:6px 0; }
    .cond-cta { border:1px solid rgba(212,175,55,.35); border-radius:12px; padding:12px 18px; margin:22px 0; }
"""

def cond_page(dc, slug, fname, intro):
    c = DATA[dc]
    cn, cfr, bsys = c["condition_name"], c.get("cfr_section") or "", c.get("body_system") or ""
    maxr = c.get("max_rating")
    crit = c.get("rating_criteria") or []
    secs = c.get("secondary_conditions") or []
    notes = c.get("notes")
    url = f"/conditions/{slug}.html"; canon = f"https://vareadyapp.com{url}"
    fclean = re.sub("<.*?>", "", fname)
    nstud = len(STUDIES.get(dc) or [])
    stud_bit = f" Plus {nstud} peer-reviewed studies." if nstud else ""
    lv = "1 rating level" if len(crit) == 1 else f"{len(crit)} rating levels"
    desc = f"{fclean} (diagnostic code {dc}): the {lv} under {cfr}, related conditions, and linked guides.{stud_bit}"
    if slug in KEY: desc = fill(KEY[slug][1], slug, dc)
    desc = desc[:160]
    page_title = fill(KEY[slug][0], slug, dc) if slug in KEY else f"VA rating for {fclean} (DC {dc}): criteria and pay"
    secs_html = ""
    if secs:
        def sec_ref(name):
            n = (name or "").lower()
            for kw, sl in SEC_RULES:
                if kw in n and sl in VALID_SLUGS and sl != slug:
                    return f'<a href="/conditions/{sl}.html">{esc(name)}</a>'
            return esc(name)
        refs = [sec_ref(x) for x in secs[:10]]
        joined = ", ".join(refs[:-1]) + (", and " if len(refs) > 2 else " and ") + refs[-1] if len(refs) > 1 else refs[0]
        secs_html = (f'<h2>Related conditions</h2><p>Conditions often claimed with {prose_name(fclean)}: {joined}.</p>'
                     f'<p>A secondary claim needs a medical nexus linking the condition to a service-connected one.</p>')
    notes_html = f'<h2>Rating notes</h2><p>{esc(notes)}</p>' if notes else ""
    bc_ld = json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"Home","item":"https://vareadyapp.com/"},
        {"@type":"ListItem","position":2,"name":"VA ratings by condition","item":"https://vareadyapp.com/conditions.html"},
        {"@type":"ListItem","position":3,"name":f"VA rating for {fclean}","item":canon}]})
    ev_html, ev_cites = evidence_section(dc, fname, fclean)
    board_html = board_section(dc, fclean)
    art_obj = {"@context":"https://schema.org","@type":"Article",
        "headline":f"VA disability rating for {fclean}","description":desc,"datePublished":"2026-06-07","dateModified":MODIFIED,
        "author":{"@type":"Organization","name":"JDL Software LLC"},"publisher":{"@type":"Organization","name":"VA Ready"},
        "mainEntityOfPage":canon,"inLanguage":"en-US"}
    if ev_cites: art_obj["citation"] = ev_cites
    art_ld = json.dumps(art_obj)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(page_title)} | VA Ready</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a0f1a">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#F3F5F9">
<meta name="color-scheme" content="dark light">
<link rel="canonical" href="{canon}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="VA Ready">
<meta property="og:title" content="VA disability rating for {fclean} (DC {dc})">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="https://vareadyapp.com/logo.png">
<meta name="twitter:card" content="summary">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<script type="application/ld+json">{bc_ld}</script>
<script type="application/ld+json">{art_ld}</script>
<style>{CSS}{BOARD_CSS if board_html else ""}{KEY_CSS}</style>
<script src="/theme-init.js"></script>
<link rel="stylesheet" href="/theme.css">
<script defer src="/theme-toggle.js"></script>
</head>
<body>
{NAV}
<div class="wrap">
    <div class="crumb"><a href="/index.html">Home</a> / <a href="/conditions.html">VA ratings by condition</a> / {esc(fclean)}</div>
    <h1>VA disability rating for {fname}</h1>
    <p class="lede">{intro}</p>
    <div class="meta">Diagnostic code {dc} &middot; {esc(cfr)} &middot; {esc(bsys)} &middot; {max_label(c)}</div>
    {key_html(slug, dc)}
    <article>
        <h2>Rating criteria</h2>
        {rating_table(crit)}
        {pay_html(slug, dc, fclean)}
        {cond_cta(fclean)}
        {notes_html}
        {secs_html}
        <h2>Related guides</h2>
        <ul>
            <li><a href="/guides/c-and-p-exam-preparation.html">C&amp;P exam preparation</a></li>
            <li><a href="/guides/nexus-letters.html">Nexus letters</a></li>
            {('<li><a href="/guides/secondary-service-connection.html">Secondary service connection</a></li>' if secs else '')}
        </ul>
    </article>{board_html}
    {ev_html}
    <div class="btns page-cta"><a href="/va-disability-calculator.html" class="btn">Estimate your combined rating</a><a href="/states.html" class="btn ghost">Veterans benefits by state</a></div>
    {APP_CTA}
    {DISCLAIMER}
</div>
{FOOTER}
</body>
</html>"""

# write pages
for dc, slug, fname, intro in META:
    if dc not in DATA: continue
    open(os.path.join(COND_DIR, slug + ".html"), "w").write(cond_page(dc, slug, fname, intro))

# hub
def hub():
    rows = "".join(
        f'<tr><td><a href="/conditions/{slug}.html">{esc(re.sub("<.*?>","",fname))}</a></td><td>{dc}</td>'
        f'<td class="pct">{esc(max_label(DATA[dc], ""))}</td><td>{len(STUDIES.get(dc) or []) or ""}</td></tr>'
        for dc, slug, fname, intro in META if dc in DATA)
    table = ('<div class="tbl-wrap"><table class="rt"><thead><tr><th>Condition</th><th>Diagnostic code</th>'
             f'<th>Highest rating</th><th>Studies</th></tr></thead><tbody>{rows}</tbody></table></div>')
    n_top = sum(1 for dc, *_ in META if dc in DATA)  # featured count, kept in sync with the grid
    desc = "VA disability ratings for the most-claimed conditions: tinnitus, PTSD, back pain, sleep apnea, migraines, hearing loss, and more. Rating criteria, diagnostic codes, and how to claim each."
    bc = json.dumps({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"Home","item":"https://vareadyapp.com/"},
        {"@type":"ListItem","position":2,"name":"VA ratings by condition","item":"https://vareadyapp.com/conditions.html"}]})
    items = json.dumps({"@context":"https://schema.org","@type":"ItemList","itemListElement":[
        {"@type":"ListItem","position":i+1,"url":f"https://vareadyapp.com/conditions/{slug}.html","name":f"VA rating for {re.sub('<.*?>','',fname)}"}
        for i,(dc,slug,fname,intro) in enumerate(META) if dc in DATA]})
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>VA disability ratings by condition: the most-claimed conditions | VA Ready</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large"><meta name="theme-color" media="(prefers-color-scheme: dark)" content="#0a0f1a">
<meta name="theme-color" media="(prefers-color-scheme: light)" content="#F3F5F9">
<meta name="color-scheme" content="dark light">
<link rel="canonical" href="https://vareadyapp.com/conditions.html">
<meta property="og:type" content="website"><meta property="og:site_name" content="VA Ready">
<meta property="og:title" content="VA disability ratings by condition"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="https://vareadyapp.com/conditions.html"><meta property="og:image" content="https://vareadyapp.com/logo.png">
<meta name="twitter:card" content="summary"><link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
<script type="application/ld+json">{bc}</script>
<script type="application/ld+json">{items}</script>
<style>{CSS}</style>
<script src="/theme-init.js"></script>
<link rel="stylesheet" href="/theme.css">
<script defer src="/theme-toggle.js"></script>
</head>
<body>
{NAV}
<div class="wrap">
    <div class="crumb"><a href="/index.html">Home</a> / VA ratings by condition</div>
    <h1>VA disability ratings by condition</h1>
    <p class="lede">Rating tables for the {n_top} conditions veterans claim most, with diagnostic codes, secondary conditions, and the peer-reviewed studies linked to each. Criteria are summarized from 38 CFR Part 4.</p>
    <p class="lede">The <a href="/conditions/tinnitus.html#board-cases">tinnitus</a>, <a href="/conditions/ptsd.html#board-cases">PTSD</a>, <a href="/conditions/back-pain.html#board-cases">back pain</a>, <a href="/conditions/knee-pain.html#board-cases">knee pain</a> and <a href="/conditions/sleep-apnea.html#board-cases">sleep apnea</a> pages also show what helped and hurt in real Board of Veterans&rsquo; Appeals decisions, with the decision numbers.</p>
    <div class="hub-sec"><h2>Most-claimed conditions</h2>{table}</div>
    <p class="trustline">More from VA Ready: <a href="/states.html">Veterans benefits by state</a> &middot; <a href="/guides.html">VA claim guides</a> &middot; <a href="/mos.html">VA disability by MOS</a> &middot; <a href="/va-disability-calculator.html">Combined-rating calculator</a></p>
    {APP_CTA}
    {DISCLAIMER}
</div>
{FOOTER}
</body>
</html>"""
open(os.path.join(SITE, "conditions.html"), "w").write(hub())

# merge into sitemap.xml (add hub + condition pages if missing)
sp = os.path.join(SITE, "sitemap.xml")
xml = open(sp).read()
new = []
for u,p in [("https://vareadyapp.com/conditions.html","0.8")] + \
           [(f"https://vareadyapp.com/conditions/{slug}.html","0.7") for dc,slug,fname,intro in META if dc in DATA]:
    if u not in xml:
        new.append(f'  <url>\n    <loc>{u}</loc>\n    <lastmod>2026-06-07</lastmod>\n    <priority>{p}</priority>\n  </url>')
if new:
    xml = xml.replace("</urlset>", "\n".join(new) + "\n</urlset>")
    open(sp, "w").write(xml)

print(f"generated {len([1 for dc,_,_,_ in META if dc in DATA])} condition pages + hub; sitemap +{len(new)} urls")
