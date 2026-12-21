#!/usr/bin/env python3
"""Case studies on the homepages. Off until a clinic has approved its real numbers.

How to publish one:
  1. Fill in tools/case_studies.json. Every field, in French and in English.
     Drop a result line you can't prove rather than estimating it.
  2. Put the name of the person at the clinic who approved the text and the numbers in "approved_by",
     and the date in "approved_on" (YYYY-MM-DD). Keep their email.
  3. Set "published" to true and run:  python3 tools/build_all.py
     The build stops with a list if anything is missing. Nothing half-filled can go live.

Keep unapproved numbers OUT of this repository until then: GitHub Pages serves every file in it, this
JSON included.

To see the layout before that:  python3 tools/case_studies.py --preview
It writes a page of blanks (no numbers) outside the site.

There is deliberately no field for a quote. In Quebec, article 3.09.10 of the dentists' code of ethics
forbids a dentist from using, or letting anyone use, a testimonial about them. Ask the Ordre first if a
clinic wants its opinion quoted. Naming the clinic with its measured numbers also needs its written approval.
"""
import html, json, pathlib, re, sys, tempfile

from site_common import ROOT, esc

START = "<!-- CASE-STUDIES: filled by tools/case_studies.py once a study is approved -->"
END = "<!-- /CASE-STUDIES -->"
DATA = ROOT / "tools" / "case_studies.json"

T = {"fr": {"label": "Études de cas", "title": "Mesuré en clinique, publié avec son accord", "period": "Période", "start": "Au départ", "did": "Ce que nous avons fait",
            "measure": "Mesure", "before": "Avant", "after": "Après", "source": "Source", "budget": "Budget Google", "fail": "Ce qui n'a pas marché",
            "ok": "Chiffres approuvés par la clinique le"},
     "en": {"label": "Case studies", "title": "Measured in a clinic, published with its OK", "period": "Period", "start": "Starting point", "did": "What we did",
            "measure": "Measure", "before": "Before", "after": "After", "source": "Source", "budget": "Google budget", "fail": "What didn't work",
            "ok": "Numbers approved by the clinic on"}}

CSS = """<style>
.case{border-top:1px solid var(--tan);padding:28px 0 8px}
.case + .case{margin-top:48px}
.case-name{font-size:clamp(24px,2.4vw,32px);font-weight:400;line-height:1.2}
.case-meta{margin-top:6px;font-size:15px;color:var(--ink-2)}
.case-meta a{border-bottom:1px solid var(--tan)}
.case-cols{display:grid;grid-template-columns:1fr 1fr;gap:28px 56px;margin-top:28px;font-size:17px;line-height:1.55;color:var(--ink-2)}
.case-cols h4{font-size:16px;font-weight:700;color:var(--ink);margin-bottom:8px}
.case-cols li{padding:7px 0;border-bottom:1px solid var(--rule)}
.case-wrap{overflow-x:auto;margin-top:28px}
.case table{width:100%;border-collapse:collapse;text-align:left;font-size:17px}
.case th,.case td{padding:13px 20px 13px 0;border-bottom:1px solid var(--rule);vertical-align:top}
.case th{font-size:14px;color:var(--ink-2);font-weight:400}
.case td:nth-child(3){font-weight:700}
@media(max-width:760px){.case-cols{grid-template-columns:1fr}}
</style>"""


def missing(study):
    """Names of the fields that still need a value."""
    out = []

    def walk(v, path):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(x, f"{path}.{k}" if path else k)
        elif isinstance(v, list):
            if not v:
                out.append(path)
            for i, x in enumerate(v):
                walk(x, f"{path}[{i}]")
        elif v is None or (isinstance(v, str) and not v.strip()):
            out.append(path)
    walk(study, "")
    if study.get("approved_on") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(study["approved_on"])):
        out.append("approved_on (YYYY-MM-DD)")
    return out


def render(studies, lang):
    t = T[lang]
    cards = []
    for s in studies:
        g = lambda k: esc(str(s[k][lang]))
        rows = "".join(f'<tr><td>{esc(r["label"][lang])}</td><td>{esc(str(r["before"]))}</td><td>{esc(str(r["after"]))}</td><td>{esc(str(r["source"][lang]))}</td></tr>'
                       for r in s["results"])
        did = "".join(f"<li>{esc(x)}</li>" for x in s["what_we_did"][lang])
        cards.append(f"""    <article class="case">
      <h3 class="case-name">{esc(s['clinic'])}, {g('city')}</h3>
      <p class="case-meta">{t['period']} : {g('period')} · {t['budget']} : {g('google_budget')} · <a href="{html.escape(s['clinic_url'])}" target="_blank" rel="noopener">{esc(re.sub(r'^https?://(www[.])?|/$', '', s['clinic_url']))}</a></p>
      <div class="case-wrap"><table><thead><tr><th scope="col">{t['measure']}</th><th scope="col">{t['before']}</th><th scope="col">{t['after']}</th><th scope="col">{t['source']}</th></tr></thead><tbody>{rows}</tbody></table></div>
      <div class="case-cols">
        <div><h4>{t['start']}</h4><p>{g('starting_point')}</p></div>
        <div><h4>{t['did']}</h4><ul>{did}</ul></div>
        <div><h4>{t['fail']}</h4><p>{g('what_did_not_work')}</p></div>
        <div><p class="case-meta">{t['ok']} {esc(str(s['approved_on']))}.</p></div>
      </div>
    </article>""".replace(" : ", " : " if lang == "fr" else ": "))
    return f"""{CSS}
<section class="section section--paper" id="case-studies" aria-labelledby="caseTitle">
  <div class="container">
    <div class="section-head fade-in"><span>{t['label']}</span></div>
    <h2 class="h2 fade-in" id="caseTitle" style="margin-bottom:40px">{t['title']}</h2>
{chr(10).join(cards)}
  </div>
</section>"""


def approved():
    studies = [s for s in json.loads(DATA.read_text(encoding="utf-8")) if s.get("published") is True]
    for s in studies:
        gaps = missing(s)
        if gaps:
            sys.exit(f"Case study “{s.get('clinic')}” is marked as published but these fields are empty:\n  - " + "\n  - ".join(gaps))
    return studies


def insert(page, lang):
    """Fills the marker on a homepage; leaves it empty while nothing is approved."""
    studies = approved()
    body = "\n" + render(studies, lang) + "\n" if studies else ""
    new, n = re.subn(re.escape(START) + r".*?" + re.escape(END), lambda m: START + body + END, page, count=1, flags=re.S)
    assert n == 1, "case study markers missing"
    return new


def preview():
    blank = json.loads(DATA.read_text(encoding="utf-8"))

    def fill(v, k=""):
        if isinstance(v, dict):
            return {a: fill(b, a) for a, b in v.items()}
        if isinstance(v, list):
            return [fill(x, k) for x in v] or ["______", "______"]
        return "______" if v is None else v
    home = (ROOT / "index.html").read_text(encoding="utf-8")
    home = re.sub(r"<script\b.*?</script>", "", home, flags=re.S).replace('<html lang="fr-CA"', '<html data-theme="blue" lang="fr-CA"')
    head = home[: home.index("<body>")]
    out = pathlib.Path(tempfile.gettempdir()) / "sss-case-study-preview.html"
    out.write_text(head + "<body><p style='padding:20px'>Preview with blanks. Not part of the site.</p>" + render(fill(blank), "fr") + render(fill(blank), "en") + "</body></html>", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    preview() if "--preview" in sys.argv else print("published:", [s["clinic"] for s in approved()] or "none")
