#!/usr/bin/env python3
"""Regenerates static HTML (home table rows, JSON-LD, FAQ, per-tool pages, sitemap) from data.json.
Run after editing data.json:  python3 build.py"""
import json, re, html, os
E=lambda s: html.escape(str(s if s is not None else ""), quote=True)
D=json.load(open("data.json")); T=D["tools"]; FX=D["fx"]
SITE="https://freetierwatch.co.uk"
def slug(n): return re.sub(r"[^a-z0-9]+","-",n.lower()).strip("-")
def month(d):
    import datetime; return datetime.date.fromisoformat(d).strftime("%b %Y")
# Slack community invite link: set SLACK_URL below to the real invite link, then run python3 build.py (updates homepage + every tool page)
SLACK_URL="https://join.slack.com/t/freetierwatch/shared_invite/zt-4d77sa07r-CooNgl_Mz9D2nqJ7LMoqKg"  # <- the only place to change
SLACK_TEXT="Join the free FreeTierWatch Slack community"
SLACK_P=f'<!--slack--><p class="slack"><a href="{SLACK_URL}" target="_blank" rel="noopener">{SLACK_TEXT}</a></p><!--/slack-->'
SLACK_SPAN=f'<!--slack--><span class="slack"><a href="{SLACK_URL}" target="_blank" rel="noopener">{SLACK_TEXT}</a></span><!--/slack-->'
BEEHIIV='<script async src="https://subscribe-forms.beehiiv.com/v3/loader.js" data-beehiiv-form="9023118a-54b2-4146-827a-5ed26d0013e0"></script>'
# Newsletter signup copy (one wording everywhere). SIGNUP = compact box after the main table/summary;
# NEWS_BOX = the same box plus the Slack link (guide page). DL = the line under the form.
GUIDE_SLUG="free-builder-guide"
CS_PDF="/downloads/free-plan-cheat-sheet.pdf"  # the cheat sheet; /cheatsheet.pdf holds the same bytes for old links
# downloads/cheat-sheet.json is written by `python3 build.py --pdf` and describes the PDF that's live.
CS_META=json.load(open("downloads/cheat-sheet.json")) if os.path.exists("downloads/cheat-sheet.json") else {"edition":"2026-11-16","tools":18,"pages":2,"checked_from":"2026-11-16","checked_to":"2026-11-16","since":"2026-11-16"}
NEWS_P=f'<p>One short email every Monday when a free plan or price changes, plus a {CS_META["pages"]}-page PDF of what {CS_META["tools"]} AI app builders give you free. Unsubscribe any time.</p>'
DL='<p class="note">The PDF link comes in your welcome email. <a href="/cheat-sheet/">See what\'s in it</a>.</p>'
def signup(head="Get the free plan cheat sheet and weekly changes"):
    return f'<!--signup--><section class="box signup" id="signup"><h2>{E(head)}</h2>{NEWS_P}\n<div class="form">{BEEHIIV}</div>\n{DL}</section><!--/signup-->'
SIGNUP=signup()
NEWS_BOX=f'{SIGNUP}\n<section class="box">{SLACK_P}</section>'
# Pages that already show SIGNUP near the top get only the Slack link at the bottom (hub #293: one sign-up form per page).
SLACK_BOX=f'<!--slackbox--><section class="box">{SLACK_P}</section><!--/slackbox-->'
# Tables stack into cards on phones (site.css); the last pass below adds each cell's column name.
WRAP='<div class="wrap">'
# US$ price text: whole dollars as "25", others with 2 decimals ("17.50", "19.99")
def U(x): return str(int(x)) if float(x).is_integer() else f"{x:.2f}"
# £ for a tool's paid plan. Most tools: "$25 (about £19.44)", converted at the FX rate. Tools that publish their own
# UK price (gbp_native, other than Google, whose wording is unchanged) show that price instead: "£22.00 (Lovable's UK price; $25 in the US)".
def own_uk(t): return bool(t.get("gbp_native")) and not t["tool"].startswith("Google")
def pr(t):
    if own_uk(t): return f'£{t["paid_gbp"]:.2f} ({t["tool"]}\'s UK price; ${U(t["paid_usd"])} in the US)'
    return f'${U(t["paid_usd"])} (about £{t["paid_gbp"]:.2f})'
def pm(t): return f'£{t["paid_gbp"]:.2f}/month (UK price)' if own_uk(t) else f'about £{t["paid_gbp"]:.2f}/month'
def free_txt(t): return "Unclear (not shown on the pricing page when checked)" if t["free"]=="unclear" else t["free"]
# Meta description <= 160 chars (search engines cut longer ones). Use the full line if it fits,
# else the first part of the free plan and the paid plan name, else just the paid plan.
def tool_desc(t):
    full=f'{t["tool"]} free plan: {free_txt(t)}. Cheapest paid: {t["paid_plan"]}, {pr(t)}/month. Checked {t["checked"]}.'
    if len(full)<=160: return full
    plan=re.split(r",| \(",t["paid_plan"])[0]
    parts=[s.strip() for s in re.split(r";|, (?![^(]*\))",free_txt(t).rstrip("."))]
    best=f'{t["tool"]} free plan explained, plus the cheapest paid plan ({plan}, {pm(t)}). Checked {t["checked"]}.'
    for n in range(1,len(parts)+1):
        free=", ".join(parts[:n])
        for paid in (f'{plan}, {pm(t)}', f'{plan}, {pr(t)}/month'):
            d=f'{t["tool"]} free plan: {free}. Cheapest paid: {paid}. Checked {t["checked"]}.'
            if len(d)<=160 and len(d)>len(best): best=d
    return best
# Billing: "annual" = the price shown is a yearly plan's monthly equivalent, paid upfront for the year.
def billing_note(t):
    if t.get("billing")!="annual": return "Billed monthly"
    up_gbp=t["paid_gbp"]*12 if t.get("gbp_native") or t["tool"]=="Google AI Studio" else t["paid_usd"]*12*FX["usd_gbp"]
    return f'Monthly equivalent of a yearly plan: ${U(t["paid_usd"]*12)} (about £{up_gbp:.2f}) paid upfront'
# "Can I publish for free?": short answer + text + source, checked separately from the free plan line
def pub_txt(t):
    P=t.get("publish")
    return f'{P["answer"]}. {P["text"]} Checked {P["checked"]}.' if P else ""
def pub_html(t,label=True):
    P=t.get("publish")
    if not P: return ""
    lab="Publish free? " if label else ""
    return f'{lab}<strong>{E(P["answer"])}</strong>: {E(P["text"])} <a href="{E(P["source"])}" target="_blank" rel="noopener">source</a>'
def ticket(x): a,b=f"{x:.2f}".split("."); return f'<span class="ticket">£{a}<small>.{b}</small></span>'
def row(t):
    f='<span class="unclear">Unclear</span>' if t["free"]=="unclear" else E(t["free"])
    # aff_url (optional) = affiliate link; marked sponsored and labelled in the row. The About section carries the disclosure.
    visit=(f'Affiliate link: <a href="{E(t["aff_url"])}" rel="sponsored nofollow noopener" target="_blank">visit {E(t["tool"])}</a>' if t.get("aff_url")
           else f'<a href="{E(t["url"])}" rel="nofollow noopener" target="_blank">Visit {E(t["tool"])}</a>')
    P=t.get("publish"); ans=P["answer"] if P else "Not stated"
    pub=f'<span class="pub {({"Yes":"yes","No":"no"}).get(ans,"")}">{E(PUB_LABEL.get(ans,ans))}</span>'
    more=(f'<p>{pub_html(t)}</p>' if P else "")+(f'<p>{E(t["note"])}</p>' if t["note"] else "")
    return (f'<tr data-tool="{E(t["tool"])}" data-price="{t["paid_gbp"]}" data-pub="{E(ans)}" data-kind="{"code" if t["tool"] in CODE else "app"}">'
            f'<td><a class="name" href="/{slug(t["tool"])}/">{E(t["tool"])}<span class="vh"> free plan details</span></a><div class="note">{visit}</div></td>'
            f'<td><p>{f}</p>'+(f'<details><summary>Limits and details</summary>{more}</details>' if more else "")+'</td>'
            f'<td>{pub}</td><td>{ticket(t["paid_gbp"])}<div class="note">a month (US${U(t["paid_usd"])})<br>{E(t["paid_plan"])}<br><strong>{E(billing_note(t))}</strong></div></td>'
            f'<td class="note">Checked {dlong(t["checked"])} <a href="{E(t["source"])}" target="_blank" rel="noopener">Official prices</a></td></tr>')
PUB_LABEL={"Yes":"Publish free","No":"Can't publish free","Not stated":"Publishing not stated","No hosting":"No hosting"}
CODE=["Cursor","Windsurf","GitHub Copilot","Kiro","Google Antigravity"]
def dlong(d):
    import datetime; x=datetime.date.fromisoformat(d); return f"{x.day} {x.strftime('%b %Y')}"
rows="".join(row(t) for t in sorted(T,key=lambda t:t["tool"].lower()))
fxline=f'£ prices converted at 1 USD = {FX["usd_gbp"]} GBP (mid-market, {E(FX["date"])}, <a href="{E(FX["source"])}">source</a>), except where a tool publishes its own UK price. Prices exclude VAT unless stated.'
LOG=sorted(D["changelog"],key=lambda c:c["date"],reverse=True)  # newest first; data.json keeps adding at the end
def log_li(c): return f'<li><strong>{E(c["tool"])}</strong>, {dlong(c["date"])}: {E(c["change"])} '+(f'<a href="{E(c["source"])}">source</a>' if c["source"] else "")+'</li>'
import datetime
_latest=datetime.date.fromisoformat(LOG[0]["date"]); WEEK=[c for c in LOG if (_latest-datetime.date.fromisoformat(c["date"])).days<7]
def log_ul(L): return '<ul class="log">'+"".join(log_li(c) for c in L)+'</ul>'
WEEK_BOX=(f'<section id="week"><h2>What changed this week</h2><p class="note">Logged in the 7 days to {dlong(LOG[0]["date"])}.</p>{log_ul(WEEK[:3])}'
          +(f'<details><summary>Show {len(WEEK)-3} more</summary>{log_ul(WEEK[3:])}</details>' if len(WEEK)>3 else "")+'</section>')
# £ text for a US$ amount at the current rate in data.json, e.g. G(20) -> "£15.39" (so an FX update never leaves stale £ figures)
def G(usd): return f"£{usd*FX['usd_gbp']+1e-9:,.2f}"  # the tiny add makes exact half pennies round up, matching paid_gbp
by={t["tool"]:t for t in T}; cheap=min(T,key=lambda t:t["paid_gbp"]); checked=max(t["checked"] for t in T)
# Hand-written FAQ answers that replace the generated "Is X free?" answer (used on every page that shows it).
# Replit: Starter closed to new builders (docs.replit.com, Nov 2026) and to existing accounts per Replit Support on r/replit (4 Dec 2026); docs.replit.com still describes Starter for existing users, without the free published app or Lite build (checked 22 Dec 2026).
FAQ_OVERRIDE={"Replit":"No, not any more. Replit Support said on 4 Dec 2026 that the Starter plan is no longer available for existing accounts, and the 3-day Core trial is the only way in for eligible new builders. Replit also said personal projects on accounts without a paid subscription are scheduled for deletion under its retention policy (no date given); you can still view files read-only and export them (Settings > Workspace overview > Export Apps; the emailed link expires after 7 days). Replit's own docs have not caught up yet. Checked "+by["Replit"]["checked"]+"."}
# Lovable (hub #297): free-plan facts from docs.lovable.dev/introduction/subscription-plans and the lovable.dev/pricing FAQ.
LOV_CHK=dlong(by["Lovable"]["checked"])
FAQ_OVERRIDE["Lovable"]=(f"Yes. Lovable's free plan gives 5 build credits a day, up to 30 a month, plus 20 Cloud credits and 1 connector credit a month, "
    f"with unlimited workspace members. Apps publish on a lovable.app address; a custom domain needs a paid plan. Pro is £22 a month on Lovable's UK pricing page ($25 in the US). Checked {LOV_CHK}.")
# Emergent (hub #370, Caroline's OK 28 Dec 2026)
FAQ_OVERRIDE["Emergent"]="Yes, but only to try. You get 10 credits on your first day. They're one-off and don't refresh each month."
PUB_OVERRIDE={"Emergent":"No. Emergent's help centre says publishing to a live URL needs a paid Publish of at least 50 credits."}
# Short free-plan text for the home "best free plan" FAQ answer (falls back to the full free text)
FREE_SHORT={"Replit":"No free plan now (Starter closed, 3-day Core trial instead)"}
# "Checked" wording for a group of tools: one date if they match, else the usual date plus the odd ones out
def chk_txt(ts,sep=" ("):
    from collections import Counter
    c=Counter(t["checked"] for t in ts); main=max(c,key=lambda d:(c[d],d)); odd=[t for t in ts if t["checked"]!=main]
    if not odd: return main
    return main+sep+", ".join(f'{t["tool"]} checked {t["checked"]}' for t in odd)+(")" if sep==" (" else "")
def faqa(name):
    t=by[name]
    if name in FAQ_OVERRIDE: return FAQ_OVERRIDE[name]
    if t["free"]=="unclear": return f'Unclear. When we last checked ({t["checked"]}), {name}\'s pricing page did not show free plan details. Its cheapest paid plan is {t["paid_plan"]} at {pr(t)} a month.'
    return f'Yes, {name} has a free plan: {t["free"]}. The cheapest paid plan is {t["paid_plan"]} at {pr(t)} a month. Checked {t["checked"]}.'
faq=[("Which AI app builder has the best free plan?",
      "It depends what you are building. As of "+chk_txt(T)+": "+"; ".join(f'{t["tool"]}: {FREE_SHORT.get(t["tool"],free_txt(t))}' for t in T if t["free"]!="unclear")+". Compare them in the table above."),
     ("Which AI app builder is cheapest to upgrade?",
      f'{cheap["tool"]} has the lowest cheapest paid plan in our table: {cheap["paid_plan"]} at {pr(cheap)} a month.'+(f' Note: {cheap["note"]}' if cheap["note"] else "")),
     ("Is Lovable free?",faqa("Lovable")),("Is Bolt.new free?",faqa("Bolt.new")),("Is Replit free?",faqa("Replit"))]
CMP=["Lovable","Bolt.new","Replit"]; CMP_SLUG="lovable-vs-bolt-vs-replit"
CODE=["Cursor","Windsurf","GitHub Copilot","Kiro","Google Antigravity"]; CODE_SLUG="free-ai-coding-tools"
FB_SLUG="firebase-studio-alternatives"
FB_LINK=f'<p><a href="/{FB_SLUG}/">Firebase Studio is closing: free alternatives compared</a></p>'
CODE_LINK=f'<p><a href="/{CODE_SLUG}/">Compare free AI coding tools: Cursor, Windsurf, GitHub Copilot, Kiro and Antigravity</a></p>'
faqhtml=('<section id="faq"><h2>FAQ</h2>'+"".join(f'<h3>{E(q)}</h3><p>{E(a)}</p>' for q,a in faq)
         +f'<p><a href="/{CMP_SLUG}/">Compare Lovable, Bolt and Replit side by side</a></p>'+CODE_LINK+FB_LINK+'<p><a href="/google-antigravity/">Is Google Antigravity free? Pricing in £</a> · <a href="/emergent/">Is Emergent free? Free credits and price in £</a> · <a href="/google-ai-studio/">Is Google AI Studio free? Free quota and price in £</a></p>'+f'<p><a href="/{GUIDE_SLUG}/">Free guide: which free AI app builder should I pick?</a></p></section>')
# Machine-readable modified date for og:type=article pages (Ahrefs "Article page missing machine-readable dates", hub #297)
def amod(d): return f'<meta property="article:modified_time" content="{d}">'
def jsonld(x): return '<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False).replace("</","<\\/")+'</script>'
def faqld(qa): return {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in qa]}
def gbpa(t):
    p=f'{t["tool"]}\'s cheapest paid plan is {t["paid_plan"]} at {pr(t)} a month'
    # Google's own UK prices (Google AI Studio, or any tool with "gbp_native": true) are not conversions
    if own_uk(t): return f'{p}. £{t["paid_gbp"]:.2f} is {t["tool"]}\'s own UK price, not a conversion. Checked {t["checked"]}.'
    if t.get("gbp_native") or t["tool"]=="Google AI Studio": return f'{p}. £{t["paid_gbp"]:.2f} is Google\'s own UK price, not a conversion. Checked {t["checked"]}.'
    return f'{p}, converted at 1 USD = {FX["usd_gbp"]} GBP on {FX["date"]}. Checked {t["checked"]}.'
ALPHA=sorted(T,key=lambda t:t["tool"].lower())
def others(t,n=4):
    i=ALPHA.index(t); return [ALPHA[(i+k)%len(ALPHA)] for k in range(1,n+1)]
ld=[{"@context":"https://schema.org","@type":"WebSite","name":"FreeTierWatch","url":SITE+"/","inLanguage":"en-GB",
     "description":"Independent, dated tracker of free plans and cheapest paid plans for AI app builders, with prices in GBP."},
    {"@context":"https://schema.org","@type":"WebPage","name":"AI app builder free plans and prices in £","url":SITE+"/","dateModified":checked,
     "isPartOf":{"@type":"WebSite","name":"FreeTierWatch","url":SITE+"/"}},
    {"@context":"https://schema.org","@type":"ItemList","name":"AI app builder free plans and prices in £","itemListElement":
     [{"@type":"ListItem","position":i+1,"name":t["tool"],"url":f'{SITE}/{slug(t["tool"])}/'} for i,t in enumerate(T)]},
    {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":a}} for q,a in faq]}]
ldhtml="".join('<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False).replace("</","<\\/")+'</script>' for x in ld)
OG=('<meta property="og:image" content="https://freetierwatch.co.uk/og.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
    '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="https://freetierwatch.co.uk/og.png">')
LIST_JS='''<script>
const tb=document.querySelector("#t tbody"),bs=[...document.querySelectorAll(".tools button")],n=document.querySelector("#count");
bs.forEach(b=>b.onclick=()=>{bs.forEach(x=>x.setAttribute("aria-pressed",x==b));let c=0;[...tb.rows].forEach(r=>{const s=!b.dataset.k||r.dataset[b.dataset.k]==b.dataset.v;r.hidden=!s;c+=s});n.textContent=c+" tools shown"});
document.querySelector("#sort").onchange=e=>[...tb.rows].sort((a,b)=>e.target.value=="price"?a.dataset.price-b.dataset.price:a.dataset.tool.localeCompare(b.dataset.tool)).forEach(r=>tb.appendChild(r));
</script>'''
# --- home (whole page from this template; styles live in site.css and are inlined into every page)
css="<style>\n"+open("site.css").read()+"</style>"
_wk=list(dict.fromkeys(c["tool"] for c in WEEK if c["tool"]!="FreeTierWatch"))
_ny=sum((t.get("publish") or {}).get("answer")=="Yes" for t in T); _nc=sum(t["tool"] in CODE for t in T)
h=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name='impact-site-verification' value='666c5b6d-a58e-47b1-9a79-c74ea564dafc'><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FreeTierWatch – AI app builder free plans & prices in £</title>
<meta name="description" content="Independent, dated tracker of free plans and cheapest paid plans for AI app builders like Lovable, Bolt, v0, Replit and Cursor, with prices in GBP.">
<link rel="canonical" href="https://freetierwatch.co.uk/">
<meta property="og:title" content="FreeTierWatch – AI builder free plans in £"><meta property="og:description" content="What every AI app builder gives you free today, and what it costs in pounds. Checked and dated.">
<meta property="og:type" content="website"><meta property="og:url" content="https://freetierwatch.co.uk/">
<!--og-->{OG}<!--/og--><!--ld-->{ldhtml}<!--/ld-->
{css}</head><body>
<div class="hero"><div class="hero-in"><div><h1>AI app builder free plans, and what they cost in £</h1>
<p class="sub">See what {len(T)} AI app builders and coding tools give you for free today, and the cheapest paid plan in pounds. Every row checked and dated.</p>
<p><a href="/{GUIDE_SLUG}/">Help me pick a free builder</a> or <a href="#compare">compare them all</a></p></div>
{SIGNUP}</div></div>
<main>
<section class="full" id="compare"><h2>Compare {len(T)} free plans</h2>
<p class="note">{"Updated this week: "+E(", ".join(_wk))+'. <a href="#week">See what changed</a>' if _wk else ""}</p>
<div class="tools"><button aria-pressed="true">All {len(T)}</button><button aria-pressed="false" data-k="pub" data-v="Yes">Publish free ({_ny})</button><button aria-pressed="false" data-k="kind" data-v="app">App builders ({len(T)-_nc})</button><button aria-pressed="false" data-k="kind" data-v="code">Coding tools ({_nc})</button>
<label>Sort by <select id="sort"><option value="tool">A to Z</option><option value="price">Cheapest paid plan</option></select></label></div>
<p class="vh" id="count" role="status"></p>
<table id="t"><thead><tr><th>Tool</th><th>Free plan</th><th>Publish free?</th><th>Cheapest paid plan</th><th>Checked</th></tr></thead><tbody>{rows}</tbody></table>
<p class="note" id="fx">{fxline}</p>
<p><a class="jump" href="#signup">Email me when one of these changes</a></p></section>
{WEEK_BOX}
<p class="note">Know a tool we're missing? <a href="https://github.com/cazzam15/freetierwatch/issues/new?title=Suggest+a+tool:+&amp;body=Tool+name:%0AWebsite:%0AFree+plan+details:%0A" target="_blank" rel="noopener">Suggest it</a> (free GitHub account) or <a href="mailto:hello@freetierwatch.co.uk?subject=FreeTierWatch%20tool%20suggestion">email me</a>.</p>
<aside class="box"><p class="note">Sponsored</p><p><a href="https://clutvi.com" target="_blank" rel="sponsored nofollow noopener"><strong>Clutvi</strong></a>: score your TikTok or Reels idea out of 100 before you film, then get a ready-to-post caption.</p></aside>
<section id="changelog"><h2>Changelog</h2><details><summary>Show all {len(LOG)} entries, newest first</summary>{log_ul(LOG)}</details></section>
{faqhtml}
<section><h2>About</h2><p>FreeTierWatch is an independent site run by Caroline (<a href="https://x.com/CaroBuildsUK">@CaroBuildsUK</a>), a non-developer learning to build with AI in the UK. It isn't affiliated with any of the tools listed. Some links may be affiliate links: if you sign up through one, I may earn a commission at no extra cost to you. That never changes what's in the table. I use AI tools to help research and write this site, and I check every row before it's published. Prices change often, so check the official page (linked in each row) before you pay. Spotted something out of date? Tell me on X.</p></section>
{SLACK_BOX}</main>
<footer class="note">Know a tool we're missing? <a href="https://github.com/cazzam15/freetierwatch/issues/new?title=Suggest+a+tool:+&amp;body=Tool+name:%0AWebsite:%0AFree+plan+details:%0A" target="_blank" rel="noopener">Suggest it</a> (free GitHub account) or <a href="mailto:hello@freetierwatch.co.uk?subject=FreeTierWatch%20tool%20suggestion">email me</a>.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
{LIST_JS}<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
'''
open("index.html","w").write(h)
# Optional extra content for single tool pages (title/desc override, extra HTML under the main box, extra FAQs).
# Other tool pages are unchanged. Antigravity facts from antigravity.google/pricing and Google's UK plans page (check date from data.json).
AG_SRC="https://antigravity.google/pricing"; GOO_UK="https://one.google.com/intl/en_gb/about/google-ai-plans/"
AIS_LINK='<p><a href="/google-ai-studio/">Is Google AI Studio free?</a></p>'  # hub #369: internal link to /google-ai-studio/
TOOL_EXTRA={"Google Antigravity":{
 "rel":AIS_LINK,
 # Title retitled 21 Dec 2026 (hub #339); the H1 keeps the old wording on purpose.
 "title":"Google Antigravity pricing: free tier limits, Pro £18.99 a month",
 "h1":"Google Antigravity Pricing UK: Free Plan, Pro £18.99 a Month",
 "lead_h2":"Google Antigravity pricing and free tier limits",
 "desc":"Google Antigravity is free on the Individual plan. More quota costs £18.99 a month (Google AI Pro) or from £79.99 (Ultra). UK prices checked "+dlong(by["Google Antigravity"]["checked"])+".",
 "lead":"Yes, Google Antigravity is free. The Individual plan costs £0 and includes the app, CLI, IDE extensions and Python SDK, with a weekly agent quota and two models, Gemini Helium and Gemini Hydrogen. For more quota and models you pay for a Google AI plan: Pro is £18.99 a month in the UK and Ultra starts at £79.99.",
 "html":(f'<section class="box"><h2>Antigravity plans</h2>'
  '<style>.nosort th{cursor:auto}.nosort th:after{content:none}</style>'+WRAP+'<table class="nosort"><thead><tr><th>Plan</th><th>UK price</th><th>What you get in Antigravity</th></tr></thead><tbody>'
  '<tr><td>Individual (free)</td><td>£0</td><td>App, CLI, IDE extensions and Python SDK; parallel background agents, subagents, browser use and scheduled tasks; baseline agent quota refreshed weekly; Gemini Helium and Gemini Hydrogen (Gemini 4 Hydrogen only on 15 Dec; the other four models were removed on 30 Nov 2026)</td></tr>'
  '<tr><td>Google AI Pro</td><td>£18.99/month</td><td>Generous agent quota refreshed every 5 hours and higher weekly limits; /boost deep reasoning, multi-agent teamwork, Remote Control; Gemini Neon, Gemini Carbon, Gemini Helium and Gemini Hydrogen, and Claude Sonnet/Opus 5.5; optional AI credit overages</td></tr>'
  '<tr><td>Google AI Ultra</td><td>from £79.99/month (Ultra 20x £189.99)</td><td>Highest agent quota refreshed every 5 hours; flagship Gemini Neon and Gemini Carbon; full access to third-party partner models and AI credit overages</td></tr>'
  '</tbody></table></div>'
  f'<p class="note">Sources: <a href="{AG_SRC}" target="_blank" rel="noopener">Antigravity pricing</a> (what each plan includes) and <a href="{GOO_UK}" target="_blank" rel="noopener">Google AI plans (UK)</a> (UK prices). Checked '+dlong(by["Google Antigravity"]["checked"])+'.</p>'
  '<p>There is no separate Antigravity subscription. The free Individual plan is the starting point, and higher limits come with a Google AI plan: Google AI Pro at £18.99/month or Google AI Ultra from £79.99/month in the UK. Google\'s pricing page says Google AI Pro and Ultra plans require a personal Google Account, so Workspace work accounts can\'t use them; work accounts can pay as you go through Google Cloud or use Gemini Enterprise instead.</p>'
  f'<p><a href="/{CODE_SLUG}/">Compare free AI coding tools</a> · <a href="/{FB_SLUG}/">Firebase Studio is closing: free alternatives</a></p></section>'),
 "qa":[("How much does Google Antigravity cost?","£0 on the free Individual plan. For higher limits and more models you need a Google AI plan: Google AI Pro at £18.99 a month, or Google AI Ultra at £79.99 (5x) or £189.99 (20x) a month. These are Google's own UK prices, checked "+dlong(by["Google Antigravity"]["checked"])+". In the US, Pro is $19.99 a month."),
       ("What changed on the free plan on 30 November 2026?","Google removed Gemini 3.8 Flash, Claude Sonnet 4.6, Claude Opus 4.6 and GPT-OSS-120b from the free Individual plan. Checked again on "+dlong(by["Google Antigravity"]["checked"])+", the free plan lists two models, Gemini Helium and Gemini Hydrogen. Higher limits come with Google AI Pro (£18.99 a month in the UK)."),
       ("Is there a separate Antigravity subscription?","No. Higher Antigravity limits come with a Google AI plan: Google AI Pro (£18.99/month in the UK) or Google AI Ultra (from £79.99/month in the UK)."),
       ("Can I use Antigravity Pro with a work Google account?","No. Google says Google AI Pro and Ultra plans require a personal Google Account, so Workspace work accounts can't use them. Work accounts can pay as you go through Google Cloud or use Gemini Enterprise instead.")]},
 # Windsurf renamed to Devin Desktop (devin.ai/desktop, checked 30 Nov 2026); keep the /windsurf/ URL for "windsurf pricing" searches.
 # Emergent: SEO quick win approved 30 Nov 2026 (hub #223); meta description and FAQ from hub #370 (Caroline's OK 28 Dec 2026). Figures from emergent.sh/pricing and help.emergent.sh, checked 29 Dec 2026.
 "Emergent":{
 "title":"Is Emergent free? Free credits, publishing and price in £",
 "desc":f"Is Emergent free? You get 10 one-off credits on day one, not monthly. Standard is $20/mo (about {G(20)}) for 100 credits. Free can't publish a live app.",
 "lead":f"Yes, Emergent is free to start: you get 10 credits on your first day. The cheapest paid plan, Standard, costs $20 a month (about {G(20)}), or $17 a month billed yearly (about {G(17)}), with 100 credits. Your free credits won't cover publishing a live app, which Emergent says takes at least 50 credits.",
 "qa":[("How much does Emergent cost?",f"Free gives 10 credits on your first day. Standard costs $20 a month (about {G(20)}), or $17 a month billed yearly (about {G(17)}), with 100 credits. Pro costs $200 a month (about {G(200)}), or $167 a month billed yearly (about {G(167)}). Checked {dlong(by["Emergent"]["checked"])}."),
       ("Is Emergent cheaper if I pay yearly?",f"Yes. Standard is $20 a month billed monthly or $17 a month billed yearly, with 100 credits. You can also buy extra credits. Checked {dlong(by["Emergent"]["checked"])}."),
       ("How much does Emergent cost in the UK?",f"Standard is $20 a month, about {G(20)}, or $17 a month billed yearly. It includes 100 credits, and you can buy more."),
       ("Does Emergent have a trial?","The pricing page shows Standard at $1 for 7 days, then $20 a month.")]},
 "Windsurf":{
 "title":f"Windsurf (now Devin Desktop) free plan & price in £ ({month(by['Windsurf']['checked'])})",
 "desc":f"Windsurf is now Devin Desktop. Free plan: light agent quota, unlimited Tab completions and inline edits. Pro is $20 (about {G(20)})/month. Checked {dlong(by['Windsurf']['checked'])}."},
 "Lovable":{
 "title":"Lovable free plan: daily credits and Pro price in £",
 "desc":f"Yes, Lovable has a free plan: 5 build credits a day (30 a month) plus 20 Cloud credits. Pro is £22 a month on Lovable's UK pricing page. Checked {LOV_CHK}.",
 "lead":f"Yes, Lovable is free to start. The free plan gives 5 build credits a day, up to 30 a month, plus 20 Cloud credits and 1 connector credit a month. Pro costs £22 a month on Lovable's UK pricing page, or £19 a month billed annually. In the US it is $25 a month, or $250 a year.",
 "qa":[("How much is Lovable Pro in pounds?",f"Lovable Pro is £22 a month in the UK, or £19 a month billed annually, on Lovable's own pricing page. Lovable's docs list the US price as $25 a month, or $250 a year ($21 a month). Checked {LOV_CHK}."),
       ("What happens when Lovable's daily credits run out?",f"On the free plan, the 5 daily build credits reset every day at 00:00 UTC and don't roll over. Once you've used 30 in a calendar month, Lovable stops giving daily credits until the 1st of the next month. Checked {LOV_CHK}.")]},
 # Framer and Bubble (hub #350): answer-first titles; only facts already in data.json.
 "Framer":{
 "title":"Is Framer free? Free plan limits and Basic price in £",
 "desc":f"Yes, Framer has a free plan: 500 AI credits to try, a free Framer domain, 5 GB bandwidth; non-commercial use. Basic is $10 (about {G(10)}) a month billed yearly."},
 "Bubble":{
 "title":"Is Bubble free? Free plan limits, live apps and price in £",
 "desc":f"Yes, Bubble has a free plan with 500 AI credits a month, but it is a development version only: a live app needs Starter, $39 (about {G(39)}) a month."},
 # Glide and GenVibe (hub #369): answer-first titles; the H1 follows the title.
 "Glide":{
 "title":"Is Glide free? Free plan limits, publishing and price in £",
 "desc":f"Yes, Glide has a free plan for 10 projects and 2 team members, but no published apps. Publishing needs Basic, $25 (about {G(25)}) a month.",
 "qa":[("Does this page cover Glide Classic?","No. The prices on this page are for GlideOS plans; Glide Classic has separate pricing.")]},
 "GenVibe":{
 "title":"Is GenVibe free? Free credits, hosting and price in £",
 "desc":f"Yes, GenVibe starts free with 20 credits, a one-off pot with no card. Standard starts at $12 (about {G(12)}) a month for 100 credits.",
 "qa":[("Which GenVibe plan lets me publish to Google Play?",f"Google Play publishing needs a paid plan. Standard starts at $12 (about {G(12)}) a month for 100 credits; it also adds a custom domain and source-code download.")]},
 "Cursor":{"rel":AIS_LINK},
 # Google AI Studio (hub #297): only facts already in data.json for this tool.
 "Google AI Studio":{
 "title":"Is Google AI Studio free? Free quota and AI Pro price in £",
 "desc":f"Yes. Google AI Studio's Build mode is free with a quota that resets daily. Google AI Pro (£18.99 a month in the UK) raises the limits. Checked {dlong(by['Google AI Studio']['checked'])}.",
 "lead":"Yes, Google AI Studio is free to use. Build mode is free with a modest daily quota that resets every day, for web and Android apps. There is no separate AI Studio plan: Google AI Pro, at £18.99 a month in the UK, gives higher daily AI Studio quotas.",
 "qa":[("Is there a paid Google AI Studio plan?",f"No. There is no separate AI Studio plan. Google AI Pro gives higher daily AI Studio quotas, at £18.99 a month in the UK (Google's own UK price; $19.99 in the US). Checked {dlong(by['Google AI Studio']['checked'])}."),
       ("Does the Google AI Studio free quota reset?","Yes. Build mode's free quota resets daily."),
       ("Is Google AI Studio still free?",f"Yes. Checked on {dlong(by['Google AI Studio']['checked'])}, Build mode is free with a modest daily quota that resets daily. Google AI Pro (£18.99 a month in the UK) gives higher limits.")]},
 # Softr pricing page (all from softr.io/pricing "Plans at a glance"; dates from data.json, £ from data.json fx via G()).
 "Softr":{
 "title":f"Softr pricing in £ ({month(by['Softr']['checked'])}): free plan, Basic, Pro and Business",
 "desc":f"Softr pricing in pounds: what the free plan includes, and what Basic (from about {G(19)}/month), Pro and Business add. Checked {dlong(by['Softr']['checked'])}.",
 "html":(f'<section class="box"><h2>Softr plans</h2>'
  '<style>.nosort th{cursor:auto}.nosort th:after{content:none}</style>'+WRAP+'<table class="nosort"><thead><tr><th>Plan</th><th>Billed annually</th><th>Billed monthly</th><th>Builders</th><th>App users</th><th>Database records</th><th>Workflow actions</th><th>AI credits/month</th></tr></thead><tbody>'
  '<tr><td>Free</td><td>£0</td><td>£0</td><td>Up to 3</td><td>5</td><td>5K</td><td>500/mo</td><td>5</td></tr>'
  f'<tr><td>Basic</td><td>$19 (about {G(19)})/mo, $228 a year</td><td>$25 (about {G(25)})/mo</td><td>1 included</td><td>Team: 5 + Client: 5</td><td>50K</td><td>2.5K/mo</td><td>10</td></tr>'
  f'<tr><td>Pro</td><td>$99 (about {G(99)})/mo, $1,188 a year</td><td>$119 (about {G(119)})/mo</td><td>2 included</td><td>Team: 10 + Client: 50</td><td>500K</td><td>10K/mo</td><td>50</td></tr>'
  f'<tr><td>Business</td><td>$329 (about {G(329)})/mo, $3,948 a year</td><td>$395 (about {G(395)})/mo</td><td>3 included</td><td>Team: 30 + Client: 100</td><td>1M</td><td>25K/mo</td><td>100</td></tr>'
  '</tbody></table></div>'
  '<p>Enterprise: custom pricing (contact sales).</p>'
  f'<p class="note">All prices in USD, excluding tax. Annual prices are the per-month rate when you pay for a year up front. £ converted at 1 USD = {FX["usd_gbp"]} GBP. Source: <a href="https://www.softr.io/pricing" target="_blank" rel="noopener">Softr pricing</a>. Checked {dlong(by['Softr']['checked'])}.</p>'
  '<h2>What the free plan gives you</h2>'
  '<p>Softr\'s free plan includes "Unlimited Apps, Databases, Workflows, and Agents", within the limits in the table above. Free apps run on Softr domains with a Softr badge, and there\'s no custom domain on Free. Basic adds a custom domain (1 included), removes Softr branding, and adds automated database backup and more workflow actions.</p>'
  '<h2>Add-ons</h2>'
  '<p>Extra custom domains cost $13/month billed annually or $15/month billed monthly. AI credit packs start at $10/month for 100 credits. Extra builders on Basic cost $5/month billed annually or $6/month billed monthly.</p>'
  f'<p><a href="/glide/">Glide free plan</a> · <a href="/weweb/">WeWeb free plan</a> · <a href="/{GUIDE_SLUG}/">Free guide: which free AI app builder should I pick?</a></p></section>'),
 "qa":[("How much does Softr cost per month?",f"Softr Basic is $19/month billed annually (about {G(19)}) or $25 billed monthly (about {G(25)}). Pro is $99/month billed annually or $119 billed monthly, and Business is $329/month billed annually or $395 billed monthly. Prices are in USD, excluding tax. Checked {dlong(by['Softr']['checked'])}."),
       ("Does Softr's free plan include a custom domain?","No. Free apps use Softr domains with a Softr badge. Basic includes 1 custom domain and removes the Softr branding."),
       ("How many AI credits does Softr's free plan include?","5 a month (Basic 10, Pro 50, Business 100). Extra AI credit packs start at $10/month for 100 credits.")]}}
# --- tool pages
# Short answer at the top of a tool page: first sentence in bold, the rest plain
def lead_html(x):
    a,_,b=x.partition(". ")
    return f'<p><strong>{E(a)}.</strong> {E(b)}</p>' if b else f'<p><strong>{E(x)}</strong></p>'
for t in T:
    s=slug(t["tool"]); X=TOOL_EXTRA.get(t["tool"],{}); title=X.get("title") or f'{t["tool"]} free plan & price in £ ({month(t["checked"])})'
    desc=X.get("desc") or tool_desc(t)
    pl={"@context":"https://schema.org","@type":"WebPage","name":title,"url":f"{SITE}/{s}/","dateModified":t["checked"],"description":desc,
        "isPartOf":{"@type":"WebSite","name":"FreeTierWatch","url":SITE+"/"}}
    tqa=[(f'Is {t["tool"]} free?',faqa(t["tool"])),(f'How much is {t["tool"]} in pounds?',gbpa(t))]+([(f'Can I publish {"an" if t["tool"][0] in "AEIOU" else "a"} {t["tool"]} app for free?' if t["tool"] not in PUB_OVERRIDE else f'Can I publish an app on {t["tool"]}\'s free plan?',PUB_OVERRIDE.get(t["tool"]) or pub_txt(t))] if t.get("publish") else [])+X.get("qa",[])
    crumbs={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[
        {"@type":"ListItem","position":1,"name":"FreeTierWatch","item":SITE+"/"},
        {"@type":"ListItem","position":2,"name":t["tool"],"item":f"{SITE}/{s}/"}]}
    cmp=f'<p><a href="/{CMP_SLUG}/">Compare Lovable, Bolt and Replit side by side</a></p>' if t["tool"] in CMP else (CODE_LINK if t["tool"] in CODE else "")
    extra=(f'<section class="box"><h2>FAQ</h2>'+"".join(f'<h3>{E(q)}</h3><p>{E(a)}</p>' for q,a in tqa)+'</section>\n'
           '<section class="box"><h2>Other free plans to compare</h2><ul>'
           +"".join(f'<li><a href="/{slug(o["tool"])}/">{E(o["tool"])} free plan</a></li>' for o in others(t))+f'</ul>{cmp}{X.get("rel","")}</section>')
    # affiliate link (only tools with aff_url), with a disclosure on the same page
    # The disclosure goes before the link (Base44 affiliate terms 4.8, hub #338)
    aff=(f'\n<p class="note">Affiliate link: if you sign up through it, FreeTierWatch may earn a commission at no extra cost to you. That never changes what\'s on this page.</p>'
         f'<p><a href="{E(t["aff_url"])}" rel="sponsored nofollow noopener" target="_blank"><strong>Try {E(t["tool"])}</strong></a></p>') if t.get("aff_url") else ""
    page=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}"><link rel="canonical" href="{SITE}/{s}/">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{SITE}/{s}/">{amod(t["checked"])}{OG}
<script type="application/ld+json">{json.dumps(pl,ensure_ascii=False)}</script>{jsonld(faqld(tqa))}{jsonld(crumbs)}
{css}</head><body>
<header><p class="note"><a href="/">All AI app builder free plans</a></p><h1>{E(X.get("h1") or title)}</h1></header>
<main><div class="box">
{lead_html(X["lead"])+chr(10) if X.get("lead") else ""}{"<h2>"+E(X["lead_h2"])+"</h2>"+chr(10) if X.get("lead_h2") else ""}<h2>Free plan</h2><p>{'<span class="unclear">Unclear</span>: not shown on the pricing page when checked.' if t["free"]=="unclear" else E(t["free"])}</p>
{f'<h2>Can I publish for free?</h2><p>{pub_html(t,False)} <span class="note">(checked {E(t["publish"]["checked"])})</span></p>' if t.get("publish") else ""}
<h2>Cheapest paid plan</h2><p>{ticket(t["paid_gbp"])} <strong>a month</strong> ({E(t["tool"])+"'s UK price; $"+U(t["paid_usd"])+" in the US" if own_uk(t) else "$"+U(t["paid_usd"])+" US"}) · {E(t["paid_plan"])}</p>
{f'<p class="note">{E(t["note"])}</p>' if t["note"] else ""}
<p class="note">Last checked: {E(t["checked"])}. {"The £ price is "+E(t["tool"])+"'s own UK price, not a conversion" if own_uk(t) else "Converted at 1 USD = "+str(FX["usd_gbp"])+" GBP ("+E(FX["date"])+")"}. Prices change often, so check before you pay.</p>
<p><a href="{E(t["source"])}" target="_blank" rel="noopener">Official {E(t["tool"])} pricing page</a> · <a href="/">Compare all tools in the table</a></p>{aff}
</div>
{X.get("html","")}
{signup(f"Get told when {t['tool']}'s free plan changes")}
{extra}
{SLACK_BOX}</main>
<footer class="note"><a href="/">FreeTierWatch</a> is independent and not affiliated with {E(t["tool"])}.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
'''
    os.makedirs(s,exist_ok=True); open(f"{s}/index.html","w").write(page)
def drange(a,b): return dlong(a) if a==b else f"{dlong(a)} to {dlong(b)}"
cs_title=f"The Free Plan Cheat Sheet: AI app builders ({month(CS_META['edition'])})"
CS_CHECKED=drange(CS_META["checked_from"],CS_META["checked_to"])
def png_size(f):
    import struct; b=open(f,"rb").read(24); return struct.unpack(">II",b[16:24])
CS_IMG_W,CS_IMG_H=png_size("cheat-sheet/page-1.png")
cs_desc=f"Free {CS_META['pages']}-page PDF: what {CS_META['tools']} AI app builders and coding tools give you free, who lets you publish free, and the cheapest paid plan in £. Checked {CS_CHECKED}."
if len(cs_desc)>160: cs_desc=f"Free {CS_META['pages']}-page PDF: {CS_META['tools']} AI app builders' free plans, who lets you publish free, and the cheapest paid plan in £. Checked {CS_CHECKED}."
cs_pl={"@context":"https://schema.org","@type":"WebPage","name":cs_title,"url":f"{SITE}/cheat-sheet/","dateModified":CS_META["edition"],"description":cs_desc,
       "isPartOf":{"@type":"WebSite","name":"FreeTierWatch","url":SITE+"/"}}
cs=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(cs_title)}</title><meta name="description" content="{E(cs_desc)}"><link rel="canonical" href="{SITE}/cheat-sheet/">
<meta property="og:title" content="{E(cs_title)}"><meta property="og:description" content="{E(cs_desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{SITE}/cheat-sheet/">{amod(CS_META["edition"])}{OG}
{jsonld(cs_pl)}
{css}</head><body>
<header><p class="note"><a href="/">All AI app builder free plans</a></p><h1>{E(cs_title)}</h1></header>
<main><div class="box">
<p>A free {CS_META["pages"]}-page PDF covering {CS_META["tools"]} AI app builders and coding tools: each tool's free plan in one line, whether you can publish for free, and the cheapest paid plan in £.</p>
<p>It also lists what changed since the last edition, the gotchas (branding, yearly billing, credits that don't compare) and Firebase Studio closing on 22 March 2027.</p>
<p class="note">Checked {CS_CHECKED} against each tool's official pricing page. Every figure is also in our <a href="/">live table</a>, with sources linked there.</p>
</div>
<section class="box signup" id="signup"><h2>Get the cheat sheet and weekly changes</h2>{NEWS_P}
<div class="form">{BEEHIIV}</div>
<p class="note">The PDF link comes in your welcome email. Check your spam folder if you can't see it.</p>
<p class="note">Prices change often, so check the official pricing page before you pay.</p>
{SLACK_P}</section>
<div class="box"><p><img src="/cheat-sheet/page-1.png" alt="Page 1 of the Free Plan Cheat Sheet" width="{CS_IMG_W}" height="{CS_IMG_H}" loading="lazy" style="max-width:100%;height:auto;border:1px solid #ddd"></p></div></main>
<footer class="note"><a href="/">FreeTierWatch</a> is independent and not affiliated with any tool listed.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
'''
os.makedirs("cheat-sheet",exist_ok=True); open("cheat-sheet/index.html","w").write(cs)
# --- comparison pages (same layout): make_cmp writes /<cslug>/ and returns its checked date
def make_cmp(names,cslug,title_base,desc_base,extra_qa=(),h1_base=None,note_html=""):
    CT=[by[n] for n in names]; cchk=max(t["checked"] for t in CT)
    c_title=f"{title_base} ({month(cchk)})"
    c_h1=f"{h1_base or title_base} ({month(cchk)})"
    c_desc=f"{desc_base} Checked {chk_txt(CT,'; ').replace(' checked ',' ')}."
    c_qa=[(q,a(CT,cchk) if callable(a) else a) for q,a in extra_qa]+[(f"Is {n} free?",faqa(n)) for n in names]
    c_pl={"@context":"https://schema.org","@type":"WebPage","name":c_title,"url":f"{SITE}/{cslug}/","dateModified":cchk,"description":c_desc,
          "isPartOf":{"@type":"WebSite","name":"FreeTierWatch","url":SITE+"/"}}
    c_rows="".join(f'<tr><td><a href="/{slug(t["tool"])}/">{E(t["tool"])}</a></td><td>{E(free_txt(t))}</td>'
                   f'<td>£{t["paid_gbp"]:.2f}<div class="note">${U(t["paid_usd"])}</div></td><td>{E(t["paid_plan"])}</td>'
                   f'<td>{E(t["checked"])}<div class="note"><a href="{E(t["source"])}" target="_blank" rel="noopener">official pricing</a></div></td></tr>' for t in CT)
    cmp_page=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(c_title)}</title><meta name="description" content="{E(c_desc)}"><link rel="canonical" href="{SITE}/{cslug}/">
<meta property="og:title" content="{E(c_title)}"><meta property="og:description" content="{E(c_desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{SITE}/{cslug}/">{amod(cchk)}{OG}
{jsonld(c_pl)}{jsonld(faqld(c_qa))}
{css}<style>.nosort th{{cursor:auto}}.nosort th:after{{content:none}}</style></head><body>
<header><p class="note"><a href="/">All AI app builder free plans</a></p><h1>{E(c_h1)}</h1></header>
<main><div class="box">
{WRAP}<table class="nosort"><thead><tr><th>Tool</th><th>Free plan</th><th>Cheapest paid</th><th>Plan</th><th>Last checked</th></tr></thead><tbody>{c_rows}</tbody></table></div>{note_html}
<p class="note">£ prices converted at 1 USD = {FX["usd_gbp"]} GBP ({E(FX["date"])}). Prices exclude VAT unless stated and change often, so check before you pay. <a href="/">Compare all tools in the table</a></p>
</div>
{SIGNUP}
<section class="box"><h2>FAQ</h2>{"".join(f"<h3>{E(q)}</h3><p>{E(a)}</p>" for q,a in c_qa)}</section>
{SLACK_BOX}</main>
<footer class="note"><a href="/">FreeTierWatch</a> is independent and not affiliated with any tool listed.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
'''
    os.makedirs(cslug,exist_ok=True); open(f"{cslug}/index.html","w").write(cmp_page); return cchk
cchk=make_cmp(CMP,CMP_SLUG,"Lovable vs Bolt vs Replit free plans compared",
    "Lovable, Bolt.new and Replit side by side: free plan, cheapest paid plan in £ and $, and official pricing sources.",
    note_html='\n<p>Replit has closed its free Starter plan: to new builders in November 2026 and, per Replit Support on 4 Dec 2026, to existing accounts too. Eligible new builders get a 3-day Core trial instead.</p>')
def code_cheapest(CT,cchk):
    t=min(CT,key=lambda t:t["paid_usd"])
    return f'Of these, {t["tool"]} has the cheapest paid plan: {t["paid_plan"]} at {pr(t)} a month. Checked {t["checked"]}.'
code_chk=make_cmp(CODE,CODE_SLUG,"Free AI coding tools: Cursor, Windsurf, Copilot",
    "Free plans of 5 AI coding tools side by side (Cursor, Windsurf, GitHub Copilot, Kiro, Antigravity), with the cheapest paid plan in £ and $.",
    [("Which free AI coding tool is cheapest to upgrade?",code_cheapest)],
    h1_base="Free AI coding tools compared: Cursor, Windsurf, GitHub Copilot, Kiro and Antigravity",
    note_html='\n'+AIS_LINK)
# --- /firebase-studio-alternatives/ (Firebase Studio sunset; facts from FB_SRC, checked 16 Nov 2026)
FB_SRC="https://firebase.google.com/docs/studio/get-started"
FB=[("Google AI Studio","Google's suggested move for web-based, prompt-based prototyping."),
    ("Google Antigravity","Google's suggested move for local, code-first work with agents."),
    ("Bolt.new","Build a web app from a prompt in the browser."),
    ("Lovable","Build a web app from a prompt in the browser."),
    ("Replit","Browser workspace with an AI agent, if you liked coding in the cloud."),
    ("Cursor","AI code editor on your own computer."),
    ("GitHub Copilot","AI help inside the editor you already use."),
    ("Kiro","AWS's AI coding app (IDE).")]
FT=[by[n] for n,_ in FB]; fbchk=max(t["checked"] for t in FT)
fb_title=f"Firebase Studio is closing: free alternatives ({month(fbchk)})"
fb_desc=f"Firebase Studio closes on 22 March 2027. Compare 8 free alternatives, including Google AI Studio and Antigravity, with paid prices in £. Checked {chk_txt(FT).split(' (')[0]}."  # main date only: the full list would push this past 160 chars
fb_qa=[("When does Firebase Studio close?","Google says Firebase Studio is sunsetting on 22 March 2027. New workspace creation and sign-ups have been disabled since 22 June 2026. Existing workspaces keep working until the sunset date."),
       ("What happens to apps I already deployed?","Google says apps already deployed to Firebase keep running after the sunset date, and core Firebase products such as Firestore, Authentication and App Hosting are not affected."),
       ("Where does Google suggest moving?","Google suggests Google AI Studio for web-based, prompt-based prototyping, or Google Antigravity for a local, code-first setup.")]+[(f"Is {n} free?",faqa(n)) for n,_ in FB]
fb_pl={"@context":"https://schema.org","@type":"WebPage","name":fb_title,"url":f"{SITE}/{FB_SLUG}/","dateModified":fbchk,"description":fb_desc,
       "isPartOf":{"@type":"WebSite","name":"FreeTierWatch","url":SITE+"/"}}
fb_rows="".join(f'<tr><td><a href="/{slug(t["tool"])}/">{E(t["tool"])}</a></td><td>{E(free_txt(t))}</td>'
                f'<td>£{t["paid_gbp"]:.2f}<div class="note">{E(t["paid_plan"])}</div></td><td>{E(w)}</td>'
                f'<td>{E(t["checked"])}<div class="note"><a href="{E(t["source"])}" target="_blank" rel="noopener">official pricing</a></div></td></tr>' for t,(n,w) in zip(FT,FB))
fb_page=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(fb_title)}</title><meta name="description" content="{E(fb_desc)}"><link rel="canonical" href="{SITE}/{FB_SLUG}/">
<meta property="og:title" content="{E(fb_title)}"><meta property="og:description" content="{E(fb_desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{SITE}/{FB_SLUG}/">{amod(fbchk)}{OG}
{jsonld(fb_pl)}{jsonld(faqld(fb_qa))}
{css}<style>.nosort th{{cursor:auto}}.nosort th:after{{content:none}}</style></head><body>
<header><p class="note"><a href="/">All AI app builder free plans</a></p><h1>{E(fb_title)}</h1></header>
<main><div class="box">
<p>Google is closing Firebase Studio. It shuts on <strong>22 March 2027</strong>, and since 22 June 2026 nobody can sign up or create a new workspace. If you already have workspaces, you can keep working in them until the sunset date. Apps you already deployed to Firebase keep running, and Firestore, Authentication and App Hosting are not affected. Source: <a href="{FB_SRC}" target="_blank" rel="noopener">Google's Firebase Studio docs</a>.</p>
<p>Google points people to Google AI Studio or Google Antigravity. Below are those two plus six other tools with a free plan, from our tracker.</p>
{WRAP}<table class="nosort"><thead><tr><th>Tool</th><th>Free plan</th><th>Cheapest paid</th><th>Who it suits</th><th>Last checked</th></tr></thead><tbody>{fb_rows}</tbody></table></div>
<p class="note">£ prices converted at 1 USD = {FX["usd_gbp"]} GBP ({E(FX["date"])}), except Google's own UK prices (Google AI Studio and Antigravity). Prices exclude VAT unless stated and change often, so check before you pay. <a href="/">Compare all tools in the table</a> · <a href="/{CODE_SLUG}/">Compare free AI coding tools</a></p>
</div>
{SIGNUP}
<section class="box"><h2>FAQ</h2>{"".join(f"<h3>{E(q)}</h3><p>{E(a)}</p>" for q,a in fb_qa)}</section>
{SLACK_BOX}</main>
<footer class="note"><a href="/">FreeTierWatch</a> is independent and not affiliated with any tool listed, or with Google or Firebase.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
'''
os.makedirs(FB_SLUG,exist_ok=True); open(f"{FB_SLUG}/index.html","w").write(fb_page)
# --- free guide page: /free-builder-guide/ from free-builder-guide.md (small markdown subset: #/## headings,
# paragraphs, - and 1. lists, | tables, ---, **bold**, *italic*, [text](url), bare https:// links)
def md_inline(x):
    x=E(x).replace("&#x27;","'")
    x=re.sub(r'\[([^\]]+)\]\((https?://[^)\s]+)\)',lambda m:f'<a href="{m.group(2)}">{m.group(1)}</a>',x)
    x=re.sub(r'(?<!href=")(https://[^\s<]+[^\s<.,)])',lambda m:f'<a href="{m.group(1)}">{m.group(1)}</a>',x)
    x=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',x); x=re.sub(r'(?<![*\w])\*(?!\s)(.+?)\*(?!\*)',r'<em>\1</em>',x)
    return x.replace(f'href="{SITE}/','href="/').replace(f'href="{SITE}"','href="/"')
def md_html(md):
    out=[]; lines=md.strip("\n").split("\n"); i=0
    while i<len(lines):
        l=lines[i]
        if not l.strip(): i+=1; continue
        if l.startswith("## "): out.append(f"<h2>{md_inline(l[3:])}</h2>"); i+=1; continue
        if l.strip()=="---": out.append("<hr>"); i+=1; continue
        for pat,tag in ((r"- ","ul"),(r"\d+\. ","ol")):
            if re.match(pat,l):
                items=[]
                while i<len(lines) and re.match(pat,lines[i]): items.append(re.sub("^"+pat,"",lines[i])); i+=1
                out.append(f"<{tag}>"+"".join(f"<li>{md_inline(x)}</li>" for x in items)+f"</{tag}>"); break
        else:
            if l.startswith("|"):
                rows=[]
                while i<len(lines) and lines[i].startswith("|"): rows.append([c.strip() for c in lines[i].strip("|").split("|")]); i+=1
                head,body=rows[0],[r for r in rows[1:] if not set("".join(r))<=set("-: ")]
                out.append(WRAP+'<table class="nosort"><thead><tr>'+"".join(f"<th>{md_inline(c)}</th>" for c in head)+"</tr></thead><tbody>"
                           +"".join("<tr>"+"".join(f"<td>{md_inline(c)}</td>" for c in r)+"</tr>" for r in body)+"</tbody></table></div>")
            else:
                para=[]
                while i<len(lines) and lines[i].strip() and not re.match(r"(## |- |\d+\. |\||---$)",lines[i]): para.append(lines[i]); i+=1
                out.append(f"<p>{md_inline(' '.join(para))}</p>")
    return "\n".join(out)
g_md=open("free-builder-guide.md").read()
# "Which free plans let you publish?" table, generated from data.json so it matches the tool pages
_PO={"Yes":0,"No":1,"Not stated":2,"No hosting":3}
g_md=g_md.replace("{{PUBLISH_TABLE}}","| Tool | Publish free? | Details |\n|---|---|---|\n"+"\n".join(
    f'| **{t["tool"]}** | {t["publish"]["answer"]} | {t["publish"]["text"].replace("|","/")} |' for t in sorted((t for t in T if t.get("publish")),key=lambda t:(_PO.get(t["publish"]["answer"],9),t["tool"].lower())))); g_h1=re.match(r"# (.+)",g_md).group(1); g_md=g_md.split("\n",1)[1]
G_CHECKED="2026-12-29"  # date the guide's figures were checked; bump when free-builder-guide.md is refreshed
g_title=f"{g_h1} ({month(G_CHECKED)})"
g_desc="A practical one-page guide to picking a free AI app builder or coding tool, with publish limits and £ prices. Checked "+dlong(G_CHECKED)+"."
g_pl={"@context":"https://schema.org","@type":"WebPage","name":g_title,"url":f"{SITE}/{GUIDE_SLUG}/","dateModified":G_CHECKED,"description":g_desc,
      "isPartOf":{"@type":"WebSite","name":"FreeTierWatch","url":SITE+"/"}}
guide=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(g_title)}</title><meta name="description" content="{E(g_desc)}"><link rel="canonical" href="{SITE}/{GUIDE_SLUG}/">
<meta property="og:title" content="{E(g_title)}"><meta property="og:description" content="{E(g_desc)}"><meta property="og:type" content="article"><meta property="og:url" content="{SITE}/{GUIDE_SLUG}/">{amod(G_CHECKED)}{OG}
{jsonld(g_pl)}
{css}<style>.nosort th{{cursor:auto}}.nosort th:after{{content:none}}hr{{border:0;border-top:1px solid #ddd;margin:1.5rem 0}}</style></head><body>
<header><p class="note"><a href="/">All AI app builder free plans</a></p><h1>{E(g_title)}</h1></header>
<main><div class="box">
{md_html(g_md)}
</div>
{NEWS_BOX}</main>
<footer class="note"><a href="/">FreeTierWatch</a> is independent and not affiliated with any tool listed.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
'''
os.makedirs(GUIDE_SLUG,exist_ok=True); open(f"{GUIDE_SLUG}/index.html","w").write(guide)
# --- privacy page (operator, contact and services agreed with Caroline 1 Nov 2026)
CONTACT="hello@freetierwatch.co.uk"
pv_title="Privacy policy"
pv_desc="What personal data FreeTierWatch collects when you visit or subscribe, why it collects it, who handles it and how to contact us about it."
pv_body=f"""<p class="note">Last updated 2 November 2026</p>
<p>This explains what personal data freetierwatch.co.uk collects and how it's used. The site has no accounts and no adverts, and it doesn't set any cookies of its own, so it collects very little.</p>
<h2>Who's responsible</h2>
<p>The site is run by C. Morrison in the United Kingdom, who is the data controller for the information below. Contact: <a href="mailto:{CONTACT}">{CONTACT}</a>.</p>
<h2>Newsletter sign-up</h2>
<p>If you subscribe using the sign-up form, your email address is stored by beehiiv, the newsletter service, and used only to send FreeTierWatch emails (price-change alerts and the cheat sheet). The form is loaded from beehiiv, so beehiiv's own privacy policy applies to it. beehiiv may record whether emails are opened and links are clicked. The legal basis is your consent. Every email has an unsubscribe link, and your address is kept until you unsubscribe or ask for it to be deleted.</p>
<h2>Analytics</h2>
<p>The site uses Cloudflare Web Analytics, which doesn't set cookies or follow you across other sites. It only records things like which page was viewed, the site you came from, and your browser and country. The legal basis is the site's legitimate interest in knowing which pages are useful. There's no Google Analytics.</p>
<h2>Links to other sites</h2>
<p>Links to the tools, the Slack community, Instagram, X and GitHub take you to other sites, where their own privacy policies and cookies apply. Some tool links are affiliate links (marked as sponsored in the page code): once you click through, the tool or its affiliate network may use cookies to record that you came from FreeTierWatch.</p>
<h2>Who else handles data</h2>
<ul><li>GitHub Pages hosts the site and keeps standard web request logs, including your IP address.</li>
<li>beehiiv stores newsletter subscribers' email addresses.</li>
<li>Cloudflare processes the visit statistics above and forwards emails sent to {CONTACT}.</li></ul>
<p>Some of these providers are in the United States. Those transfers are covered by the UK's approved safeguards (the UK International Data Transfer Addendum and the UK-US data bridge where it applies). Your data is never sold.</p>
<h2>Your rights</h2>
<p>You can ask to see or delete your data, or withdraw consent, at any time by emailing <a href="mailto:{CONTACT}">{CONTACT}</a>. If you're unhappy with how your data has been handled, you can complain to the Information Commissioner's Office at <a href="https://ico.org.uk" target="_blank" rel="noopener">ico.org.uk</a>.</p>"""
pv=f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(pv_title)} | FreeTierWatch</title><meta name="description" content="{E(pv_desc)}"><link rel="canonical" href="{SITE}/privacy/">
{css}</head><body>
<header><p class="note"><a href="/">All AI app builder free plans</a></p><h1>{E(pv_title)}</h1></header>
<main><div class="box">
{pv_body}
</div></main>
<footer class="note"><a href="/">FreeTierWatch</a> is independent and not affiliated with any tool listed.<br>{SLACK_SPAN}<br>Made by Caro at <a href="https://www.instagram.com/ainofluff/" target="_blank" rel="noopener">Ainofluff</a><br>© 2026 FreeTierWatch · <a href="/privacy/">Privacy</a></footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "f608d8c7c07c493081b69d69a6787c76"}}'></script><!-- End Cloudflare Web Analytics -->
</body></html>
"""
os.makedirs("privacy",exist_ok=True); open("privacy/index.html","w").write(pv)
# --- 404 page (GitHub Pages serves /404.html for any missing address; hub #293). Root-relative links only.
nf=f"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Page not found | FreeTierWatch</title><meta name="robots" content="noindex">
{css}</head><body>
<header><h1>Page not found</h1></header>
<main><div class="box">
<p>This page doesn't exist, or it has moved. Every AI app builder's free plan and price in £ is in the main table.</p>
<p><a href="/"><strong>See all AI app builder free plans →</strong></a></p>
<p><a href="/{GUIDE_SLUG}/">Which free AI app builder should I pick?</a> · <a href="/{CMP_SLUG}/">Lovable vs Bolt vs Replit</a> · <a href="/{CODE_SLUG}/">Free AI coding tools</a></p>
</div></main>
<footer class="note"><a href="/">FreeTierWatch</a> · <a href="/privacy/">Privacy</a></footer>
</body></html>
"""
open("404.html","w").write(nf)
# Article JSON-LD on every og:type=article page (Ahrefs "Article page missing Article schema", hub #327).
# Built from each page's own og:title, og:url, description and article:modified_time, so it never disagrees with the page.
import glob as _g
for f in sorted(_g.glob("*/index.html")):
    h=open(f).read()
    if '<meta property="og:type" content="article">' not in h or '"@type": "Article"' in h: continue
    g=lambda p: html.unescape(re.search(p,h).group(1))
    art={"@context":"https://schema.org","@type":"Article","headline":g(r'<meta property="og:title" content="([^"]*)"'),
         "description":g(r'<meta name="description" content="([^"]*)"'),"url":g(r'<meta property="og:url" content="([^"]*)"'),
         "dateModified":g(r'<meta property="article:modified_time" content="([^"]*)"'),"inLanguage":"en-GB",
         "author":{"@type":"Organization","name":"FreeTierWatch","url":SITE+"/"},
         "publisher":{"@type":"Organization","name":"FreeTierWatch","url":SITE+"/"},
         "mainEntityOfPage":g(r'<meta property="og:url" content="([^"]*)"'),"image":SITE+"/og.png"}
    h=h.replace("</head>",'<script type="application/ld+json">'+json.dumps(art,ensure_ascii=False,indent=None).replace("</","<\\/")+"</script></head>",1)
    open(f,"w").write(h)
# Last pass on every page: site bar at the top, and each table cell gets its column name for the phone layout.
BAR=(f'<nav class="bar" aria-label="Main"><a class="mark" href="/">FreeTierWatch</a><a href="/{GUIDE_SLUG}/">Pick a builder</a><a class="xtra" href="/{CMP_SLUG}/">Lovable vs Bolt vs Replit</a>'
     f'<a class="xtra" href="/{CODE_SLUG}/">Coding tools</a><a href="/cheat-sheet/">Cheat sheet</a></nav>')
def label_cells(m):
    ths=[re.sub(r"<[^>]+>","",x) for x in re.findall(r"<th[^>]*>(.*?)</th>",m.group(0),re.S)]
    def tr(r):
        n=iter(ths); next(n,None); first=[True]
        def td(_):
            if first[0]: first[0]=False; return "<td>"
            return f'<td data-l="{next(n,"")}">'
        return re.sub(r"<td>",td,r.group(0))
    return re.sub(r"<tr>.*?</tr>",tr,m.group(0),flags=re.S)
for f in sorted(_g.glob("*/index.html"))+["index.html","404.html"]:
    h=open(f).read().replace("<body>","<body>\n"+BAR,1)
    # AI-content note in every footer (hub #338)
    h=h.replace("© 2026 FreeTierWatch","Researched and written with help from AI tools. Caroline checks every row before it's published.<br>© 2026 FreeTierWatch",1)
    h=re.sub(r'<table class="nosort">.*?</table>',label_cells,h,flags=re.S)
    open(f,"w").write(h)
urls=[("/",checked),("/cheat-sheet/",checked),("/privacy/","2026-11-02"),(f"/{CMP_SLUG}/",cchk),(f"/{CODE_SLUG}/",code_chk),(f"/{FB_SLUG}/",fbchk),(f"/{GUIDE_SLUG}/",G_CHECKED)]+[(f"/{slug(t['tool'])}/",t["checked"]) for t in T]
open("sitemap.xml","w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+"".join(f"<url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>\n" for u,d in urls)+"</urlset>\n")
print("\n".join(SITE+u for u,_ in urls))
# Warn about meta descriptions over 160 characters (search engines cut longer ones; Ahrefs flags them). Hub #297.
import glob
for f in sorted(glob.glob("*/index.html"))+["index.html"]:
    m=re.search(r'<meta name="description" content="([^"]*)"',open(f).read())
    if m and len(html.unescape(m.group(1)))>160: print(f"WARNING: meta description is {len(html.unescape(m.group(1)))} characters (over 160): {f}")

# --- cheat sheet PDF, generated from data.json. Only runs with `python3 build.py --pdf` (needs chromium + pdftoppm).
# Writes downloads/free-plan-cheat-sheet.pdf (and the same bytes to /cheatsheet.pdf for old links),
# cheat-sheet/page-1.png and downloads/cheat-sheet.json, then rebuilds so the pages describe the new edition.
import sys
if "--pdf" in sys.argv:
    import datetime, subprocess, tempfile, shutil
    today=datetime.date.today().isoformat()
    since=CS_META["since"] if CS_META["edition"]==today else CS_META["edition"]
    NOCODE=["Softr","Glide","Bubble","Framer","WeWeb","FlutterFlow"]
    groups=[("AI app builders: describe it, AI builds it",[t for t in T if t["tool"] not in CODE+NOCODE]),
            ("No-code platforms: database, workflows, sites",[t for t in T if t["tool"] in NOCODE]),
            ("AI coding apps and assistants",[t for t in T if t["tool"] in CODE])]
    lo,hi=min(t["checked"] for t in T),max(t["checked"] for t in T)
    PUBCLS={"Yes":"yes","No":"no"}
    # Shorter free-plan text for the PDF only, so the main table fits page 1. Same facts as data.json: update both together.
    PDF_FREE={"Google Antigravity":"App, mobile, CLI, IDE extensions and Python SDK; weekly agent quota; Gemini Helium and Gemini Hydrogen",
              "Mudbase Studio":"1,000 credits/month (no rollover); free hosting for 14 days, then $5/mo per site; 1 GB bandwidth/month; badge",
              "Mythex":"5 credits/day (up to 30/month) + 10 Cloud credits/month; up to 3 published apps; badge; no card",
              "VULK":"100 credits, once; basic model; apps with a backend; publish to vulk.space; code export",
              "Macaly":"1M credits/month; 1 published project on a Macaly domain; 1 GB traffic; no card",
              "Zite":"50 credits/month, 10 AI messages/day; unlimited apps and users; 5,000 database records",
              "GenVibe":"20 credits to start (one-off), no card; web and mobile apps; hosting on a genvibe.app address",
              "Taskade Genesis":"Deploy 3 AI apps, 1 AI agent, 10 automation runs/month; no monthly AI credits (you earn them)"}
    def pub_cell(t):
        P=t.get("publish"); return f'<span class="pub {PUBCLS.get(P["answer"],"na")}">{E(P["answer"])}</span>' if P else ""
    def paid_cell(t):
        return f'<b>£{t["paid_gbp"]:.2f}</b> <span class="usd">${U(t["paid_usd"])}</span><div class="sub">{E(t["paid_plan"])}</div>'
    rows_html="".join(f'<tr class="grp"><td colspan="4">{E(g)}</td></tr>'+"".join(
        f'<tr><td class="tool">{E(t["tool"])}</td><td>{E(PDF_FREE.get(t["tool"]) or FREE_SHORT.get(t["tool"],free_txt(t)))}</td><td>{pub_cell(t)}</td><td>{paid_cell(t)}</td></tr>'
        for t in sorted(ts,key=lambda t:t["tool"].lower())) for g,ts in groups)
    pubs=[t for t in T if t.get("publish") and t["publish"]["answer"]!="No hosting"]
    order={"Yes":0,"No":1,"Not stated":2}
    pub_rows="".join(f'<tr><td class="tool">{E(t["tool"])}</td><td>{pub_cell(t)}</td><td>{E(t["publish"]["text"])}</td></tr>'
        for t in sorted(pubs,key=lambda t:(order.get(t["publish"]["answer"],9),t["tool"].lower())))
    nohost=", ".join(t["tool"] for t in T if t.get("publish",{}).get("answer")=="No hosting")
    def first_sentence(x): m=re.match(r"(.+?[.!?])(\s|$)",x); return m.group(1) if m else x
    changes=[c for c in LOG if c["date"]>since]
    ch_html="".join(f'<li><b>{dlong(c["date"])}, {E(c["tool"])}:</b> {E(first_sentence(c["change"]))}</li>' for c in changes) or "<li>No changes logged.</li>"
    yearly=[t["tool"] for t in T if t.get("billing")=="annual"]
    sheet=f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><title>The Free Plan Cheat Sheet</title><style>
@page{{size:A4;margin:10mm 11mm 10mm}}
body{{font-family:Inter,"Inter Variable",sans-serif;color:#1f2933;font-size:7.2pt;line-height:1.16;margin:0}}
.kick{{color:#1f6f54;font-weight:700;letter-spacing:.12em;font-size:7.5pt}}h1{{font-size:16pt;margin:1px 0 2px}}h2{{font-size:11pt;margin:8px 0 3px}}
.lead{{color:#52606d;font-size:8.6pt;margin:0 0 4px}}.chips span{{display:inline-block;background:#e6f2ec;color:#1f6f54;border-radius:9px;padding:2px 9px;margin:0 5px 0 0;font-weight:600;font-size:7.8pt}}
table{{width:100%;border-collapse:collapse;margin-top:5px}}th{{text-align:left;font-size:6.6pt;letter-spacing:.08em;color:#52606d;border-bottom:2px solid #1f6f54;padding:3px 4px}}
td{{padding:1.4px 4px;border-bottom:1px solid #e4e7eb;vertical-align:top}}tr{{break-inside:avoid}}.grp td{{background:#f0f4f8;font-weight:700;font-size:8pt}}
.tool{{font-weight:700;white-space:nowrap}}.usd{{color:#7b8794}}.sub{{color:#7b8794;font-size:6.5pt}}
.pub{{font-weight:700;border-radius:7px;padding:1px 6px;font-size:7.6pt;white-space:nowrap}}.yes{{background:#e3f6ea;color:#1b7a43}}.no{{background:#fde8e8;color:#b42318}}.na{{background:#eef0f2;color:#52606d}}
.note{{color:#7b8794;font-size:7.4pt;margin-top:6px}}ul{{margin:4px 0;padding-left:16px}}li{{margin:2px 0}}
.warn{{border:1px solid #e8a87c;background:#fff6ef;border-radius:7px;padding:5px 9px;margin:7px 0}}.warn b{{color:#b54708}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:7px}}.card{{border:1px solid #e4e7eb;border-radius:7px;padding:6px 9px;break-inside:avoid}}.card b{{display:block;margin-bottom:2px}}
.cta{{background:#1f6f54;color:#fff;border-radius:8px;padding:6px 11px;margin-top:7px;break-inside:avoid}}.cta h3{{margin:0 0 2px;font-size:10pt}}
.p2{{break-before:page}}.p2 td,.p2 li,.card{{font-size:7.2pt}}.warn{{font-size:7.4pt}}
</style></head><body>
<div class="kick">FREETIERWATCH · FREETIERWATCH.CO.UK</div>
<h1>The Free Plan Cheat Sheet: AI app builders, {month(today)}</h1>
<p class="lead">What {len(T)} AI app builders and coding tools give you for free, whether you can publish for free, and the cheapest paid plan in £ if you outgrow it.</p>
<div class="chips"><span>Checked {drange(lo,hi)}</span><span>From each tool's official pricing page</span><span>£ at 1 USD = {FX["usd_gbp"]} GBP</span></div>
<table><thead><tr><th>TOOL</th><th>FREE PLAN</th><th>PUBLISH FREE?</th><th>CHEAPEST PAID / MONTH</th></tr></thead><tbody>{rows_html}</tbody></table>

<div class="p2"><h2>Can you publish for free?</h2>
<p class="lead" style="font-size:8.6pt">Checked {drange(min(t["publish"]["checked"] for t in pubs),max(t["publish"]["checked"] for t in pubs))}. {E(nohost)} are coding tools: they don't host apps, so you publish the code with a separate hosting service.</p>
<table><tbody>{pub_rows}</tbody></table>
<h2>What changed since the last edition ({dlong(since)})</h2><ul>{ch_html}</ul>
<div class="warn"><b>Closing: Firebase Studio shuts on 22 March 2027.</b> New sign-ups and new workspaces stopped on 22 June 2026. Apps already deployed to Firebase keep running. Free alternatives side by side: freetierwatch.co.uk/{FB_SLUG}</div>
<h2>Gotchas that catch people out</h2><div class="grid">
<div class="card"><b>"Cheapest" often means yearly</b>{E(", ".join(yearly))}: the lowest price shown needs a year paid upfront.</div>
<div class="card"><b>Credits aren't comparable</b>Tokens, messages, credits and workload units are different units. Compare what you can build in a week, not the headline number.</div>
<div class="card"><b>Branding on free apps</b>Several free plans add the tool's badge or branding to published apps. The publishing table says which.</div>
<div class="card"><b>Commercial use</b>Some free plans are for non-commercial use only. Check the terms before you put a client or business site on a free plan.</div>
</div>
<div class="cta"><h3>Free plans change all the time. Get updates weekly.</h3>One short email every Monday when a free plan or price changes. Live table, dated and in £: <b>freetierwatch.co.uk</b></div>
<p class="note">£ prices converted from US$ at the mid-market rate on {dlong(FX["date"])}, except where a tool publishes its own UK price. Prices exclude VAT unless stated. "Billed yearly" means the monthly price only applies if you pay for the year upfront. Free plans change often: check the official pricing page before you pay.</p>
<p class="note">FreeTierWatch is independent and not affiliated with any tool listed. Some links on the site may be affiliate links; that never changes what goes in the table. Generated {dlong(today)} from FreeTierWatch's tracker data; each tool's sources are linked on freetierwatch.co.uk.</p></div>
</body></html>'''
    tmp=tempfile.mkdtemp(); src=os.path.join(tmp,"sheet.html"); out=os.path.join(tmp,"sheet.pdf")
    open(src,"w").write(sheet)
    subprocess.run([os.environ.get("CHROME","chromium"),"--headless","--no-pdf-header-footer","--disable-gpu",f"--print-to-pdf={out}",f"file://{src}"],check=True,capture_output=True)
    pages=int(re.search(r"Pages:\s+(\d+)",subprocess.run(["pdfinfo",out],capture_output=True,text=True,check=True).stdout).group(1))
    shutil.copy(out,"downloads/free-plan-cheat-sheet.pdf"); shutil.copy(out,"cheatsheet.pdf")
    subprocess.run(["pdftoppm","-r","80","-png","-f","1","-l","1","-singlefile",out,"cheat-sheet/page-1"],check=True)
    json.dump({"edition":today,"since":since,"tools":len(T),"pages":pages,"checked_from":lo,"checked_to":hi},open("downloads/cheat-sheet.json","w"),indent=1)
    shutil.rmtree(tmp); print(f"cheat sheet: {pages} pages, {len(T)} tools, changes since {since}")
    subprocess.run([sys.executable,"build.py"],check=True,stdout=subprocess.DEVNULL)
