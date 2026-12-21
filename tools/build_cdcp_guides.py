#!/usr/bin/env python3
"""Builds the two patient-facing CDCP / RCSD guide pages from one template.

    /cdcp-calculator/index.html   (English, national)
    /calculateur-rcsd/index.html  (French, Quebec first)

Facts come from canada.ca and RAMQ; the dates and figures are in FACTS below.
Re-run after editing:  python3 tools/build_cdcp_guides.py
The page shell, footer and CSS are shared with the other pages (site_common.py, page.css).
"""
from site_common import (SITE, french, breadcrumbs, esc, faq_html, faqpage, org_ref, section_html, shell, webapp, webpage, website,
                         widget_html, write)

FACTS = {
    "verified_iso": "2026-11-18",
    "modified_iso": "2026-12-21",
    "stats_asof_iso": "2026-11-30",
}

# --------------------------------------------------------------------------
# Content
# --------------------------------------------------------------------------
EN = {
    "lang": "en",
    "path": "/cdcp-calculator/",
    "title": "CDCP Calculator 2026: Eligibility and Co-Pay | SSS",
    "desc": "Check if you qualify for the Canadian Dental Care Plan and estimate your co-pay in 60 seconds. Official 2026–27 income tiers, coverage and renewal dates.",
    "og_title": "CDCP calculator: eligibility and co-pay in 60 seconds",
    "nav": [("/en/#services", "Method"), ("/en/pricing/", "Pricing"), ("/en/cdcp-calculator-for-clinics/", "For clinics")],
    "nav_cta": ("/en/cdcp-calculator-for-clinics/", "For dental clinics"),
    "crumbs": [("SSS", "/en/"), ("CDCP calculator", "/cdcp-calculator/")],
    "eyebrow": "Canadian Dental Care Plan · 2026–27",
    "h1": "CDCP calculator: check your eligibility and co-pay in 60 seconds.",
    "sub": "Four questions based on the federal rules, then an estimate of your share for a typical visit. No account, no email.",
    "verified": "Rules checked against canada.ca on November 18, 2026.",
    "calc_kicker": "Free eligibility check",
    "calc_title": "Do you qualify, and how much will you pay?",
    "calc_note": "An estimate, not a decision. Only Service Canada confirms eligibility, and your dentist confirms the fee.",
    "widget": {"lang": "en", "province": "ON", "clinic": "a CDCP dentist near you",
               "booking": "https://www.sunlife.ca/sl/cdcp/en/member/provider-search/"},
    "sections": [
        {"id": "eligibility", "label": "Who qualifies", "title": "Four requirements, all of them.",
         "lede": "These are the federal requirements on canada.ca. Your spouse or common-law partner has to meet the tax ones too.",
         "grid": [
            ("No dental insurance", "No access to private coverage", "Not through a job, a pension, a family member's plan or a health spending account. Having access counts, even if you don't use it."),
            ("Income", "Under $90,000", "Adjusted family net income: line 23600 for you and your spouse or partner, adjusted for UCCB and RDSP amounts."),
            ("Taxes", "Last year's return filed", "You, and your spouse or common-law partner if you have one."),
            ("Residency", "Canadian resident for tax purposes", "Also applies to your spouse or common-law partner."),
         ],
         "after": "A provincial or territorial dental program does not disqualify you. If you have both, the plans coordinate so nothing is paid twice."},
        {"id": "copay", "label": "What you pay", "title": "Your share depends on family income.",
         "lede": "CDCP pays a percentage of its own established fee for each covered service. The rest is your co-payment.",
         "table": {"head": ["Adjusted family net income", "CDCP pays", "Your co-payment"],
                   "rows": [["Under $70,000", "100%", "0%"], ["$70,000 to $79,999", "60%", "40%"],
                            ["$80,000 to $89,999", "40%", "60%"], ["$90,000 or more", "Not eligible", "Full fee"]]},
         "example_title": "Canada.ca's own example: a service with a $134 CDCP fee",
         "example": [("Under $70,000", "CDCP pays $134. You pay $0."), ("$70,000 to $79,999", "CDCP pays $80.40. You pay $53.60."),
                     ("$80,000 to $89,999", "CDCP pays $53.60. You pay $80.40.")],
         "after": "Your dentist's fee can be higher than the CDCP fee. When it is, you pay the difference on top of any co-payment. Ask the clinic for an estimate before treatment."},
        {"id": "coverage", "label": "What's covered", "title": "Most everyday care is covered, and some of it needs approval first.",
         "lede": "The covered services, as canada.ca lists them. Items marked * require preauthorization: your dentist asks CDCP before treatment, and not every request is approved.",
         "cols": [
            ("Preventive", ["Exams, including emergency exams", "X-rays", "Cleaning (scaling)", "Fluoride", "Sealants"]),
            ("Basic", ["Fillings", "Root canals (re-treatment*)", "Cleaning under the gumline", "Treating abscesses", "Gum disease management"]),
            ("Major", ["Crowns*", "Complete dentures", "Partial dentures*", "Denture repairs and relines", "Extractions and oral surgery"]),
            ("Sedation", ["Nitrous oxide and oral sedation", "Conscious sedation*", "General anesthesia*"]),
         ],
         "after": "Orthodontic services, such as braces, are currently not available under CDCP. Implants, whitening and veneers are not on the covered list."},
        {"id": "renewal", "label": "Apply and renew", "title": "Coverage runs July 1 to June 30 and does not renew on its own.",
         "steps": [
            ("Apply", "Applications for the 2026–27 benefit period are open. Apply online on canada.ca or by phone at 1‑833‑537‑4342."),
            ("Get your coverage date", "Once approved, you get a coverage start date. Book after that date: care received before it is not covered. Sun Life processes CDCP claims for the government."),
            ("Renew each spring", "In 2026, renewal ran April 15 to June 1. Members who did not renew lost coverage on June 30 and can reapply, with a gap in coverage."),
         ],
         "after": "Care received while you are not covered is not reimbursed later."},
        {"id": "quebec", "label": "In Quebec", "title": "RAMQ pays first for what it covers.",
         "lede": "For children under 10 and people on financial assistance with a claim booklet, the dentist bills RAMQ for RAMQ-covered services. CDCP can cover the services RAMQ does not, such as cleanings, if the patient is eligible.",
         "link": ("/calculateur-rcsd/", "Read the full Quebec guide, in French")},
        {"id": "numbers", "label": "By the numbers", "title": "CDCP in 2026–27, as of November 30, 2026.",
         "stats": [("5,350,103", "people enrolled for 2026–27"), ("2,173,388", "of them have already had a claim approved"),
                   ("29,905", "participating oral health providers"), ("1,477,469", "people enrolled in Quebec")],
         "after": "Source: Canadian Dental Care Plan application statistics, canada.ca, updated weekly."},
        {"id": "clinics", "label": "For dental clinics", "title": "Run a dental clinic? This calculator can sit on your website, free.",
         "lede": "Same calculator, your clinic's name and colours, your booking link. SSS installs it in one 30-minute call.",
         "cta": ("Put the CDCP calculator on your clinic's website.", "/en/cdcp-calculator-for-clinics/", "See the clinic version")},
    ],
    "faq_label": "Questions", "faq_title": "What people ask about CDCP.",
    "faq": [
        ("Is the Canadian Dental Care Plan free?", "It is free to apply and renew. Care is fully covered at CDCP fees only if your adjusted family net income is under $70,000. Between $70,000 and $89,999 you pay a 40% or 60% co-payment, and any clinic fee above the CDCP fee is also yours."),
        ("Who qualifies for CDCP?", "Canadian residents for tax purposes with no access to private dental insurance, an adjusted family net income under $90,000, and last year's tax return filed, for themselves and their spouse or common-law partner."),
        ("How much will I pay at the dentist with CDCP?", "Your co-payment is 0%, 40% or 60% of the CDCP fee depending on family income, plus any difference between your dentist's fee and the CDCP fee. The calculator on this page estimates it for a typical visit."),
        ("Does CDCP cover braces, Invisalign or implants?", "No. Orthodontic services are currently not available under CDCP, and implants are not on the list of covered services."),
        ("Does every dentist accept CDCP?", "No, but most do: 29,905 oral health providers participated as of November 30, 2026. Ask the clinic before booking, or use the provider search on Sun Life's CDCP site."),
        ("Can my dentist charge more than CDCP pays?", "Yes. CDCP fees are often below provincial fee guides. If the clinic's fee is higher, you pay the difference, in addition to any co-payment."),
        ("When do I need to renew CDCP?", "Every year, in the spring. In 2026 the renewal window ran April 15 to June 1, and coverage for those who did not renew ended June 30."),
        ("I missed the renewal deadline. What now?", "You can apply again for the 2026–27 benefit period, but you will have a gap in coverage, and care received during the gap is not reimbursed."),
    ],
    "sources_label": "Sources",
    "sources": [
        ("Do you qualify, canada.ca", "https://www.canada.ca/en/services/benefits/dental/dental-care-plan/qualify.html"),
        ("What is covered, canada.ca", "https://www.canada.ca/en/services/benefits/dental/dental-care-plan/coverage.html"),
        ("Examples of co-payments and additional charges, canada.ca", "https://www.canada.ca/en/services/benefits/dental/dental-care-plan/coverage/examples-copayments-additional-charges.html"),
        ("Application statistics, canada.ca", "https://www.canada.ca/en/services/benefits/dental/dental-care-plan/statistics.html"),
        ("Coordination with Quebec programs, canada.ca", "https://www.canada.ca/en/services/benefits/dental/dental-care-plan/providers/fact-sheet-qc.html"),
    ],
    "disclaimer": "SSS is a marketing agency for dental clinics. This page is general information, not advice, and it is not affiliated with the Government of Canada.",
    "app_name": "CDCP eligibility and co-pay calculator", "app_audience": "Dental patients in Canada",
    "og_image": "/cdcp/og-image.png",
}

FR = {
    "lang": "fr",
    "path": "/calculateur-rcsd/",
    "title": "Calculateur RCSD 2026 | Patients et clinique dentaire | SSS",
    "desc": "Calculateur RCSD gratuit : admissibilité et quote-part en 60 secondes. Vous dirigez une clinique dentaire ? Installez-le sur votre site, sans frais.",
    "og_title": "Calculateur RCSD : admissibilité et quote-part en 60 secondes",
    "nav": [("/#services", "Méthode"), ("/tarifs/", "Tarifs"), ("/rcsd/", "Pour les cliniques")],
    "nav_cta": ("/rcsd/", "Pour les cliniques dentaires"),
    "crumbs": [("SSS", "/"), ("Calculateur RCSD", "/calculateur-rcsd/")],
    "eyebrow": "Régime canadien de soins dentaires · 2026-2027",
    "h1": "Calculateur RCSD : vérifiez votre admissibilité et votre quote-part en 60 secondes.",
    "sub": "Quatre questions fondées sur les règles fédérales, puis une estimation de votre part pour une visite type. Sans compte, sans courriel.",
    "verified": "Règles vérifiées sur canada.ca le 18 novembre 2026.",
    "calc_kicker": "Vérification gratuite",
    "calc_title": "Êtes-vous admissible, et combien paierez-vous ?",
    "calc_note": "Une estimation, pas une décision. Seul Service Canada confirme l'admissibilité, et votre dentiste confirme ses honoraires.",
    "widget": {"lang": "fr", "province": "QC", "clinic": "un dentiste RCSD près de chez vous",
               "booking": "https://www.sunlife.ca/sl/cdcp/fr/member/provider-search/"},
    "sections": [
        {"id": "cliniques", "label": "Pour les cliniques dentaires", "title": "Un calculateur RCSD pour le site de votre clinique dentaire.",
         "lede": "C'est le même outil que ci-dessus, au nom de votre clinique. Le patient sait s'il est admissible et ce qu'il paiera avant d'appeler votre réception.",
         "grid": [
            ("Prix", "Gratuit", "Aucuns frais d'installation, aucun abonnement. Le badge « Propulsé par SSS » reste affiché sous l'outil."),
            ("Installation", "Un appel de 30 minutes", "Avec le propriétaire ou le gestionnaire. WordPress, Squarespace, Wix, Webflow, Shopify ou site sur mesure."),
            ("À vos couleurs", "Votre nom, votre bouton", "Le bouton du résultat mène à votre page de prise de rendez-vous. Votre numéro peut s'y ajouter."),
            ("Langues", "Français et anglais", "L'estimation suit la province de la clinique et son guide tarifaire 2026."),
         ],
         "cta": ("Mettez ce calculateur RCSD sur le site de votre clinique.", "/rcsd/", "Voir la version pour cliniques")},
        {"id": "admissibilite", "label": "Qui est admissible", "title": "Quatre conditions, toutes requises.",
         "lede": "Ce sont les conditions fédérales publiées sur canada.ca. Votre conjoint·e ou conjoint·e de fait doit aussi remplir celles qui touchent l'impôt.",
         "grid": [
            ("Aucune assurance dentaire", "Aucun accès à une couverture privée", "Ni par l'emploi, ni par un régime de retraite, ni par le régime d'un membre de la famille, ni par un compte de gestion santé. Y avoir accès suffit, même sans l'utiliser."),
            ("Revenu", "Moins de 90 000 $", "Revenu familial net rajusté : ligne 23600 pour vous et votre conjoint·e, rajustée pour la PUGE et le REEI."),
            ("Impôts", "Déclaration de l'an dernier produite", "Pour vous, et pour votre conjoint·e ou conjoint·e de fait, le cas échéant."),
            ("Résidence", "Résident canadien aux fins de l'impôt", "S'applique aussi à votre conjoint·e ou conjoint·e de fait."),
         ],
         "after": "Une couverture par un programme provincial, comme la RAMQ, ne vous rend pas inadmissible. Les régimes se coordonnent pour que rien ne soit payé deux fois."},
        {"id": "quote-part", "label": "Ce que vous payez", "title": "Votre part dépend du revenu familial.",
         "lede": "Le RCSD paie un pourcentage de ses propres tarifs établis pour chaque soin couvert. Le reste est votre quote-part.",
         "table": {"head": ["Revenu familial net rajusté", "Le RCSD paie", "Votre quote-part"],
                   "rows": [["Moins de 70 000 $", "100 %", "0 %"], ["De 70 000 $ à 79 999 $", "60 %", "40 %"],
                            ["De 80 000 $ à 89 999 $", "40 %", "60 %"], ["90 000 $ ou plus", "Non admissible", "Plein tarif"]]},
         "example_title": "L'exemple de canada.ca : un soin dont le tarif RCSD est de 134 $",
         "example": [("Moins de 70 000 $", "Le RCSD paie 134 $. Vous payez 0 $."), ("De 70 000 $ à 79 999 $", "Le RCSD paie 80,40 $. Vous payez 53,60 $."),
                     ("De 80 000 $ à 89 999 $", "Le RCSD paie 53,60 $. Vous payez 80,40 $.")],
         "after": "Les honoraires de votre dentiste peuvent dépasser le tarif du RCSD, ce qui arrive souvent au Québec avec le guide de l'ACDQ. La différence s'ajoute alors à votre quote-part. Demandez une estimation à la clinique avant le traitement."},
        {"id": "couverture", "label": "Ce qui est couvert", "title": "La plupart des soins courants sont couverts, certains avec une autorisation préalable.",
         "lede": "Les soins couverts, tels que canada.ca les énumère. Ceux marqués * exigent une autorisation préalable : votre dentiste la demande au RCSD avant le traitement, et toutes les demandes ne sont pas acceptées.",
         "cols": [
            ("Prévention", ["Examens, y compris d'urgence", "Radiographies", "Nettoyage (détartrage)", "Fluorure", "Scellants"]),
            ("Soins de base", ["Obturations (plombages)", "Traitements de canal (reprise*)", "Nettoyage sous la gencive", "Traitement des abcès", "Traitement des maladies des gencives"]),
            ("Soins majeurs", ["Couronnes*", "Prothèses complètes", "Prothèses partielles*", "Réparations et regarnissages", "Extractions et chirurgie buccale"]),
            ("Sédation", ["Protoxyde d'azote et sédation orale", "Sédation consciente*", "Anesthésie générale*"]),
         ],
         "after": "Les services d'orthodontie, comme les broches, ne sont pas offerts par le RCSD pour le moment. Les implants, le blanchiment et les facettes ne figurent pas parmi les soins couverts."},
        {"id": "ramq", "label": "Au Québec", "title": "La RAMQ paie d'abord ce qu'elle couvre, et le RCSD peut couvrir le reste.",
         "lede": "Pour les enfants de moins de 10 ans et les prestataires d'une aide financière avec carnet de réclamation, le dentiste facture la RAMQ pour les services qu'elle couvre. Le RCSD ne paie pas ces services-là. Pour les soins couverts par le RCSD que la RAMQ ne couvre pas, la clinique peut réclamer au RCSD si le patient y est admissible.",
         "table": {"head": ["Enfant de moins de 10 ans", "Qui paie"],
                   "rows": [["Examen annuel ou d'urgence, radiographies", "RAMQ"], ["Plombages, extractions, traitements de canal", "RAMQ"],
                            ["Nettoyage (détartrage), fluorure, scellants", "RCSD, si l'enfant est admissible"],
                            ["Orthodontie (broches)", "Ni l'un ni l'autre"]]},
         "after": "La RAMQ couvre aussi plusieurs chirurgies buccales en milieu hospitalier, pour toute personne qui présente une carte d'assurance maladie valide."},
        {"id": "renouvellement", "label": "Demande et renouvellement", "title": "La couverture va du 1er juillet au 30 juin et ne se renouvelle pas toute seule.",
         "steps": [
            ("Faire la demande", "Les demandes pour la période 2026-2027 sont ouvertes. En ligne sur canada.ca, ou par téléphone au 1‑833‑537‑4342."),
            ("Attendre la date de début", "Une fois la demande acceptée, vous obtenez une date de début de couverture. Réservez après cette date : les soins reçus avant ne sont pas couverts. La Sun Life traite les réclamations du RCSD pour le gouvernement."),
            ("Renouveler chaque printemps", "En 2026, le renouvellement a eu lieu du 15 avril au 1er juin. Les membres qui n'ont pas renouvelé ont perdu leur couverture le 30 juin et peuvent refaire une demande, avec une période sans couverture."),
         ],
         "after": "Les soins reçus pendant une période sans couverture ne sont pas remboursés par la suite."},
        {"id": "chiffres", "label": "En chiffres", "title": "Le RCSD en 2026-2027, au 30 novembre 2026.",
         "stats": [("1 477 469", "personnes inscrites au Québec"), ("543 525", "d'entre elles ont déjà eu une réclamation approuvée"),
                   ("5 886", "fournisseurs de soins participants au Québec"), ("5 350 103", "personnes inscrites au Canada")],
         "after": "Source : statistiques sur les demandes au Régime canadien de soins dentaires, canada.ca, mises à jour chaque semaine."},
    ],
    "faq_label": "Questions", "faq_title": "Ce qu'on demande le plus sur le RCSD.",
    "faq": [
        ("Le Régime canadien de soins dentaires est-il gratuit ?", "La demande et le renouvellement sont gratuits. Les soins sont entièrement couverts au tarif du RCSD seulement si votre revenu familial net rajusté est de moins de 70 000 $. De 70 000 $ à 89 999 $, vous payez une quote-part de 40 % ou de 60 %, et tout écart entre les honoraires de la clinique et le tarif du RCSD reste à votre charge."),
        ("Qui est admissible au RCSD ?", "Les résidents canadiens aux fins de l'impôt qui n'ont accès à aucune assurance dentaire privée, dont le revenu familial net rajusté est de moins de 90 000 $ et qui ont produit leur déclaration de revenus de l'an dernier, ainsi que leur conjoint·e."),
        ("Combien vais-je payer chez le dentiste avec le RCSD ?", "Votre quote-part est de 0 %, 40 % ou 60 % du tarif du RCSD selon le revenu familial, plus tout écart entre les honoraires de votre dentiste et ce tarif. Le calculateur de cette page l'estime pour une visite type."),
        ("Le RCSD couvre-t-il les broches, l'Invisalign ou les implants ?", "Non. Les services d'orthodontie ne sont pas offerts par le RCSD pour le moment, et les implants ne figurent pas parmi les soins couverts."),
        ("Quelle est la différence entre la RAMQ et le RCSD ?", "La RAMQ est le régime du Québec : elle couvre certains soins dentaires pour les enfants de moins de 10 ans et les prestataires d'une aide financière, et paie d'abord ce qu'elle couvre. Le RCSD est fédéral et peut couvrir les soins que la RAMQ ne couvre pas, comme le nettoyage, pour les personnes admissibles."),
        ("Tous les dentistes acceptent-ils le RCSD ?", "Non, mais la plupart : au Québec, 5 886 fournisseurs de soins participaient au 30 novembre 2026. Demandez à la clinique avant de réserver, ou utilisez l'outil de recherche de fournisseurs de la Sun Life."),
        ("Mon dentiste peut-il facturer plus que ce que paie le RCSD ?", "Oui. Les tarifs du RCSD sont souvent inférieurs au guide de l'ACDQ. Si les honoraires de la clinique sont plus élevés, vous payez la différence, en plus de votre quote-part."),
        ("Quand dois-je renouveler le RCSD ?", "Chaque année, au printemps. En 2026, la période de renouvellement allait du 15 avril au 1er juin, et la couverture des personnes qui n'ont pas renouvelé a pris fin le 30 juin."),
        ("Comment ajouter le calculateur RCSD au site d'une clinique dentaire ?", "SSS l'installe sans frais pendant un appel de 30 minutes avec le propriétaire ou le gestionnaire. Il porte le nom et les couleurs de la clinique, et son bouton mène à votre prise de rendez-vous. [Voir la version pour les cliniques dentaires](/rcsd/)."),
    ],
    "sources_label": "Sources",
    "sources": [
        ("Êtes-vous admissible, canada.ca", "https://www.canada.ca/fr/services/prestations/dentaire/regime-soins-dentaires/admissibilite.html"),
        ("Ce qui est couvert, canada.ca", "https://www.canada.ca/fr/services/prestations/dentaire/regime-soins-dentaires/couverture.html"),
        ("Statistiques sur les demandes, canada.ca", "https://www.canada.ca/fr/services/prestations/dentaire/regime-soins-dentaires/statistiques.html"),
        ("Coordination entre le RCSD et les programmes du Québec, canada.ca", "https://www.canada.ca/fr/services/prestations/dentaire/regime-soins-dentaires/fournisseurs/fiche-qc.html"),
        ("Services dentaires, RAMQ", "https://www.ramq.gouv.qc.ca/fr/citoyens/assurance-maladie/services-dentaires"),
    ],
    "disclaimer": "SSS est une agence de marketing pour cliniques dentaires. Cette page est de l'information générale, pas un avis, et n'est pas affiliée au gouvernement du Canada.",
    "app_name": "Calculateur d'admissibilité et de quote-part RCSD", "app_audience": "Patients et cliniques dentaires au Québec et au Canada",
    "og_image": "/rcsd/og-image.png",
}


def build(c):
    fr = c["lang"] == "fr"
    path = c["path"]
    about = {"@type": "GovernmentService", "name": "Régime canadien de soins dentaires" if fr else "Canadian Dental Care Plan",
             "provider": {"@type": "GovernmentOrganization", "name": "Gouvernement du Canada" if fr else "Government of Canada"},
             "areaServed": {"@type": "Country", "name": "Canada"}}
    nodes = [
        webpage(path, c["lang"], c["title"], c["desc"], FACTS["modified_iso"], about=about, breadcrumb={"@id": SITE + path + "#crumbs"}),
        breadcrumbs(path, c["crumbs"]),
        webapp(path, c["lang"], c["app_name"], c["desc"], c["app_audience"]),
        org_ref(), website(), faqpage(path, c["faq"]),
    ]
    w = dict(c["widget"], note=c["calc_note"])
    calc = f"""<section class="section section--surface-b" id="calculator" aria-labelledby="calcTitle">
  <div class="section-rule"></div>
  <div class="container">
    <div class="section-head fade-in"><span>{esc(c['calc_kicker'])}</span></div>
    <h2 class="calc-title fade-in d1" id="calcTitle">{esc(c['calc_title'])}</h2>
{widget_html(w)}
  </div>
</section>"""
    sections = "\n\n".join(section_html(i, s) for i, s in enumerate(c["sections"]))
    sources = "".join(f'<li><a href="{u}" rel="noopener" target="_blank">{esc(n)}</a></li>' for n, u in c["sources"])
    tone = "section--surface-b" if len(c["sections"]) % 2 else "section--paper"
    faq = f"""<section class="section {tone}" id="faq" aria-labelledby="faqTitle">
  <div class="section-rule"></div>
  <div class="container">
    <div class="section-head fade-in"><span>{esc(c['faq_label'])}</span></div>
    <h2 class="section-title fade-in d1" id="faqTitle">{esc(c['faq_title'])}</h2>
    <div class="faq fade-in d2">
{faq_html(c['faq'])}
    </div>
    <div class="sources">
      <h2>{esc(c['sources_label'])}</h2>
      <ul>{sources}</ul>
      <p class="disclaimer">{esc(c['disclaimer'])}</p>
    </div>
  </div>
</section>"""
    return shell(dict(c, generator="tools/build_cdcp_guides.py", nodes=nodes, body="\n\n".join([calc, sections, faq]), widget=True))


def main():
    for c in (EN, french(FR)):
        write(c["path"], build(c))


if __name__ == "__main__":
    main()
