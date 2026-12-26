"""Download the OMMAS "Layer Wise Length - Inprogress Road" report, road by road, without a browser.

OMMAS (now at pmgsy.dord.gov.in) only answers Indian networks, so run this on a computer in India.
It uses only the Python standard library.

How it works: the report is a SQL Server Reporting Services report. The script opens it at state
level, "clicks" the state and then the district the same way the page does (Drillthrough postbacks),
and then uses the report viewer's own export link to download the road-level table as CSV.

Usage:
  python scripts/ommas/fetch_layerwise.py --state 5 --state-name Bihar --district 62 --years 2017-2025 --month 12
  python scripts/ommas/fetch_layerwise.py --state 5 --state-name Bihar --district 62 --years 2019-2020 --months 1-12
(Every month of two years takes about 6 minutes; files already downloaded are skipped.)
State and district codes are OMMAS's own (Bihar = 5, Begusarai = 62); --list-districts 5 prints them.
Output: data/ommas/raw/layerwise_s<state>_d<district>_<year>_<month>.csv (exactly as OMMAS exports it).
"""
import argparse
import html as htmlmod
import http.cookiejar
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://pmgsy.dord.gov.in"
REPORT = "/PMGSYCitizen/LayerWiseLength"
UA = "Mozilla/5.0 (sadak-check research script; polite, one request at a time)"
PAUSE_S = 2  # be gentle with a government server


class Session:
    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.op.addheaders = [("User-Agent", UA)]

    def get(self, url):
        time.sleep(PAUSE_S)
        return self.op.open(url, timeout=180).read()

    def post(self, url, fields, headers=None):
        time.sleep(PAUSE_S)
        req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), headers=headers or {})
        return self.op.open(req, timeout=180).read()


def list_districts(state):
    s = Session()
    data = s.post(f"{BASE}/ProposalArea/Proposal/DistrictDetails", {"StateCode": state},
                  {"X-Requested-With": "XMLHttpRequest"})
    return [(int(d["Value"]), d["Text"].strip()) for d in json.loads(data) if str(d["Value"]) != "0"]


def hidden_fields(page):
    fields = {}
    for tag in re.findall(r"<input[^>]*>", page):
        if 'type="hidden"' not in tag:
            continue
        name = re.search(r'name="([^"]+)"', tag)
        value = re.search(r'value="([^"]*)"', tag)
        if name:
            fields[htmlmod.unescape(name.group(1))] = htmlmod.unescape(value.group(1)) if value else ""
    return fields


def export_csv(sess, page):
    m = re.search(r'"ExportUrlBase":"([^"]+)"', page)
    if not m:
        raise RuntimeError("report page has no export link (OMMAS may have shown an error)")
    return sess.get(BASE + json.loads('"' + m.group(1) + '"') + "CSV").decode("utf-8-sig", "replace")


def drill(sess, page, link_text):
    """Click the report link whose text is `link_text`; return the new report page."""
    pat = (r"InvokeReportAction\('Drillthrough','([^']+)'\);return false;\"[^>]*>\s*"
           + re.escape(link_text) + r"\s*</a>")
    m = re.search(pat, page, re.I)
    if not m:
        raise RuntimeError(f"no clickable '{link_text}' in the report")
    action = htmlmod.unescape(re.search(r'<form[^>]*action="([^"]+)"', page).group(1))
    fields = hidden_fields(page)
    fields.update({"__EVENTTARGET": "ReportViewer$ctl03", "__EVENTARGUMENT": "",
                   "ReportViewer$ctl03$ctl00": "Drillthrough", "ReportViewer$ctl03$ctl01": m.group(1)})
    return sess.post(urllib.parse.urljoin(BASE + "/", action), fields).decode("utf-8", "replace")


def road_level_csv(state, state_name, district, district_name, year, month):
    """Follow the website's own path: open at state level (Level 2), click the state, click the district.

    Opening at Level 3 directly and clicking the district gives an empty table: the drill-down only
    passes the right settings when it starts where the website starts.
    """
    sess = Session()
    params = dict(_r=REPORT, Level=2, State=state, District=district, Year=year, Month=month, pmgsy=0,
                  AGENCY=0, Collaboration=0, ProposalType="P", StateName=state_name,
                  DistName=district_name, StagePhase=0)
    page = sess.get(f"{BASE}/MvcReportViewer.aspx?{urllib.parse.urlencode(params)}").decode("utf-8", "replace")
    page = drill(sess, page, state_name)
    page = drill(sess, page, district_name)
    return export_csv(sess, page), page


def years(spec):
    a, _, b = spec.partition("-")
    return range(int(a), int(b or a) + 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=int, default=5)
    ap.add_argument("--state-name", default="Bihar")
    ap.add_argument("--district", type=int)
    ap.add_argument("--years", default="2017-2025")
    ap.add_argument("--month", type=int, default=12)
    ap.add_argument("--months", help="several months, e.g. 1-12 (overrides --month)")
    ap.add_argument("--out", type=Path, default=Path("data/ommas/raw"))
    ap.add_argument("--list-districts", type=int, metavar="STATE")
    a = ap.parse_args()

    if a.list_districts:
        for code, name in list_districts(a.list_districts):
            print(code, name)
        return
    if not a.district:
        sys.exit("give --district (see --list-districts)")
    names = dict(list_districts(a.state))
    dname = names[a.district]
    a.out.mkdir(parents=True, exist_ok=True)
    months = years(a.months) if a.months else [a.month]
    for y in years(a.years):
        for mo in months:
            out = a.out / f"layerwise_s{a.state}_d{a.district}_{y}_{mo:02d}.csv"
            if out.exists():
                print(f"{y}-{mo:02d}: already have {out.name}")
                continue
            try:
                csv, _ = road_level_csv(a.state, a.state_name, a.district, dname, y, mo)
            except Exception as e:  # keep going; one bad month shouldn't stop the rest
                print(f"{y}-{mo:02d}: FAILED {e}")
                continue
            out.write_text(csv, encoding="utf-8")
            print(f"{y}-{mo:02d}: {len(csv.splitlines())} lines -> {out}")

if __name__ == "__main__":
    main()
