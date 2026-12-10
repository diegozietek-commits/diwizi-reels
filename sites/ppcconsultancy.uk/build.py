#!/usr/bin/env python3
"""Static site generator for ppcconsultancy.uk (UK sister site of googleadsfreelancer.com).

Usage:  python3 build.py            -> writes ./dist
Pages content lives in pages_core.py and pages_services.py.
"""
import hashlib
import html
import json
import os
import re
import shutil
from datetime import date

from pages_core import PAGES as CORE
from pages_services import PAGES as SERVICES
from pages_expansion import PAGES as EXPANSION
from pages_b2b import PAGES as B2B  # Nov 2026: B2B sector pages (manufacturing, construction, fintech, accountants)
from pages_lists import PAGES as LISTS  # Nov 2026: UK comparison lists and the directory of independent consultants
from pages_growth import PAGES as GROWTH  # Nov 2026: performance marketing, lead generation, marketing consultant
from pages_guides import PAGES as GUIDES, GUIDE_SLUGS, HUB_SLUG as GUIDES_HUB  # Nov 2026: /guides/ (one page per panel message)

SITE = "https://ppcconsultancy.uk"
SISTER = "https://googleadsfreelancer.com"  # US/global site; hreflang pairs below
NAME = "Diego Willian Zietek"
BRAND = "PPC Consultancy"
CAL_EVENT_SLUG = "ppc-consultancy-call"  # event type on Cal.com under the diwizi account; checked 200 before deploy
CAL = f"https://cal.com/diwizi/{CAL_EVENT_SLUG}"  # "Book a call": primary CTA; opens the embed modal when loaded, else a new tab
CAL_LP = "https://cal.com/diwizi/landing-page"  # on /landing-pages/ every Book a call opens this event instead (checked 200, 12 Oct 2026)
CAL_LINK_ATTRS = 'target="_blank" rel="noopener"'  # every Cal.com link carries these so the no-embed fallback opens a new tab
INDEXNOW_KEY = "bbfee0e8e49f03302cf70bec6c028043"  # public by design: served as /<key>.txt, read by sites/indexnow.py after each deploy
FORM_URL = "/contact/#form"  # "Get a quote": secondary CTA, the lead form
# 12 Oct 2026: floating contact buttons and the "Services" hover menu (same pattern as diwizi.com).
NAV_SUB_CSS = ('<style id="nav-sub-css">header.top .wrap{position:relative}.nav-sub{display:inline-flex;align-items:center}'
               '.nav-sub-link{display:inline-flex;align-items:center;gap:5px;position:relative}.nav-sub-chev{transition:transform .15s}'
               '.nav-sub-link::after{content:"";position:absolute;left:-16px;right:-16px;top:100%;height:46px}'
               '.nav-sub:hover .nav-sub-chev,.nav-sub.open .nav-sub-chev,.nav-sub:focus-within .nav-sub-chev{transform:rotate(180deg)}'
               '.nav-sub-panel{display:none;position:absolute;left:0;right:0;top:100%;margin-top:8px;background:var(--bg);border:1px solid var(--line);border-radius:12px;'
               'box-shadow:0 18px 50px rgba(0,0,0,.14);padding:22px 26px 18px;z-index:80;gap:6px 28px;text-align:left}'
               '.nav-sub-panel::before{content:"";position:absolute;left:0;right:0;top:-22px;height:22px}'
               '.nav-sub:hover .nav-sub-panel,.nav-sub.open .nav-sub-panel,.nav-sub:focus-within .nav-sub-panel{display:grid}'
               '.nav-sub-col h4{font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);margin:0 0 8px}'
               '.nav-sub-col a{display:block;font-size:14px;font-weight:500;color:var(--fg);padding:5px 0;line-height:1.35;text-decoration:none}'
               '.nav-sub-col a:hover{color:var(--accent)}.nav-sub-all{grid-column:1/-1;margin-top:10px;padding-top:12px;border-top:1px solid var(--line);font-size:14px;font-weight:600;color:var(--accent);text-decoration:none}'
               '@media (max-width:720px){.nav-sub-panel{display:none!important}}</style>')
FLOAT_CTA_CSS = ('<style id="float-cta-css">.float-cta{position:fixed;z-index:70;display:flex;gap:8px}.float-cta[hidden]{display:none}'
                 '.float-cta a{display:inline-flex;align-items:center;justify-content:center;gap:8px;font-weight:600;font-size:14px;line-height:1;border-radius:999px;padding:13px 18px;text-decoration:none;white-space:nowrap}'
                 '.float-cta a svg{flex:none}.float-call{background:var(--accent);color:var(--accent-fg);box-shadow:0 10px 28px rgba(26,86,219,.28)}'
                 '.float-quote{background:var(--bg);color:var(--fg);border:1.5px solid var(--line);box-shadow:0 10px 28px rgba(0,0,0,.12)}.float-quote:hover{border-color:var(--accent);color:var(--accent)}'
                 '@media (min-width:721px){.float-cta{right:22px;bottom:22px}}'
                 '@media (max-width:720px){.float-cta{left:0;right:0;bottom:0;padding:10px 12px calc(10px + env(safe-area-inset-bottom));background:var(--bg);border-top:1px solid var(--line)}'
                 '.float-cta a{flex:1;padding:13px 8px;box-shadow:none;font-size:13.5px}body.float-cta-on{padding-bottom:74px}}</style>')
FLOAT_CTA_JS = ('<script id="float-cta-js">(function(){var d=document,w=window;'
                'd.querySelectorAll(".nav-sub").forEach(function(s){var a=s.querySelector(".nav-sub-link");if(!a)return;var touch=w.matchMedia("(hover: none)").matches,tm=null;'
                'if(!touch){s.addEventListener("mouseenter",function(){clearTimeout(tm);s.classList.add("open");a.setAttribute("aria-expanded","true")});'
                's.addEventListener("mouseleave",function(){clearTimeout(tm);tm=setTimeout(function(){s.classList.remove("open");a.setAttribute("aria-expanded","false")},280)})}'
                'a.addEventListener("click",function(e){if(touch&&!s.classList.contains("open")){e.preventDefault();s.classList.add("open");a.setAttribute("aria-expanded","true")}});'
                'd.addEventListener("click",function(e){if(!s.contains(e.target)){s.classList.remove("open");a.setAttribute("aria-expanded","false")}});'
                'd.addEventListener("keydown",function(e){if(e.key==="Escape"){s.classList.remove("open");a.setAttribute("aria-expanded","false");a.blur()}})});'
                'var c=d.getElementById("float-cta");if(!c)return;var alvos=[].slice.call(d.querySelectorAll(".hero .cta-row,.ctabox,#form,[id*=consent],[class*=consent-banner],[class*=cookie]")),vis={},rolou=false,n=0;'
                'function upd(){var tapa=!rolou||Object.keys(vis).some(function(k){return vis[k]});if(tapa){c.setAttribute("hidden","");d.body.classList.remove("float-cta-on")}else{c.removeAttribute("hidden");d.body.classList.add("float-cta-on")}}'
                'if("IntersectionObserver" in w){var io=new IntersectionObserver(function(es){es.forEach(function(e){vis[e.target.__k||(e.target.__k="k"+(n++))]=e.isIntersecting&&e.target.offsetParent!==null});upd()},{threshold:0.05});alvos.forEach(function(el){io.observe(el)})}'
                'function sc(){rolou=w.scrollY>320;upd()}w.addEventListener("scroll",sc,{passive:true});sc();'
                'c.addEventListener("click",function(e){var a=e.target.closest("a");if(!a)return;(w.dataLayer=w.dataLayer||[]).push({event:"cta_flutuante",cta:a.getAttribute("data-cta"),pagina:location.pathname});'
                'if(a.getAttribute("href")==="#form"){var t=d.getElementById("form");if(t){e.preventDefault();t.scrollIntoView({behavior:"smooth",block:"start"})}}});})();</script>')
NAV_SUB_CHEV = '<svg class="nav-sub-chev" width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1 3l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
NAV_SUB_SKIP = ("Working with me",)  # footer groups that are not services


def services_menu_html():
    """The 'Services' item of the top nav: a hover panel with every service page, one column per footer group."""
    cols = []
    for title, slugs in FOOTER_GROUPS:
        if title in NAV_SUB_SKIP:
            continue
        links = "".join(f'<a href="{url_for(s)}">{esc(BY_SLUG[s]["short"])}</a>' for s in slugs)
        cols.append(f'<div class="nav-sub-col"><h4>{esc(title)}</h4>{links}</div>')
    return ('<div class="nav-sub"><a href="/#services" class="nav-sub-link" aria-haspopup="true" aria-expanded="false">Services' + NAV_SUB_CHEV + '</a>'
            f'<div class="nav-sub-panel" style="grid-template-columns:repeat({len(cols)},1fr)" aria-label="Services">' + "".join(cols)
            + '<a class="nav-sub-all" href="/pricing/">Pricing and how I work &rarr;</a></div></div>')


def float_cta_html(p):
    """Floating 'Book a call' and 'Get a quote' buttons; only on pages that carry the lead form, so 'Get a quote' can scroll to it."""
    if p.get("no_form"):
        return ""
    cal_ico = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/></svg>'
    msg_ico = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 4h16v12H7l-3 3z"/></svg>'
    return (f'<div id="float-cta" class="float-cta" hidden aria-label="Contact"><a class="float-call" href="{CAL}" {CAL_LINK_ATTRS} data-cta="call">{cal_ico}Book a call</a>'
            f'<a class="float-quote" href="#form" data-cta="quote">{msg_ico}Get a quote</a></div>' + FLOAT_CTA_JS)


# No price of the practice is published on the site (owner, 3 Nov 2026; the landing page list published on 12 to 19 Oct
# 2026 was withdrawn). The /landing-pages/ plan cards say "Price on request" and link to the form; management, audit,
# setup and consulting fees were never published. Rendered through {{lp_pricing}}.
LP_DAYS, LP_DAY = "working days", "working day"
LP_FULL_TRACKING = "Full tracking (GA4, Tag Manager, enhanced conversions, Meta Conversions API, Consent Mode v2)"
LP_BADGES = ["Google Ads ready", "Meta Ads ready", "Microsoft Ads ready", "SEO ready", "AI ready", "Mobile first", "UK GDPR and PECR ready"]
LP_NOTES = ("<p>Prices in pounds, ex VAT. Half on approval of the written scope, half on delivery, by bank transfer. No card payments. "
            "Irish businesses are invoiced in euros.</p>"
            "<p>Without hosting, you receive the HTML files installed on your host or on a subdomain you control. With hosting, the page "
            "lives under your domain on infrastructure I manage, for a monthly amount quoted with the page.</p>"
            "<p>Code, domain, hosting account and tracking accounts stay in your name from day one. Campaign management on its own is "
            'quoted from the form or a call; <a href="/pricing/">pricing</a> explains how.</p>')
LP_FORM_EXAMPLE = ("Example: we sell commercial boiler servicing contracts in Leeds, the traffic comes from Google Ads, and today "
                   "the campaign lands on the homepage. We need it live before the 1st.")
# What the visitor can pick in the landing page form: data-p (sent to GA4 as `product`), label, and the value
# sent with the enquiry (under 20 characters).
LP_NEEDS = [("page_simple", "Simple landing page", "Simple page"), ("page", "Performance landing page", "Performance page"),
            ("page_management", "Performance page + campaign management", "Page + management"),
            ("website_basic", "Basic website, 3 to 5 pages", "Basic website"),
            ("website", "Performance website, 5 to 8 pages", "Performance website"),
            ("variant", "Extra variant for A/B testing", "A/B variant"), ("tracking", "Tracking setup only", "Tracking only"),
            ("care", "Hosting and maintenance", "Maintenance"), ("white_label", "White label page for my agency", "White label page"),
            ("not_sure", "Not sure yet", "Not sure yet")]
LP_CSS = ('<style id="lp-css">#prices,#form{scroll-margin-top:76px}'
          '.tiers{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:18px;align-items:start}'
          '.tier{position:relative;background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:22px 20px 20px;display:flex;flex-direction:column}'
          '.tier.rec{background:var(--bg);border:2px solid var(--accent)}.tier h3{margin:0 0 10px;font-size:19px;line-height:1.3}'
          '.tier .tag{position:absolute;top:-12px;left:18px;background:var(--accent);color:var(--accent-fg);font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;padding:3px 10px;border-radius:999px}'
          '.pv{font-size:30px;font-weight:700;letter-spacing:-.02em;line-height:1.15}.pv.q{font-size:22px}'
          '.pv small{display:block;font-size:14px;font-weight:600;color:var(--muted);letter-spacing:0;margin-top:4px}'
          '.prazo{display:block;color:var(--muted);font-size:14px;margin:6px 0 14px}'
          '.tier ul{list-style:none;padding:0;margin:0 0 18px;display:grid;gap:7px;font-size:15px}'
          '.tier li{display:grid;grid-template-columns:18px 1fr;gap:8px;line-height:1.45}'
          '.mk{font-weight:700;text-align:center}.mk.ok{color:var(--ok)}.mk.dt,.mk.nx{color:var(--muted)}.tier li.off span:last-child{color:var(--muted)}'
          '.tier-cta{margin-top:auto;display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center}.tier-cta .lk{font-weight:600;font-size:15px}'
          '.tiers-h{margin:34px 0 20px;font-size:20px}.tags+.tiers-h{margin-top:18px}'
          '.addons-h{margin:36px 0 12px}.addons{display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:12px}'
          '.addon{border:1px solid var(--line);border-radius:10px;padding:16px;background:var(--bg)}.addon h4{margin:0 0 4px;font-size:16px}'
          '.addon-price{font-weight:700;font-size:20px;letter-spacing:-.01em;color:var(--accent)}.addon p{margin:6px 0 8px;font-size:14.5px;color:var(--muted)}'
          '.addon a{font-size:14.5px;font-weight:600}.lp-prices .note{margin-top:24px}.lp-prices .note p{margin:6px 0}</style>')



def lp_pricing_html():
    """Plan cards for /landing-pages/: a landing page grid (Simple, Performance, Performance + management) and a website
    grid (Basic, Performance), each with what it includes and its delivery time. No price is published (owner, 3 Nov
    2026): every card says "Price on request" and its link opens the form with the matching option ticked."""
    tick, dot, cross = '<span class="mk ok">&#10003;</span>', '<span class="mk dt">&#8226;</span>', '<span class="mk nx">&#215;</span>'

    def li(mark, text, off=False):
        return f'<li{" class=" + chr(34) + "off" + chr(34) if off else ""}>{mark}<span>{text}</span></li>'

    def feats(level, kind, pages, variant, mgmt, hosting, delivery):
        """level: simple or perf; kind: page or site; variant: no, addon or included."""
        simple = level == "simple"
        rows = [
            li(tick, "Copy from your material and a short questionnaire" if simple else "Copy written from an interview with you"),
            li(tick, "Design: a template in your brand" if simple else "Design made for you, mobile first"),
            li(tick, "Hand coded HTML, no WordPress"),
            li(tick, "Google Ads ready and Meta Ads ready"),
            li(tick, ("SEO: the basics, title, description and an indexable page" if kind == "page" else
                      "SEO: the basics, title, description and indexable pages") if simple else "SEO ready and AI ready"),
            li(tick, ("Tracking: GA4, Tag Manager and the conversion of one ad platform" if kind == "page" else
                      "Tracking: GA4, Tag Manager and one conversion") if simple else LP_FULL_TRACKING),
            li(tick, "Form to your email and a WhatsApp button" if simple else "Call and WhatsApp tracking, form to your CRM"),
            li(tick, "Cookie banner and privacy page text"),
            li(tick, "One revision round" if simple else "Two revision rounds"),
            li(dot, f"Pages: {pages}"),
        ]
        rows.append({"no": li(cross, "Extra variant for A/B testing", off=True),
                     "addon": li(dot, "Extra variant for A/B testing: add on, quoted with the page"),
                     "included": li(tick, "Extra variant for A/B testing")}[variant])
        rows.append(li(tick, "Campaign management by the same person") if mgmt
                    else li(cross, "Campaign management by the same person", off=True))
        rows.append(li(dot, f"Hosting and maintenance: {hosting}"))
        rows.append(li(dot, f"Delivery: {delivery}"))
        return "<ul>" + "".join(rows) + "</ul>"

    price = '<div class="pv q">Price<small>on request</small></div>'

    def cta(need):
        return (f'<div class="tier-cta"><a class="btn" href="{CAL}" {CAL_LINK_ATTRS}>Book a call</a>'
                f'<a class="lk" href="#form" data-need="{need}">Ask for the price</a></div>')

    optional = "optional, quoted with the page"
    pages_grid = (
        f'<div class="tier"><h3>Simple landing page</h3>{price}<span class="prazo">Live in 2 to 4 {LP_DAYS}</span>'
        f'{feats("simple", "page", "1 page", "no", False, optional, f"2 to 4 {LP_DAYS}")}{cta("page_simple")}</div>'
        f'<div class="tier"><h3>Performance landing page</h3>{price}<span class="prazo">Live in 3 to 5 {LP_DAYS}</span>'
        f'{feats("perf", "page", "1 page", "addon", False, optional, f"3 to 5 {LP_DAYS}")}{cta("page")}</div>'
        f'<div class="tier rec"><span class="tag">Most complete</span><h3>Performance page + campaign management</h3>'
        f'<div class="pv q">Special price on request</div><span class="prazo">Page and media, one quote</span>'
        f'{feats("perf", "page", "1 page, plus a new page or two tests every month", "included", True, "in the quote", f"3 to 5 {LP_DAYS} for the page")}'
        f'{cta("page_management")}</div>'
    )
    sites_grid = (
        f'<div class="tier"><h3>Basic website, 3 to 5 pages</h3>{price}<span class="prazo">Live in 1 week</span>'
        f'{feats("simple", "site", "3 to 5 pages", "no", False, optional, "1 week")}{cta("website_basic")}</div>'
        f'<div class="tier"><h3>Performance website, 5 to 8 pages</h3>{price}<span class="prazo">Live in 1 to 2 weeks</span>'
        f'{feats("perf", "site", "5 to 8 pages", "addon", False, optional, "1 to 2 weeks")}{cta("website")}</div>'
    )
    addons = [
        ("Extra variant for A/B testing", "variant", "A second version of a Performance page, built to test one hypothesis against the first."),
        ("Tracking setup on its own", "tracking", "GA4, Tag Manager, the Meta Conversions API, enhanced conversions and consent mode on a site I did not build. About one week."),
        ("Basic maintenance", "care", "Hosting under your domain, SSL, backups and a warning if the site goes down. Changes are quoted separately. Month by month."),
        ("Full maintenance", "care", "Hosting under your domain, SSL, backups, updates, a monthly tag check and one hour of changes a month. Month by month."),
        ("White label page for agencies", "white_label", "The Performance campaign page with no branding of mine, delivered under your agency's name."),
    ]
    addon_html = "".join(f'<div class="addon"><h4>{t}</h4><div class="addon-price">On request</div><p>{d}</p>'
                         f'<a href="#form" data-need="{n}">Ask for the price</a></div>' for t, n, d in addons)
    badges = "".join(f"<li>{b}</li>" for b in LP_BADGES)
    # An "Ask for the price" link ticks the matching option in the form before the page scrolls to it.
    js = ("<script>(function(){var g=document.getElementById('lp-prices');if(!g)return;"
          "g.addEventListener('click',function(e){var a=e.target.closest('a[data-need]');if(!a)return;var f=document.getElementById('form');if(!f)return;"
          "var r=f.querySelector('input[name=need][data-p='+a.getAttribute('data-need')+']');if(r)r.checked=true});})();</script>")
    return (
        f'<div class="lp-prices" id="lp-prices">'
        f'<ul class="tags">{badges}</ul>'
        f'<h3 class="tiers-h">Landing pages</h3><div class="tiers">{pages_grid}</div>'
        f'<h3 class="tiers-h">Business websites</h3><div class="tiers tiers-2">{sites_grid}</div>'
        f'<h3 class="addons-h">Add ons and standalone items</h3><div class="addons">{addon_html}</div>'
        f'<div class="note">{LP_NOTES}</div></div>{js}'
    )

def lp_form_html(slug):
    """The landing page form: what is needed, hosting, ads today, contact, the brief. Same id, endpoint and script as the main form."""
    def pills(name, opts, required=True):
        return "".join(f'<label class="pill"><input type="radio" name="{name}" value="{esc(o[-1])}" data-{"p" if name == "need" else "h" if name == "hosting" else "a"}="{o[0]}"'
                       f'{" required" if required else ""}><span>{esc(o[1])}</span></label>' for o in opts)
    hosting = [("x", "Not decided yet"), ("0", "Without hosting, on my host"), ("1", "With hosting")]
    ads = [("none", "Not yet"), ("google", "Google Ads"), ("meta", "Meta Ads"), ("both", "Google Ads and Meta Ads")]
    return f"""<form id="form" class="lead" data-form="landing_page" method="post" action="{FORM_ENDPOINT}" novalidate>
<input type="hidden" name="subject" value="New landing page enquiry from {BRAND}">
<input type="hidden" name="from_name" value="{BRAND}">
<input type="hidden" name="page" value="{SITE.split("//", 1)[1]}{url_for(slug)}">
<input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<fieldset><legend>What do you need?</legend><div class="pills">{pills("need", LP_NEEDS)}</div></fieldset>
<fieldset><legend>Hosting</legend><div class="pills">{pills("hosting", hosting)}</div></fieldset>
<fieldset><legend>Do you run ads today?</legend><div class="pills">{pills("ads_today", ads)}</div></fieldset>
<div class="row2">
<label>Name<input type="text" name="name" autocomplete="name" required></label>
<label>Work email<input type="email" name="email" autocomplete="email" required></label>
</div>
<div class="row2">
<label>Website, or the domain the page will use<span class="pfx"><span aria-hidden="true">https://</span><input type="text" name="website" inputmode="url" autocomplete="url" autocapitalize="off" spellcheck="false" placeholder="yourcompany.com" required></span></label>
<label><span>Phone <small>(optional)</small></span><input type="tel" name="phone" autocomplete="tel"></label>
</div>
<label>What should the page sell, and to whom?<textarea name="message" rows="4" required placeholder="{esc(LP_FORM_EXAMPLE)}"></textarea></label>
<div class="cta-row"><button class="btn" type="submit">Get my quote</button><span class="form-note">I read every message myself and reply with a price within one {LP_DAY}. No newsletter, no list, no follow-up sequence.</span></div>
<p class="form-status" role="status" aria-live="polite"></p>
</form>"""


def hero_cta_html(slug):
    """Hero buttons: Book a call first; Get a quote goes to the form (on /landing-pages/ the one on that page)."""
    book = f'<a class="btn" href="{CAL}" {CAL_LINK_ATTRS}>Book a call</a>'
    if slug == "contact":
        return f'<div class="cta-row">{book}<span class="form-note">Prefer to write? Use the form below.</span></div>'
    if slug == "landing-pages":
        return f'<div class="cta-row">{book}<a class="btn ghost" href="#form">Get a quote</a><a class="btn ghost" href="#prices">See the plans</a></div>'
    more = "#services" if slug == "index" else ("/#services" if slug == "pricing" else "/pricing/")
    return f'<div class="cta-row">{book}<a class="btn ghost" href="{FORM_URL}">Get a quote</a><a class="btn ghost" href="{more}">View services &amp; pricing</a></div>'

# Form receiver on diwizi.com (12 Oct 2026): sends to hello@ from the HostGator server itself, because Web3Forms mail
# stopped reaching that inbox. It only accepts the two sites as Origin. HostGator ModSecurity answers 406 when a whole
# field value is an http(s) URL, so "page" and "website" go without the scheme (FORM_JS strips it from any such field).
FORM_ENDPOINT = "https://diwizi.com/site-lead.php"
BUDGET_BANDS = [("under_2k", "Under £2K / month"), ("2k_10k", "£2K to £10K"), ("10k_40k", "£10K to £40K"), ("40k_plus", "£40K+")]
MAIL = "hello@ppcconsultancy.uk"  # since 2 Nov 2026: Cloudflare Email Routing on the zone forwards it to hello@diwizi.com
MAIL_USER, MAIL_DOMAIN = MAIL.split("@")
BRAND_SPRITE = "marcas-en-v3.webp"  # 6410x104 transparent sprite, 20 logos, trailing gap for a seamless loop
PARENT = "https://diwizi.com/"
PERSON_ID = "https://diwizi.com/#diego"  # same Person node on diwizi.com, googleadsfreelancer.com and ppcconsultancy.uk
OG_IMAGE = "og.jpg"  # 1200x630 share image in assets/
TODAY = date.today().isoformat()

PHOTO = os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "diego.jpg"))

PROOF_DEFAULT = [("14+", "years in paid media"), ("1", "consultant on your account"), ("Flat fee", "never a % of ad spend"), ("Your", "accounts, tags and pages stay with you")]
PROOF_GOOGLE = [("14+", "years in paid media"), ("651", "quote requests in a month, health plan reseller"), ("1", "senior consultant on the account"), ("Shell", "Pontomais and TIM, among the brands worked on")]
PROOF_BY_SLUG = {
    "index": PROOF_GOOGLE, "ppc-management": PROOF_GOOGLE, "performance-marketing": PROOF_GOOGLE, "google-ads-management": PROOF_GOOGLE, "ppc-consultant-london": PROOF_GOOGLE,
    "ppc-consultant-manchester": PROOF_GOOGLE, "ppc-consultant-birmingham": PROOF_GOOGLE, "ppc-consultant-leeds": PROOF_GOOGLE, "ppc-consultant-bristol": PROOF_GOOGLE,
    "results": None,
    "ppc-audit": [("1", "fixed price, quoted up front"), ("5 to 7", "working days to deliver"), ("0", "obligation afterwards"), ("14+", "years reading accounts")],
    "b2b-ppc": [("Pipeline", "is the number reported"), ("CRM", "stages fed back to the platforms"), ("Search", "on Google and Microsoft first"), ("Flat fee", "never a % of ad spend")],
    "landing-pages": [("1", "page per intent, not per campaign"), ("Built", "by me, not specced to a queue"), ("Tracked", "before it goes live"), ("3 to 8", "page websites, also in scope")],
    "conversion-tracking": [("1", "source of truth"), ("0", "double-counted leads"), ("GA4 + GTM", "plus offline import"), ("Fixed", "price, quoted up front")],
}
GTM_ID = "GTM-TZDFPPMX"
GA4_ID = "G-0BKDL0DY6F"
# Guard before GTM: automated browsers (navigator.webdriver, HeadlessChrome) never load GTM, so tests and
# scanners stay out of GA4. /?internal=1 sets a 1-year first-party cookie (/?internal=0 clears it); while it
# is set every page pushes traffic_type:'internal' before GTM loads, for the GA4 internal-traffic filter.
GTM_GUARD = ("<script>(function(w,d){var n=w.navigator||{},q=w.location.search,c='dz_internal';"
             "if(/[?&]internal=1(&|$)/.test(q))d.cookie=c+'=1; max-age=31536000; path=/; SameSite=Lax; Secure';"
             "else if(/[?&]internal=0(&|$)/.test(q))d.cookie=c+'=; max-age=0; path=/; SameSite=Lax; Secure';"
             "w.__noGTM=!!(n.webdriver||/HeadlessChrome/i.test(n.userAgent||''));"
             "if(new RegExp('(^|; ?)'+c+'=1').test(d.cookie)){w.dataLayer=w.dataLayer||[];w.dataLayer.push({traffic_type:'internal'});}"
             "})(window,document);</script>")
GTM_HEAD = GTM_GUARD + ("<script>(function(w,d,s,l,i){if(w.__noGTM)return;w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
            "var f=d.getElementsByTagName(s)[0],j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;"
            "j.src='https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);"
            "})(window,document,'script','dataLayer','" + GTM_ID + "');</script>")
# Consent Mode v2: everything denied until the visitor answers the banner (PECR / UK GDPR). Runs before GTM.
CONSENT_JS = ("<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}"
              "(function(){var c=null;try{c=localStorage.getItem('pc_consent')}catch(e){}"
              "var g=c==='granted'?'granted':'denied';"
              "gtag('consent','default',{ad_storage:g,ad_user_data:g,ad_personalization:g,analytics_storage:g,functionality_storage:'granted',security_storage:'granted',wait_for_update:500});"
              "window.__pcConsent=c;})();</script>")
CONSENT_BANNER = ('<div class="consent" id="consent" role="dialog" aria-live="polite" aria-label="Cookie choices" hidden>'
                  '<p>I use Google Analytics and Google Ads measurement to see which pages bring enquiries. Nothing is set until you choose. '
                  '<a href="/privacy/">What is collected</a>.</p>'
                  '<div class="consent-row"><button type="button" class="btn" data-c="granted">Accept</button>'
                  '<button type="button" class="btn ghost" data-c="denied">Reject</button></div></div>'
                  "<script>(function(){var b=document.getElementById('consent');if(!b)return;if(window.__pcConsent!=='granted'&&window.__pcConsent!=='denied')b.hidden=false;"
                  "b.addEventListener('click',function(e){var t=e.target.closest('button[data-c]');if(!t)return;var v=t.getAttribute('data-c');"
                  "try{localStorage.setItem('pc_consent',v)}catch(x){}"
                  "gtag('consent','update',{ad_storage:v,ad_user_data:v,ad_personalization:v,analytics_storage:v});"
                  "window.dataLayer.push({event:'consent_update',consent_state:v});b.hidden=true;});})();</script>")
GTM_BODY = ('<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=' + GTM_ID +
            '" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>')
# Cal.com appends email, attendeeName, phone, guestEmails (and can glue on a 2nd "?") to the
# redirect URL. Runs before GTM: keep the uid in window.__tyUid, then clear the bar to the
# bare path so nothing PII-shaped sits in the URL, browser history or referrer headers.
TY_LIMPA_JS = ("<script id=\"ty-limpa\">"
    "(function(){try{"
    "var q=new URLSearchParams(location.search.replace(/^\\?/,'').replace(/\\?/g,'&'));"
    "window.__tyUid=q.get('uid')||q.get('bookingUid')||q.get('bookingId')||'';"
    "var n=location.pathname+location.hash;"
    "if(n!==location.pathname+location.search+location.hash)history.replaceState(null,'',n);"
    "}catch(e){}})();"
    "</script>")
# Pushes clean dataLayer events for GTM: book_call_click, email_click (with link_url, cta_location).
CLICK_JS = ("<script>document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a');if(!a)return;"
            "var h=a.getAttribute('href')||'',ev=null;if(h.indexOf('cal.com')>-1)ev='book_call_click';else if(h.indexOf('#form')>-1)ev='quote_click';else if(h.indexOf('mailto:')===0)ev='email_click';"
            "if(!ev)return;var sec=a.closest('header')?'header':a.closest('footer')?'footer':a.closest('.mmenu')?'mobile_menu':"
            "(a.closest('.hero')?'hero':(a.closest('.ctabox')?'bottom_cta':'body'));"
            "window.dataLayer=window.dataLayer||[];window.dataLayer.push({event:ev,link_url:a.href,cta_location:sec});},true);</script>")
# The address is never written out in the HTML: links carry user and domain in data attributes and
# this script assembles them. Without JS the visitor sees "hello [at] ppcconsultancy.uk".
EMAIL_JS = ("<script>(function(){var l=document.querySelectorAll('a.em');for(var i=0;i<l.length;i++){var a=l[i],"
            "m=a.getAttribute('data-u')+'@'+a.getAttribute('data-d');a.href='mailto:'+m;"
            "a.textContent=(a.getAttribute('data-pre')||'')+m;}})();</script>")
# Lead form: posts via fetch to /api/lead, the receiver in worker.js on this site's own domain, which saves the enquiry and emails
# it. Only if that receiver kept nothing (a "relay_" answer or no answer) does the page post to FORM_ENDPOINT, the earlier script on
# diwizi.com, whose host began answering cross-site posts with a cookie challenge in Dec 2026. On success the page pushes
# generate_lead (budget_band, form_type, product, cta_location) and goes to /thanks/?src=form once GTM has handled the event (or
# after 1.5 s if GTM is blocked). If everything fails it shows, next to the button, a link that opens the visitor's email with
# the answers already filled in, plus the plain address, and pushes form_error (form_type, error_message).
FORM_JS = ("<script>(function(){var f=document.getElementById('form');if(!f)return;"
           "var st=f.querySelector('.form-status:not(.platforms-status)'),btn=f.querySelector('button'),w=f.querySelector('input[name=website]');"
           "function band(){var r=f.querySelector('input[name=budget]:checked');return r?r.value:''}"
           "function need(){var r=f.querySelector('input[name=need]:checked');return r?(r.getAttribute('data-p')||r.value):''}"
           "if(w)w.addEventListener('input',function(){var v=w.value.replace(/^\\s*https?:\\/\\//i,'');if(v!==w.value)w.value=v;});"
           "function fail(x){btn.disabled=false;try{console.warn('form not sent',x);(window.dataLayer=window.dataLayer||[]).push({event:'form_error',form_type:f.getAttribute('data-form')||'lead',error_message:String((x&&x.message)||x||'').slice(0,100)})}catch(e){}"
           "var m='" + MAIL_USER + "'+'@'+'" + MAIL_DOMAIN + "';"
           "var b=[];try{new FormData(f).forEach(function(v,k){if(typeof v==='string'&&v&&!/^(botcheck|subject|from_name)$/.test(k))b.push(k+': '+v)})}catch(e){}"
           "var h='mailto:'+m+'?subject='+encodeURIComponent('Website form, '+location.hostname)+'&amp;body='+encodeURIComponent(b.join('\\n'));"
           "st.innerHTML='The form could not be sent just now. <a href=\"'+h+'\"><strong>Send it by email instead</strong></a>, with your answers already filled in. Or write to <a href=\"mailto:'+m+'\">'+m+'</a>.';}"
           "f.addEventListener('submit',function(e){e.preventDefault();"
           "var pf=f.querySelector('input[name=platforms]'),ps=[].slice.call(f.querySelectorAll('input[name=platforms]:checked')).map(function(x){return x.value});"
           "var pst=f.querySelector('.platforms-status');if(pst)pst.textContent=ps.length?'':'Pick at least one platform.';"
           "if(pf&&!ps.length){pf.focus();return}if(!f.checkValidity()){f.reportValidity();return}"
           "if(f.botcheck.checked)return;"
           "var fd=new FormData(f);if(pf){fd.delete('platforms');fd.set('platforms',ps.join(', '))}var v=(w&&w.value||'').trim().replace(/^https?:\\/\\//i,'');fd.set('website',v);"
           "var bare=[];fd.forEach(function(x,k){if(typeof x==='string'&&/^\\s*https?:\\/\\/\\S*\\s*$/i.test(x))bare.push([k,x.trim().replace(/^https?:\\/\\//i,'')])});bare.forEach(function(x){fd.set(x[0],x[1])});"
           "btn.disabled=true;st.textContent='Sending\\u2026';"
           "function send(u){return fetch(u,{method:'POST',body:fd,headers:{'Accept':'application/json'}}).then(function(r){return r.json()})}"
           "send('/api/lead').catch(function(x){return{success:false,message:'relay_'+String((x&&x.message)||x)}})"
           ".then(function(j){return(j&&!j.success&&/^relay_/.test(j.message||''))?send(f.action):j}).then(function(j){"
           "if(!(j&&j.success))throw new Error((j&&j.message)||'error');"
           "var done=false;function go(){if(done)return;done=true;location.href='/thanks/?src=form'}"
           "window.dataLayer=window.dataLayer||[];"
           "window.dataLayer.push({event:'generate_lead',budget_band:band(),form_type:f.getAttribute('data-form')||'lead',product:need(),cta_location:location.pathname,eventCallback:go,eventTimeout:1500});"
           "setTimeout(go,1500);"
           "}).catch(fail);"
           "});})();</script>")
PAGES = CORE + SERVICES + EXPANSION + GROWTH + B2B + LISTS + GUIDES

# Text that cites a page which is not published yet is held back until that page exists:
# <!--if-page:guides/some-slug--> ... <!--/if-page-->. Added 16 Nov 2026 for the links to the UK B2B study, so the
# sentences that quote it appear on every page at the same build that publishes the study itself.
_IF_PAGE = re.compile(r"<!--if-page:([a-z0-9/-]+)-->(.*?)<!--/if-page-->", re.S)
_ALL_SLUGS = {p["slug"] for p in PAGES}
def _if_page(s):
    return _IF_PAGE.sub(lambda m: m.group(2) if m.group(1) in _ALL_SLUGS else "", s) if isinstance(s, str) else s
for _p in PAGES:
    for _k in ("body", "lead"):
        if _k in _p:
            _p[_k] = _if_page(_p[_k])
    if _p.get("faq"):
        _p["faq"] = [(q, _if_page(a)) for q, a in _p["faq"]]
BY_SLUG = {p["slug"]: p for p in PAGES}

NAV = [  # 12 Oct 2026: the four service items moved into the "Services" hover menu (services_menu_html)
    ("pricing", "Pricing"),
    ("results", "Results"),
    ("about", "About"),
] + ([(GUIDES_HUB, "Guides")] if GUIDES else [])

FAQ_SLUG = "faq"  # /faq/ is a sub-page of About
FOOTER_GROUPS = [
    ("Services", ["ppc-management", "performance-marketing", "lead-generation", "google-ads-management", "google-ads-consultant", "ppc-consultation", "ppc-audit", "landing-pages",
                  "conversion-tracking", "google-ads-small-business", "ecommerce-ppc"]),
    ("Platforms and sectors", ["facebook-ads-management", "microsoft-ads-management", "b2b-ppc", "manufacturing-marketing",
                               "construction-marketing", "fintech-marketing", "marketing-for-accountants",
                               "saas-ppc", "ppc-for-law-firms", "healthcare-ppc"]),
    ("Working with me", ["ppc-freelancer", "ppc-specialist", "marketing-consultant", "ppc-consultant-london", "ppc-consultant-manchester",
                         "ppc-consultant-birmingham", "ppc-consultant-leeds", "ppc-consultant-bristol",
                         "agency-vs-consultant", "best-ppc-agencies-uk", "independent-ppc-consultants-uk", "pricing", "results", "about", "faq", "contact"]),
] + ([("Guides", [GUIDES_HUB] + GUIDE_SLUGS)] if GUIDES else [])

# hreflang pairs: UK page -> equivalent page on the US/global site (None = no equivalent)
SISTER_PAGES = {
    "index": "/", "ppc-management": "/ppc-management/", "google-ads-management": "/google-ads-management/",
    "ppc-audit": "/google-ads-audit/", "b2b-ppc": "/b2b-ppc/", "landing-pages": "/landing-pages/",
    "google-ads-consultant": "/google-ads-consultant/", "ecommerce-ppc": "/ecommerce-ppc-management/",
    "facebook-ads-management": "/meta-ads-management/",
    "microsoft-ads-management": "/microsoft-ads-management/", "google-ads-small-business": "/small-business-ppc-management/",
    "ppc-specialist": "/google-ads-expert/", "ppc-for-law-firms": "/ppc-for-law-firms/",
    "healthcare-ppc": "/healthcare-ppc/", "saas-ppc": "/saas-ppc/", "ppc-consultation": "/google-ads-consultation/",
    "conversion-tracking": "/conversion-tracking-setup/", "pricing": "/pricing/", "results": "/results/",
    "about": "/about/", "faq": "/faq/", "contact": "/contact/", "privacy": "/privacy/",
    "ppc-freelancer": "/freelance-ppc-consultant/",
}


def hreflang_html(slug):
    other = SISTER_PAGES.get(slug)
    if not other:
        return ""
    here = SITE + url_for(slug)
    return (f'<link rel="alternate" hreflang="en-GB" href="{here}">'
            f'<link rel="alternate" hreflang="en-US" href="{SISTER}{other}">'
            f'<link rel="alternate" hreflang="x-default" href="{SISTER}{other}">')

CSS = r"""
:root{--bg:#ffffff;--fg:#151a21;--muted:#5b6672;--line:#e4e8ec;--soft:#f4f6f8;--accent:#1a56db;--accent-fg:#ffffff;--ok:#0f766e;--max:1040px}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0f1318;--fg:#e8ecf0;--muted:#9aa5b1;--line:#252c35;--soft:#161c23;--accent:#5b8def;--accent-fg:#0b1220}}
:root[data-theme=dark]{--bg:#0f1318;--fg:#e8ecf0;--muted:#9aa5b1;--line:#252c35;--soft:#161c23;--accent:#5b8def;--accent-fg:#0b1220}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
a{color:var(--accent)}a:hover{text-decoration-thickness:2px}
.wrap{max-width:var(--max);margin:0 auto;padding:0 16px}
header.top{border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg);z-index:5}
header.top .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:60px}
.logo{font-weight:700;text-decoration:none;color:var(--fg);letter-spacing:-.01em;white-space:nowrap}
.logo span{color:var(--accent)}
nav.main{display:flex;gap:18px;align-items:center;overflow-x:auto;scrollbar-width:none}nav.main::-webkit-scrollbar{display:none}
nav.main a{color:var(--fg);text-decoration:none;font-size:15px;white-space:nowrap;padding:6px 0;border-bottom:2px solid transparent}
nav.main a[aria-current]{border-color:var(--accent)}
.btn{display:inline-block;background:var(--accent);color:var(--accent-fg);text-decoration:none;font-weight:600;padding:12px 20px;border-radius:8px;white-space:nowrap}
.btn:hover{filter:brightness(1.08);text-decoration:none}
.btn.ghost{background:transparent;color:var(--fg);border:1px solid var(--line)}
.hero{padding:56px 0 32px}
.hero .kicker{color:var(--accent);font-weight:600;font-size:14px;letter-spacing:.06em;text-transform:uppercase;margin:0 0 10px}
h1{font-size:clamp(30px,4.6vw,46px);line-height:1.12;letter-spacing:-.02em;margin:0 0 16px;max-width:22ch}
.hero p.lead{font-size:20px;color:var(--muted);max-width:60ch;margin:0 0 26px}
.cta-row{display:flex;gap:12px;flex-wrap:wrap;align-items:center}
.proof{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:32px 0 8px}
.proof div{background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.proof b{display:block;font-size:26px;letter-spacing:-.02em}
.proof small{color:var(--muted)}
main section{padding:34px 0;border-top:1px solid var(--line)}
main section:first-of-type{border-top:0}
h2{font-size:clamp(24px,3vw,32px);line-height:1.2;letter-spacing:-.015em;margin:0 0 14px;max-width:30ch}
h3{font-size:20px;margin:26px 0 8px}
p,li{max-width:70ch}
ul{padding-left:22px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px}
.card{background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:20px}
.card h3{margin-top:0}
.steps{counter-reset:s;list-style:none;padding:0;display:grid;gap:14px}
.steps li{counter-increment:s;display:grid;grid-template-columns:40px 1fr;gap:12px;align-items:start}
.steps li::before{content:counter(s);width:32px;height:32px;border-radius:50%;background:var(--accent);color:var(--accent-fg);display:grid;place-items:center;font-weight:700}
table{border-collapse:collapse;width:100%;font-size:15.5px;margin:12px 0}
@media (max-width:720px){table{display:block;overflow-x:auto;-webkit-overflow-scrolling:touch;font-size:14.5px}th,td{padding:8px}}
th,td{text-align:left;padding:10px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;font-size:14px}
.note{border-left:3px solid var(--accent);padding:10px 16px;background:var(--soft);border-radius:0 10px 10px 0;color:var(--muted);font-size:15.5px}
details{border:1px solid var(--line);border-radius:10px;padding:0 16px;margin:10px 0;background:var(--bg)}
summary{cursor:pointer;font-weight:600;padding:14px 0;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";float:right;color:var(--muted)}
details[open] summary::after{content:"–"}
details p{margin-top:0}
.ctabox{background:var(--soft);border:1px solid var(--line);border-radius:14px;padding:28px;margin:40px 0 0}
.ctabox h2{margin-bottom:8px}
form.lead{margin-top:18px;display:grid;gap:14px}form.lead fieldset{border:0;padding:0;margin:0}form.lead legend{font-weight:600;margin-bottom:8px}
.pills{display:flex;gap:8px;flex-wrap:wrap}.pill input{position:absolute;opacity:0;pointer-events:none}.pill span{display:inline-block;padding:9px 14px;border:1px solid var(--line);border-radius:999px;background:var(--bg);cursor:pointer;font-size:15px}
.pill input:checked+span{background:var(--accent);color:var(--accent-fg);border-color:var(--accent)}.pill input:focus-visible+span{outline:2px solid var(--accent);outline-offset:2px}
form.lead label{display:flex;flex-direction:column;gap:6px;font-weight:600;font-size:15px}form.lead label small{font-weight:400;color:var(--muted)}
form.lead input[type=text],form.lead input[type=email],form.lead input[type=url],form.lead input[type=tel],form.lead textarea{font:inherit;font-weight:400;padding:11px 12px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg);width:100%}
form.lead textarea{resize:vertical}.row2{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media (max-width:640px){.row2{grid-template-columns:1fr}}
.pfx{display:flex;align-items:center;border:1px solid var(--line);border-radius:8px;background:var(--bg)}.pfx:focus-within{outline:2px solid var(--accent);outline-offset:1px}
.pfx>span{padding-left:12px;color:var(--muted);font-weight:400;user-select:none}form.lead .pfx input{border:0;background:transparent;padding-left:1px;outline:none;min-width:0}
.brands .eyebrow{color:var(--accent);font-weight:600;font-size:14px;letter-spacing:.06em;text-transform:uppercase;margin:0 0 6px}
.brand-strip{overflow:hidden;margin:22px 0;-webkit-mask-image:linear-gradient(90deg,transparent,#000 7%,#000 93%,transparent);mask-image:linear-gradient(90deg,transparent,#000 7%,#000 93%,transparent)}
.brand-track{display:flex;width:max-content;animation:brandscroll 90s linear infinite}.brand-strip:hover .brand-track{animation-play-state:paused}
.brand-track img{display:block;flex:none;height:52px;width:auto;max-width:none;opacity:.8}
@keyframes brandscroll{from{transform:translateX(0)}to{transform:translateX(-50%)}}
@media (max-width:640px){.brand-track img{height:38px}}@media (prefers-reduced-motion:reduce){.brand-track{animation:none}}
.tags{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:14px 0}.tags li{border:1px solid var(--line);border-radius:999px;padding:5px 12px;font-size:14px;color:var(--muted);background:var(--bg)}
.fineprint{font-size:13px;color:var(--muted);margin:6px 0 0}
.consent{position:fixed;left:16px;right:16px;bottom:16px;z-index:50;max-width:560px;margin:0 auto;background:var(--bg);border:1px solid var(--line);border-radius:14px;padding:16px 18px;box-shadow:0 12px 40px rgba(0,0,0,.14);font-size:14.5px}
.consent p{margin:0 0 12px;color:var(--fg)}.consent-row{display:flex;gap:10px}.consent .btn{padding:9px 16px;font-size:14px;border:0;cursor:pointer;font-family:inherit}.consent .btn.ghost{border:1px solid var(--line)}
.hp{position:absolute;left:-9999px;opacity:0}.form-note{color:var(--muted);font-size:14px}.form-status{margin:0;font-size:14px;color:var(--muted)}form.lead .btn{border:0;cursor:pointer;font:inherit;font-weight:600}
.related{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
.related a{display:block;padding:14px 16px;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:var(--fg);background:var(--bg)}
.related a b{display:block;color:var(--accent)}
.related a small{color:var(--muted)}
footer{border-top:1px solid var(--line);margin-top:56px;padding:36px 0 40px;font-size:15px;color:var(--muted)}
footer .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:24px}
footer h4{margin:0 0 8px;color:var(--fg);font-size:14px;text-transform:uppercase;letter-spacing:.06em}
footer ul{list-style:none;padding:0;margin:0}footer li{margin:4px 0}
footer a{color:var(--muted)}
footer .li-in{display:inline-flex;align-items:center;gap:6px}footer .li-in svg{fill:currentColor;flex:none}
.fine{margin-top:26px;padding-top:18px;border-top:1px solid var(--line);font-size:13.5px}
.updated{color:var(--muted);font-size:14px}
.mmenu{display:none;position:relative}
.mmenu summary{list-style:none;cursor:pointer;font-weight:600;padding:8px 12px;border:1px solid var(--line);border-radius:8px}
.mmenu summary::-webkit-details-marker{display:none}.mmenu summary::after{content:none}
.mmenu-panel{position:absolute;right:0;top:44px;width:min(92vw,360px);background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:16px;box-shadow:0 12px 30px rgba(0,0,0,.12);z-index:10;display:grid;gap:12px}
.mmenu-panel h4{margin:0 0 4px;font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted)}
.mmenu-panel ul{list-style:none;padding:0;margin:0}.mmenu-panel li{margin:2px 0}.mmenu-panel a{text-decoration:none;color:var(--fg)}
.hero-grid{display:grid;grid-template-columns:1.4fr 1fr;gap:28px;align-items:center}
.hero-grid img{width:100%;max-width:340px;border-radius:16px;justify-self:end;aspect-ratio:4/5;object-fit:cover}
.hero-grid:not(:has(img)){grid-template-columns:1fr}.hero-grid:not(:has(img))>div{max-width:860px}
.byline{color:var(--muted);font-size:13.5px;margin:28px 0 0}
.price{font-size:15px;color:var(--muted)}.price b{color:var(--fg);font-size:18px}
@media (max-width:720px){nav.main,.top-cta{display:none}.mmenu{display:block}header.top .wrap{min-height:56px}.logo{font-size:15px}.hero-grid{grid-template-columns:1fr}.hero-grid img{justify-self:start;max-width:220px}}
@media (max-width:640px){.hero{padding:36px 0 24px}.hero p.lead{font-size:18px}main section{padding:28px 0}.ctabox{padding:22px}}
.about-tabs{display:flex;gap:4px;margin:0 0 18px;border-bottom:1px solid var(--line)}
.about-tabs a{padding:8px 14px;margin-bottom:-1px;text-decoration:none;color:var(--muted);font-weight:600;border-bottom:2px solid transparent}
.about-tabs a[aria-current]{color:var(--fg);border-color:var(--accent)}
.crumbs{font-size:14px;color:var(--muted);margin:0 0 10px}.crumbs a{color:var(--muted)}
.faq-count{color:var(--muted);margin:0 0 14px}.faq-aud{margin:0 0 18px}
.faq-index{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 8px}
.faq-index a{border:1px solid var(--line);border-radius:999px;padding:6px 12px;font-size:14px;text-decoration:none;color:var(--fg);background:var(--soft)}
.faq-aud-h{margin:40px 0 4px}.faq-cat h3{margin:28px 0 8px}
.faq-aud-h,.faq-cat,.faq-item{scroll-margin-top:76px}
details.faq-item:target{outline:2px solid var(--accent);outline-offset:2px}
"""


def esc(s):
    return html.escape(s, quote=True)


def url_for(slug):
    return "/" if slug == "index" else f"/{slug}/"


def out_path(slug):
    return "index.html" if slug == "index" else f"{slug}/index.html"


def nav_html(active):
    items = [services_menu_html()]
    for slug, label in NAV:
        cur = ' aria-current="page"' if (slug == active or (slug == "about" and active == FAQ_SLUG)) else ""
        items.append(f'<a href="{url_for(slug)}"{cur}>{label}</a>')
    return "\n".join(items)


def mobile_menu_html():
    groups = []
    for title, slugs in FOOTER_GROUPS:
        lis = "".join(f'<li><a href="{url_for(s)}">{esc(BY_SLUG[s]["short"])}</a></li>' for s in slugs)
        groups.append(f"<div><h4>{title}</h4><ul>{lis}</ul></div>")
    return ('<details class="mmenu"><summary aria-label="Menu">Menu</summary><div class="mmenu-panel">'
            + "".join(groups) + f'<p class="cta-row"><a class="btn" href="{CAL}" {CAL_LINK_ATTRS}>Book a call</a><a class="btn ghost" href="{FORM_URL}">Get a quote</a></p></div></details>')


def email_link(pre="", cls=""):
    klass = "em" + (" " + cls if cls else "")
    extra = f' data-pre="{pre}"' if pre else ""
    return f'<a class="{klass}" data-u="{MAIL_USER}" data-d="{MAIL_DOMAIN}"{extra}>{pre}{MAIL_USER} [at] {MAIL_DOMAIN}</a>'


BRANDS_ALT = ("Brands Diego Willian Zietek has worked on: Shell, Timberland, Intuit QuickBooks, Mission AC &amp; Plumbing, Amazon Prime, "
              "Skillshare, Regus, TIM, Pontomais, Bluecore, TradingWorks, Underscore Marketing, PUCPR, Grupo Marista, "
              "Clinipam (Grupo NotreDame Intermédica), Forza JMalucelli, PneusAqui, Joias VIP, Éclairé and Trutek")
BRAND_TAGS = ["SaaS &amp; subscription", "Consumer brands", "Home services", "Telecom", "Education",
              "Healthcare &amp; pharma", "E-commerce", "B2B &amp; industrial"]


def brands_html():
    img = f'src="/{BRAND_SPRITE}" width="3205" height="52" loading="lazy" decoding="async"'
    tags = "".join(f"<li>{t}</li>" for t in BRAND_TAGS)
    return f"""<section class="brands" id="brands"><div class="wrap">
<p class="eyebrow">Experience</p>
<h2>Brands I've worked on</h2>
<p>Fourteen years and more across agency, in-house and freelance roles have put me inside accounts with very different economics: subscription software such as Intuit QuickBooks, Skillshare and Pontomais, international consumer brands such as Shell, Timberland and Amazon Prime, a home services business in Houston, and organisations in telecoms, education, healthcare and online retail. Through Underscore Marketing, a US agency, I also worked on oncology, rare disease and gene therapy brands.</p>
<div class="brand-strip"><div class="brand-track"><img {img} alt="{BRANDS_ALT}"><img {img} alt="" aria-hidden="true"></div></div>
<p>What carries over to your account is pattern recognition: how a trial-to-paid funnel differs from a lead form, which conversions each business can actually measure, and where spend usually leaks.</p>
<ul class="tags">{tags}</ul>
<p class="fineprint">Logos belong to their owners and identify past work, not endorsements.</p>
</div></section>"""


LINKEDIN_URL = "https://www.linkedin.com/company/145259250/"
LINKEDIN_ICON = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false"><path d="M20.45 20.45h-3.56v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.34V9h3.42v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56v11.45zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>'


def footer_html():
    groups = []
    for title, slugs in FOOTER_GROUPS:
        lis = "".join(f'<li><a href="{url_for(s)}">{esc(BY_SLUG[s]["short"])}</a></li>' for s in slugs)
        groups.append(f"<div><h4>{title}</h4><ul>{lis}</ul></div>")
    groups.append(
        f'<div><h4>Contact</h4><ul><li><a href="{CAL}" {CAL_LINK_ATTRS}>Book a call</a></li><li><a href="{FORM_URL}">Get a quote</a></li>'
        f'<li>{email_link()}</li>'
        f'<li><a class="li-in" href="{LINKEDIN_URL}" rel="me noopener" target="_blank" aria-label="{BRAND} on LinkedIn">{LINKEDIN_ICON}<span>LinkedIn</span></a></li>'
        f'<li><a href="{PARENT}" rel="noopener">Diwizi (industry pages)</a></li></ul></div>'
    )
    return (
        '<footer><div class="wrap"><div class="grid">' + "".join(groups) + "</div>"
        f'<div class="fine">{BRAND} is the personal practice of {NAME}, independent PPC consultant '
        f'operating as Diwizi. Working remotely on UK hours for UK and Irish businesses, '
        f'with a practice for the US, Canada and Europe at <a href="{SISTER}/" rel="noopener">googleadsfreelancer.com</a>. Google Ads, Meta Ads, LinkedIn Ads and Microsoft Advertising are trademarks of their '
        f'respective owners; this site is not affiliated with or endorsed by Google, Meta, Microsoft or LinkedIn. '
        f'&copy; {date.today().year} {NAME}. <a href="/privacy/">Privacy</a></div></div></footer>'
    )


def faq_html(faq, title="Questions people ask before hiring"):
    if not faq:
        return ""
    items = "".join(f"<details><summary>{esc(q)}</summary><p>{a}</p></details>" for q, a in faq)
    return f'<section id="faq"><div class="wrap"><h2>{esc(title)}</h2>{items}</div></section>'


def about_tabs_html(slug):
    """About | FAQ tab strip at the top of /about/ and /faq/ (FAQ is a sub-page of About)."""
    if slug not in ("about", FAQ_SLUG):
        return ""
    tabs = "".join(
        f'<a href="{url_for(s)}"' + (' aria-current="page"' if s == slug else "") + f'>{t}</a>'
        for s, t in (("about", "About"), (FAQ_SLUG, "FAQ")))
    return f'<nav class="about-tabs" aria-label="About">{tabs}</nav>'


def breadcrumb_html(slug):
    """Visible breadcrumb on /faq/ only: Home / About / FAQ."""
    if slug != FAQ_SLUG:
        return ""
    sep = '<span aria-hidden="true"> / </span>'
    return (f'<nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a>{sep}'
            f'<a href="{url_for("about")}">About</a>{sep}<span aria-current="page">FAQ</span></nav>')


def faq_flat(groups):
    """[(q_id, question, answer_html), ...] from a faq_groups structure."""
    return [item for _aid, _label, cats in groups for _cid, _title, items in cats for item in items]


def faq_hub_html(groups):
    """Body of /faq/: audience buttons, topic index, then one <details> per question with its own anchor."""
    n = len(faq_flat(groups))
    aud = "".join(f'<a class="btn{" ghost" if i else ""}" href="#{aid}">{esc(label)}</a>'
                  for i, (aid, label, _cats) in enumerate(groups))
    index = "".join(f'<a href="#{cid}">{esc(title)}</a>'
                    for _aid, _label, cats in groups for cid, title, _items in cats)
    out = ['<section class="faq-hub"><div class="wrap">',
           f'<p class="faq-count">{n} questions, answered by {NAME}.</p>',
           f'<div class="cta-row faq-aud">{aud}</div>',
           f'<nav class="faq-index" aria-label="Topics">{index}</nav>']
    for aid, label, cats in groups:
        out.append(f'<h2 class="faq-aud-h" id="{aid}">{esc(label)}</h2>')
        for cid, title, items in cats:
            qs = "".join(f'<details class="faq-item" id="{qid}"><summary>{esc(q)}</summary><p>{a}</p></details>'
                         for qid, q, a in items)
            out.append(f'<div class="faq-cat" id="{cid}"><h3>{esc(title)}</h3>{qs}</div>')
    out.append("</div></section>")
    return "\n".join(out)


# Opens the question named in the URL hash (/faq/#question-id), also when the hash changes.
FAQ_OPEN_JS = ("<script>(function(){function o(){var h=decodeURIComponent(location.hash.slice(1));if(!h)return;"
               "var d=document.getElementById(h);if(d&&d.tagName==='DETAILS'){d.open=true;}}"
               "o();window.addEventListener('hashchange',o);})();</script>")


def related_html(slug):
    rel = BY_SLUG.get(slug, {}).get("related", [])
    if not rel:
        return ""
    cards = "".join(
        f'<a href="{url_for(s)}"><b>{esc(BY_SLUG[s]["short"])}</b><small>{esc(BY_SLUG[s]["blurb"])}</small></a>'
        for s in rel
    )
    return f'<section><div class="wrap"><h2>Related services</h2><div class="related">{cards}</div></div></section>'


def form_html(slug):
    bands = "".join(
        f'<label class="pill"><input type="radio" name="budget" value="{v}" required><span>{esc(t)}</span></label>'
        for v, t in BUDGET_BANDS
    )
    return f"""<form id="form" class="lead" method="post" action="{FORM_ENDPOINT}" novalidate>
<input type="hidden" name="subject" value="New enquiry from {BRAND}">
<input type="hidden" name="from_name" value="{BRAND}">
<input type="hidden" name="page" value="{SITE.split("//", 1)[1]}{url_for(slug)}">
<input type="checkbox" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<fieldset><legend>Monthly ad spend, roughly</legend><div class="pills">{bands}</div></fieldset>
<fieldset><legend>Platforms</legend><div class="pills"><label class="pill"><input type="checkbox" name="platforms" value="Google Ads"><span>Google Ads</span></label><label class="pill"><input type="checkbox" name="platforms" value="Microsoft Advertising"><span>Microsoft Advertising</span></label><label class="pill"><input type="checkbox" name="platforms" value="Meta Ads"><span>Meta Ads</span></label><label class="pill"><input type="checkbox" name="platforms" value="Not running ads yet"><span>Not running ads yet</span></label></div><p class="form-status platforms-status" role="status" aria-live="polite"></p></fieldset>
<div class="row2">
<label>Name<input type="text" name="name" autocomplete="name" required></label>
<label>Work email<input type="email" name="email" autocomplete="email" required></label>
</div>
<div class="row2">
<label>Website<span class="pfx"><span aria-hidden="true">https://</span><input type="text" name="website" inputmode="url" autocomplete="url" autocapitalize="off" spellcheck="false" placeholder="yourcompany.com"></span></label>
<label><span>Phone <small>(optional)</small></span><input type="tel" name="phone" autocomplete="tel"></label>
</div>
<label>What is not working, or what you need<textarea name="message" rows="3" required placeholder="Who runs the account today, what prompted the search, and what you need."></textarea></label>
<div class="cta-row"><button class="btn" type="submit">Send</button><span class="form-note">One reply, from me, within one working day, often the same day. No sequence.</span></div>
<p class="form-status" role="status" aria-live="polite"></p>
</form>"""


def cta_html(p):
    slug = p["slug"]
    return (
        '<div class="wrap"><div class="ctabox"><h2>' + esc(p.get("cta_title", "Tell me about the account")) +
        "</h2><p>" + p.get("cta_text", "Spend band, site and what is not working. You get a straight answer on whether I can help, "
        "what I would do first and a price range. No proposal deck, no sales follow-up sequence.") +
        "</p>" + (f'<div class="cta-row">{email_link("Email ", "btn ghost")}</div>' if p.get("no_form") else
                  f'<div class="cta-row"><a class="btn" href="{CAL}" {CAL_LINK_ATTRS}>Book a call</a><span class="form-note">Prefer to write? Use the form below.</span></div>' + (lp_form_html(slug) if p.get("lp_form") else form_html(slug))) + "</div></div>"
    )


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


HERE = os.path.dirname(os.path.abspath(__file__))
LASTMOD_FILE = os.path.join(HERE, "lastmod.json")


def content_fingerprint(page_html):
    """Hash of what a reader sees in <main> (form excluded), so template or date changes do not move lastmod."""
    m = re.search(r"<main>(.*)</main>", page_html, re.S)
    body = m.group(1) if m else page_html
    body = re.sub(r"<form.*?</form>", "", body, flags=re.S)
    body = re.sub(r"<script.*?</script>", "", body, flags=re.S)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
    title = re.search(r"<title>(.*?)</title>", page_html, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', page_html)
    raw = (title.group(1) if title else "") + "|" + (desc.group(1) if desc else "") + "|" + text
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def load_lastmod():
    try:
        with open(LASTMOD_FILE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_lastmod(manifest):
    with open(LASTMOD_FILE, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(manifest.items())), f, indent=1)
        f.write("\n")


def llms_full_txt(pages):
    """llms-full.txt: title, URL, lead, body text and FAQ of every indexable page, in Markdown, guides last."""
    def md(h):
        h = re.sub(r"<script.*?</script>|<form.*?</form>|<div class=\"ai-read\".*?</div></div>", " ", h, flags=re.S)
        h = re.sub(r"<h2[^>]*>(.*?)</h2>", lambda m: "\n\n## " + strip_tags(m.group(1)).strip() + "\n\n", h, flags=re.S)
        h = re.sub(r"<h3[^>]*>(.*?)</h3>", lambda m: "\n\n### " + strip_tags(m.group(1)).strip() + "\n\n", h, flags=re.S)
        h = re.sub(r"<li[^>]*>(.*?)</li>", lambda m: "\n- " + strip_tags(m.group(1)).strip(), h, flags=re.S)
        h = re.sub(r"<tr[^>]*>(.*?)</tr>", lambda m: "\n| " + " | ".join(strip_tags(c).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", m.group(1), re.S)) + " |", h, flags=re.S)
        h = re.sub(r"</p>|<br\s*/?>", "\n\n", h)
        t = html.unescape(strip_tags(h))
        return re.sub(r"\n\s*\n\s*\n+", "\n\n", re.sub(r"[ \t]+", " ", t)).strip()
    out = [f"# {BRAND} ({SITE.split('//')[1]})", "", "> " + LLMS_SUMMARY, "", f"Full text of every page of {SITE}. Short index: {SITE}/llms.txt. Generated {TODAY}.", ""]
    ordered = [p for p in pages if not p.get("noindex") and p.get("kind") != "guide"] + [p for p in pages if not p.get("noindex") and p.get("kind") == "guide"]
    for p in ordered:
        out += ["", "---", "", "## " + strip_tags(p["title"]), "", "URL: " + SITE + url_for(p["slug"]), "Description: " + strip_tags(p["meta"]), "", strip_tags(fill_prices(p.get("lead", ""))), "", md(fill_prices(p.get("body", "")))]
        if p.get("faq"):
            out += ["", "### FAQ", ""] + ["**" + strip_tags(q) + "** " + strip_tags(fill_prices(a)) + "\n" for q, a in p["faq"]]
    return "\n".join(out)


def llms_txt():
    by = {p["slug"]: p for p in PAGES}
    lines = [f"# {BRAND} ({SITE.split('//')[1]})", "", "> " + LLMS_SUMMARY, ""]
    lines += LLMS_FACTS + ["", "## Main pages", ""]
    for slug in LLMS_PAGES:
        p = by[slug]
        blurb = p.get("blurb") or strip_tags(p["meta"])
        lines.append(f"- [{p.get('short') or p['title']}]({SITE}{url_for(slug)}): {blurb}")
    if GUIDES:
        lines += ["", "## Guides (what a message or number in Google Ads means for the business, and what to do)", ""]
        for slug in GUIDE_SLUGS:
            g = by[slug]
            lines.append(f"- [{g['short']}]({SITE}{url_for(slug)}): {g['blurb']}")
    lines += ["", "## Related", "", f"- [Diwizi]({PARENT}): the same practice, organised by industry, with published research",
              f"- [{SISTER.split('//')[1]}]({SISTER}/): {LLMS_SISTER}", "",
              f"Contact: {MAIL_USER} (at) {MAIL_DOMAIN}, or the form on any page.", ""]
    return "\n".join(lines)


LLMS_SUMMARY = ("Diego Willian Zietek, independent PPC consultant with 14+ years of hands-on work, for UK and Irish businesses. "
                "Runs Google, Microsoft and Meta Ads personally, with landing pages and conversion tracking included, "
                "for a flat monthly fee in pounds. Based in Curitiba, Brazil; works remotely on UK hours, in English.")
LLMS_FACTS = ["- Market: UK and Irish businesses, and companies from any country that work in English; the practice for the US, Canada and Europe is at googleadsfreelancer.com.",
              "- Services: PPC management, PPC audits, B2B PPC, landing pages and conversion tracking (GA4, Tag Manager, Consent Mode v2).",
              "- Pricing: quoted in pounds, ex VAT, or in euros for Irish businesses, from the form; no prices are published. Never a percentage of ad spend."]
LLMS_PAGES = ["index", "ppc-management", "performance-marketing", "lead-generation", "marketing-consultant", "manufacturing-marketing", "construction-marketing", "fintech-marketing", "marketing-for-accountants", "best-ppc-agencies-uk", "independent-ppc-consultants-uk", "google-ads-consultant", "ppc-consultation", "ppc-audit", "ppc-freelancer", "ppc-specialist", "ppc-consultant-london", "b2b-ppc", "saas-ppc", "ecommerce-ppc", "ppc-for-law-firms", "healthcare-ppc", "landing-pages", "conversion-tracking", "pricing", "results", "about", "faq", "contact"]
LLMS_SISTER = "Practice for the US, Canada and Europe, Google Ads freelancer"

def schema_for(p):
    url = SITE + url_for(p["slug"])
    person = {
        "@type": "Person", "@id": PERSON_ID, "name": NAME, "alternateName": "Diego Zietek", "image": SITE + "/diego.jpg",
        "jobTitle": "Independent PPC consultant", "url": SITE + "/about/",
        "sameAs": [PARENT, PARENT + "diego-zietek.html", SISTER + "/about/"],
        "worksFor": {"@type": "Organization", "name": "Diwizi", "url": PARENT},
        "knowsAbout": ["Google Ads", "Meta Ads", "Microsoft Advertising", "Conversion tracking", "GA4"],
    }
    service = {
        "@type": "ProfessionalService", "@id": SITE + "/#service", "name": BRAND + " | " + NAME,
        "url": SITE + "/", "founder": {"@id": PERSON_ID}, "sameAs": [LINKEDIN_URL],
        "areaServed": [{"@type": "Country", "name": c} for c in ["United Kingdom", "Ireland"]],
        "priceRange": "££", "serviceType": "PPC consultancy and management",
    }
    graph = [person, service, {
        "@type": "WebPage", "@id": url, "url": url, "name": p["title"], "description": p["meta"],
        "dateModified": p.get("_lastmod", TODAY), "isPartOf": {"@type": "WebSite", "url": SITE + "/", "name": BRAND},
        "about": {"@id": SITE + "/#service"},
    }]
    if p.get("kind") == "guide":
        graph.append({"@type": "Article", "@id": url + "#article", "headline": p["h1"], "description": p["meta"], "url": url,
                      "inLanguage": "en-GB", "author": {"@id": PERSON_ID}, "publisher": {"@id": SITE + "/#service"},
                      "datePublished": p.get("_published", p.get("_lastmod", TODAY)), "dateModified": p.get("_lastmod", TODAY),
                      "mainEntityOfPage": {"@id": url}, "about": p.get("messages", [])[:8]})
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Guides", "item": SITE + url_for(GUIDES_HUB)},
            {"@type": "ListItem", "position": 3, "name": p["short"], "item": url}]})
    if p.get("faq"):
        graph.append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}}
            for q, a in p["faq"]]})
    if p.get("faq_groups"):
        graph.append({"@type": "FAQPage", "@id": url + "#faq", "mainEntity": [
            {"@type": "Question", "name": q, "url": url + "#" + qid,
             "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}}
            for qid, q, a in faq_flat(p["faq_groups"])]})
        graph.append({"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "About", "item": SITE + url_for("about")},
            {"@type": "ListItem", "position": 3, "name": "FAQ", "item": url}]})
    if p.get("service_name"):
        graph.append({"@type": "Service", "name": p["service_name"], "serviceType": p["service_name"],
                      "provider": {"@id": SITE + "/#service"}, "url": url,
                      "areaServed": ["GB", "IE"]})
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)


def fill_prices(html_text):
    html_text = html_text.replace("{{cal_url}}", CAL)
    html_text = html_text.replace("{{email}}", email_link())
    html_text = html_text.replace("{{brands}}", brands_html())
    if "{{lp_pricing}}" in html_text:
        html_text = html_text.replace("{{lp_pricing}}", lp_pricing_html())
    return html_text


def render(p):
    p = dict(p)
    if p.get("faq_groups"):
        p["body"] = faq_hub_html(p["faq_groups"]) + p.get("body", "")
    if "{{lp_pricing}}" in p.get("body", ""):
        p["extra_css"] = p.get("extra_css", "") + LP_CSS
    p["body"] = fill_prices(p.get("body", ""))
    p["lead"] = fill_prices(p.get("lead", ""))
    if p.get("faq"):
        p["faq"] = [(q, fill_prices(a)) for q, a in p["faq"]]
    if p.get("proof"):
        p["proof"] = [(fill_prices(b), fill_prices(t)) for b, t in p["proof"]]
    slug = p["slug"]
    url = SITE + url_for(slug)
    proof = p.get("proof")
    if proof is None and slug in PROOF_BY_SLUG:
        proof = PROOF_BY_SLUG[slug]
    if proof is None:
        proof = PROOF_DEFAULT if slug not in ("results", "contact", "privacy", "404") else []
    proof_html = "".join(f"<div><b>{esc(b)}</b><small>{esc(s)}</small></div>" for b, s in proof)
    page = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
{p.get('pre_gtm_head', '')}
{CONSENT_JS}{GTM_HEAD}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(p['title'])}</title>
<meta name="description" content="{esc(p['meta'])}">
<link rel="canonical" href="{url}">
{hreflang_html(slug)}
<meta property="og:type" content="website"><meta property="og:title" content="{esc(p['title'])}">
<meta property="og:description" content="{esc(p['meta'])}"><meta property="og:url" content="{url}">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:image" content="{SITE}/{OG_IMAGE}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{BRAND}: {NAME}, independent PPC consultant">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{esc(p['title'])}"><meta name="twitter:description" content="{esc(p['meta'])}"><meta name="twitter:image" content="{SITE}/{OG_IMAGE}">
<meta name="robots" content="{'noindex,follow' if p.get('noindex') else 'index,follow,max-snippet:-1,max-image-preview:large'}">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-96.png" type="image/png" sizes="96x96">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="sitemap" type="application/xml" href="/sitemap.xml">
<style>{CSS}</style>{NAV_SUB_CSS}{FLOAT_CTA_CSS}{p.get('extra_css', '')}
<script type="application/ld+json">{schema_for(p)}</script>
</head>
<body>
{GTM_BODY}
<header class="top"><div class="wrap">
<a class="logo" href="/">ppc<span>consultancy</span>.uk</a>
<nav class="main" aria-label="Main">{nav_html(slug)}</nav>
<a class="btn top-cta" href="{CAL}" {CAL_LINK_ATTRS}>Book a call</a>
{mobile_menu_html()}
</div></header>
<main>
<section class="hero"><div class="wrap">
{breadcrumb_html(slug)}{about_tabs_html(slug)}
<p class="kicker">{esc(p.get('kicker', BRAND))}</p>
<div class="hero-grid"><div>
<h1>{p['h1']}</h1>
<p class="lead">{p['lead']}</p>
{hero_cta_html(slug)}
</div>{('<img src="/diego.jpg" alt="' + NAME + ', independent Google Ads consultant" width="340" height="425" loading="eager">') if (PHOTO and slug == 'about') else ''}</div>
{('<div class="proof">' + proof_html + '</div>') if proof_html else ''}
</div></section>
{p['body']}
{faq_html(p.get('faq'), p.get('faq_title', 'Questions people ask before hiring'))}
{related_html(slug)}
{cta_html(p)}
</main>
{footer_html()}{float_cta_html(p)}
{CONSENT_BANNER}{EMAIL_JS}{CLICK_JS}{FORM_JS}{p.get('extra_js', '')}{FAQ_OPEN_JS if p.get('faq_groups') else ''}
<script id="cal-embed">(function(){{var EV='diwizi/ppc-consultancy-call',NS='ppcuk',pronto=false,pedido=false;function carregar(){{if(pedido)return;pedido=true;try{{(function(C,A,L){{var p=function(a,ar){{a.q.push(ar)}},d=C.document;C.Cal=C.Cal||function(){{var cal=C.Cal,ar=arguments;if(!cal.loaded){{cal.ns={{}};cal.q=cal.q||[];var s=d.createElement('script');s.src=A;s.async=true;s.onload=function(){{pronto=true}};d.head.appendChild(s);cal.loaded=true}}if(ar[0]===L){{var api=function(){{p(api,arguments)}},ns=ar[1];api.q=api.q||[];if(typeof ns==='string'){{cal.ns[ns]=cal.ns[ns]||api;p(cal.ns[ns],ar);p(cal,['initNamespace',ns])}}else p(cal,ar);return}}p(cal,ar)}}}})(window,'https://app.cal.com/embed/embed.js','init');Cal('init',NS,{{origin:'https://app.cal.com'}});Cal.ns[NS]('ui',{{layout:'month_view'}});Cal.ns[NS]('on',{{action:'bookingSuccessfulV2',callback:function(e){{marcar((e&&e.detail&&e.detail.data)||{{}})}}}});}}catch(x){{}}}}function marcar(d){{try{{var id=d.uid||d.bookingUid||'',k=NS+'_call_'+(id||'sessao'),ja=false;try{{ja=!!(sessionStorage.getItem(k)||(id&&localStorage.getItem(k)))}}catch(e){{}}if(ja)return;(window.dataLayer=window.dataLayer||[]).push({{event:'booking_confirmed',booking_source:'cal.com',booking_uid:id,lead_page:location.pathname}});try{{sessionStorage.setItem(k,'1');if(id)localStorage.setItem(k,'1')}}catch(e){{}}}}catch(e){{}}}}function link(t){{return t&&t.closest?t.closest('a[href^="https://cal.com/diwizi/"]'):null}}document.addEventListener('click',function(e){{var a=link(e.target);if(!a||!pronto||e.defaultPrevented||e.button||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;try{{var h=a.getAttribute('href')||'',u=h.indexOf('https://cal.com/')===0?h.slice(16).split('?')[0].split('#')[0]:'';Cal.ns[NS]('modal',{{calLink:u||EV,config:{{layout:'month_view'}}}});e.preventDefault()}}catch(x){{}}}});['pointerover','touchstart','focusin'].forEach(function(n){{document.addEventListener(n,function(e){{if(link(e.target))carregar()}},{{passive:true,capture:true}})}});function ocioso(){{setTimeout(carregar,1500)}}if(document.readyState==='complete')ocioso();else window.addEventListener('load',ocioso);}})();</script>
</body>
</html>
"""
    if slug == "landing-pages":
        page = page.replace(f'href="{CAL}"', f'href="{CAL_LP}"')
    return page


def privacy_page():
    body = f"""<section><div class="wrap">
<h2>What this site collects</h2>
<p>This site is a set of static pages. Measurement runs through Google Tag Manager and only stores anything after you accept the cookie banner. If you reject, the tags run in cookieless mode and no identifier is stored on your device.</p>
<ul><li><b>Google Analytics 4.</b> Measures visits, pages viewed, clicks on the quote and email links and form submissions, to understand which pages are useful. With consent it sets first-party cookies (<code>_ga</code>, <code>_ga_*</code>). Data is processed by Google under <a href="https://policies.google.com/privacy" rel="noopener">Google's privacy policy</a>.</li>
<li><b>Google Ads conversion measurement.</b> When you arrive from a Google ad and send the form, the enquiry is reported back to Google Ads as a conversion so ad spend can be judged on real outcomes. Also subject to your consent choice.</li></ul>
<p>You can change your choice at any time by clearing this site's data in your browser; the banner will ask again. The site works the same either way.</p>
<ul><li><b>Contact form.</b> What you type in the form, with the page it was sent from, is received by a small script that runs with this site on Cloudflare. It sends the message to my inbox through Cloudflare Email Routing and keeps a copy in my Cloudflare account for up to 90 days, so that a message is not lost if an email fails. The script does not store your IP address. If it is unavailable, the form falls back to a script on diwizi.com, my business site, hosted by HostGator. I use the message only to reply.</li>
<li><b>Email.</b> Messages to {email_link()} go to {NAME} directly and are kept for the purpose of replying and, if you become a client, running the engagement. The address is forwarded by Cloudflare Email Routing to the practice's mailbox; Cloudflare processes the message in transit and does not keep a copy beyond delivery.</li>
<li><b>Hosting.</b> Pages are served by Cloudflare, which processes IP addresses and request logs to deliver the site and protect it from abuse.</li></ul>
<h2>Your rights</h2>
<p>Under UK GDPR you can ask what personal data I hold about you, ask for it to be corrected or deleted, or object to its use, by emailing {email_link()}. Requests are answered by the same person who received your original message. If you are not satisfied, you can complain to the <a href="https://ico.org.uk/" rel="noopener">Information Commissioner's Office</a>.</p>
<h2>Controller</h2>
<p>{NAME}, operating as Diwizi, Curitiba, Brazil, serving UK and Irish businesses. Contact: {email_link()}.</p>
</div></section>"""
    return {"slug": "privacy", "short": "Privacy", "blurb": "", "title": "Privacy and cookies | PPC Consultancy",
            "meta": "What ppcconsultancy.uk collects, why, the cookie choice, and how to reach the person responsible for it.",
            "h1": "Privacy and cookies", "lead": "Short, because there is little to say: static pages, analytics behind a consent banner, a contact form and an email address.",
            "body": body, "kicker": "Legal", "proof": [], "noindex": True}


def thanks_page():
    body = f"""<section><div class="wrap">
<h2>What happens next</h2>
<ol class="steps">
<li><div><strong>I read it myself.</strong> Within one working day, often the same day.</div></li>
<li><div><strong>You get one reply</strong> from {email_link()}: whether I can help, what I would look at first, a price range, and two or three times for a short call if it makes sense to talk.</div></li>
<li><div><strong>Nothing else.</strong> No sequence, no newsletter. If you do not answer, I assume the timing was wrong.</div></li>
</ol>
<p>Want to add anything? Write to {email_link()}, and include read-only access to Google Ads and GA4 if you already know you want an audit.</p>
</div></section>"""
    # Fires only when Cal.com actually sent back a booking uid, and only once per uid
    # (sessionStorage + localStorage, so a refresh or a second tab doesn't double-count).
    js = ("<script>(function(){try{"
          "var id=window.__tyUid||'';if(!id)return;"
          "var k='ppcuk_call_'+id,ja=false;"
          "try{ja=!!(sessionStorage.getItem(k)||localStorage.getItem(k))}catch(e){}"
          "if(ja)return;"
          "window.dataLayer=window.dataLayer||[];"
          "window.dataLayer.push({event:'booking_confirmed',booking_source:'cal.com',booking_uid:id});"
          "try{sessionStorage.setItem(k,'1');localStorage.setItem(k,'1')}catch(e){}"
          "}catch(e){}})();</script>"
          # Booking copy when the visitor came from a Cal.com booking rather than the form.
          "<script>(function(){try{if(!window.__tyUid)return;var h=document.querySelector('h1'),l=document.querySelector('p.lead');"
          "if(h)h.textContent='Your call is booked';if(l)l.textContent='Thanks. Cal.com sends the confirmation and calendar invite; if it is not there in a few minutes, look in spam.';}catch(e){}})();</script>")
    return {"slug": "thanks", "short": "Thanks", "blurb": "", "title": "Message received | PPC Consultancy",
            "meta": "Your message to Diego Willian Zietek has been received.", "h1": "Got it. You will hear from me, not from a sequence.",
            "lead": "Thanks for the detail. Here is exactly what happens next.",
            "body": body, "kicker": "Received", "proof": [], "noindex": True,
            "pre_gtm_head": TY_LIMPA_JS, "extra_js": js,
            "cta_title": "Forgot something?",
            "cta_text": "Send it here and I will fold it into the same reply.", "no_form": True}


def build():
    dist = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dist")
    if os.path.isdir(dist):
        shutil.rmtree(dist)
    os.makedirs(dist)
    all_pages = PAGES + [privacy_page(), thanks_page()]
    urls = []
    manifest = load_lastmod()
    for p in all_pages:
        path = os.path.join(dist, out_path(p["slug"]))
        os.makedirs(os.path.dirname(path) or dist, exist_ok=True)
        page = render(dict(p))
        fp = content_fingerprint(page)
        known = manifest.get(p["slug"])
        if not known or known[0] != fp:
            manifest[p["slug"]] = [fp, TODAY] + ([known[2]] if known and len(known) > 2 else ([TODAY] if p.get("kind") == "guide" else []))
        lastmod = manifest[p["slug"]][1]
        p["_lastmod"] = lastmod
        if len(manifest[p["slug"]]) > 2:
            p["_published"] = manifest[p["slug"]][2]
        with open(path, "w", encoding="utf-8") as f:
            f.write(render(p))
        if p.get("noindex"):
            continue
        urls.append((SITE + url_for(p["slug"]), lastmod, "1.0" if p["slug"] == "index" else ("0.5" if p["slug"] == "privacy" else "0.8")))
    with open(os.path.join(dist, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u, lm, pr in urls:
            f.write(f"  <url><loc>{u}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>\n")
        f.write("</urlset>\n")
    if PHOTO:
        shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "diego.jpg"), os.path.join(dist, "diego.jpg"))
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", BRAND_SPRITE), os.path.join(dist, BRAND_SPRITE))
    save_lastmod(manifest)
    shutil.copy(os.path.join(HERE, "assets", OG_IMAGE), os.path.join(dist, OG_IMAGE))
    data_src = os.path.join(HERE, "assets", "data")   # public data files behind the studies in /guides/ (served at /data/)
    if os.path.isdir(data_src):
        shutil.copytree(data_src, os.path.join(dist, "data"), dirs_exist_ok=True)
    for icon in ("favicon.ico", "favicon-96.png", "apple-touch-icon.png"):
        shutil.copy(os.path.join(HERE, "assets", icon), os.path.join(dist, icon))
    with open(os.path.join(dist, INDEXNOW_KEY + ".txt"), "w", encoding="utf-8") as f:  # the key only, no newline
        f.write(INDEXNOW_KEY)
    with open(os.path.join(dist, "llms.txt"), "w", encoding="utf-8") as f:
        f.write(llms_txt())
    with open(os.path.join(dist, "llms-full.txt"), "w", encoding="utf-8") as f:  # Nov 2026: full text of every indexable page, for AI readers that take one file
        f.write(llms_full_txt(all_pages))
    with open(os.path.join(dist, "robots.txt"), "w") as f:
        f.write(f"User-agent: *\nAllow: /\nDisallow: /thanks/\n\nSitemap: {SITE}/sitemap.xml\n")
    with open(os.path.join(dist, "favicon.svg"), "w") as f:
        f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1a56db"/>'
                '<text x="32" y="43" font-family="Arial,Helvetica,sans-serif" font-size="24" font-weight="700" fill="#fff" text-anchor="middle">PPC</text></svg>')
    # Removed pages answer 301 so old links and indexed URLs land on the closest page.
    with open(os.path.join(dist, "_redirects"), "w") as f:
        f.write("/linkedin-ads-management/ /b2b-ppc/ 301\n/linkedin-ads-management /b2b-ppc/ 301\n")
    with open(os.path.join(dist, "_headers"), "w") as f:
        f.write("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
                "  X-Frame-Options: SAMEORIGIN\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n"
                "/favicon.svg\n  Cache-Control: public, max-age=604800\n/favicon.ico\n  Cache-Control: public, max-age=604800\n")
    with open(os.path.join(dist, "404.html"), "w", encoding="utf-8") as f:
        f.write(render({"slug": "404", "title": "Page not found | " + BRAND, "meta": "That page does not exist.",
                        "h1": "That page is not here", "lead": "The address may have changed. Everything on this site is one click from the footer.",
                        "body": "", "kicker": "404", "proof": []}).replace('<link rel="canonical" href="' + SITE + '/404/">', '<meta name="robots" content="noindex">'))
    # report
    words = {}
    for p in all_pages:
        words[p["slug"]] = len(strip_tags(p["body"] + " ".join(a for _, a in p.get("faq", []))).split())
    return dist, words


if __name__ == "__main__":
    dist, words = build()
    print(f"built {len(words)} pages -> {dist}")
    for k, v in sorted(words.items(), key=lambda x: -x[1]):
        print(f"  {v:5d} words  /{k}")
