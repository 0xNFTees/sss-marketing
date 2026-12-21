#!/usr/bin/env python3
"""Rebuilds every generated page, then sitemap.xml.   Run:  python3 tools/build_all.py

What to edit for what:
  Homepages (FR and EN)          index.html
  Pricing (FR and EN)            tarifs/index.html, titles in tools/build_en.py
  Services, cities, price guide,
  calculator page for clinics    tools/pages_fr.py, tools/pages_en.py
  CDCP / RCSD patient guides     tools/build_cdcp_guides.py
  Holiday email pages            tools/build_holiday.py
  Footer links, page list,
  company data for Google        tools/site_common.py
  Case studies                   tools/case_studies.json

Then check:  python3 tests/seo.test.py
"""
import build_cdcp_guides, build_en, build_holiday, build_pages, build_sitemap
from site_common import ROOT, set_embed_version

build_en.home()
build_en.pricing()
build_holiday.build()
build_cdcp_guides.main()
build_pages.main()
build_sitemap.main()

pilot = ROOT / "123" / "index.html"     # hand-written pilot page, only the calculator's version changes
pilot.write_text(set_embed_version(pilot.read_text(encoding="utf-8")), encoding="utf-8")
