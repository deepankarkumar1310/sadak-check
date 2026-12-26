"""Milestone 3, step 2: build the sharp-image checking page.

For each road with a sharp capture before and after its recorded work, the page shows what the records
say, a timeline of the captures, and a link that opens Esri's Wayback app in swipe mode (before on the
left, after on the right) at the middle of the road; points a quarter and three quarters along it are
offered too. The person marks what the road looks like before and after. Marks are saved in the
page's own database (claude.ai artifact) so they can be scored with 11_score_checks.py.

Usage: python scripts/10_check_page.py results/m3_sharp_dates.json site/check.html
"""
import json
import sys
from pathlib import Path

ZOOM = 18
MIN_GAP_DAYS = 20  # a capture must be this far outside the work period to count as before/after


def month_index(ym):
    return int(ym[:4]) * 12 + int(ym[5:7]) - 1


def pick(road):
    """Last capture before the work started and first after it reached 90%."""
    w, caps = road["work"], [c for c in road["captures"] if c.get("date")]
    if "first_rise" in w:
        s, e = month_index(w["first_rise"]), month_index(w["reached_90pct"])
        before = [c for c in caps if month_index(c["date"][:7]) < s]
        after = [c for c in caps if month_index(c["date"][:7]) > e]
        return (before[-1] if before else None), (after[0] if after else None)
    # finished before the report starts (early 2017): only the first capture after that is asked about
    after = [c for c in caps if c["date"] >= "2017-03"]
    return None, (after[0] if after else None)


def main(dates_json, out_html):
    roads = json.load(open(dates_json))
    items = []
    for i, r in enumerate(roads):
        b, a = pick(r)
        if a is None or ("first_rise" in r["work"] and b is None):
            continue
        items.append(dict(id=f"r{i:03d}", name=r["road_name"], block=r["block"], km=r["sanctioned_km"],
                          sanction=r["sanction_year"], work=r["work"], points=r["points"],
                          caps=[dict(d=c["date"], s=c.get("sensor"), m=c.get("res_m"), rel=c["release"])
                                for c in r["captures"] if c.get("date")],
                          before=b and dict(d=b["date"], rel=b["release"], s=b.get("sensor"), m=b.get("res_m")),
                          after=dict(d=a["date"], rel=a["release"], s=a.get("sensor"), m=a.get("res_m"))))
    items.sort(key=lambda x: (x["before"] is None, x["block"], x["name"]))
    tpl = Path(__file__).with_name("check_page_template.html").read_text(encoding="utf-8")
    data = json.dumps(dict(zoom=ZOOM, roads=items), separators=(",", ":")).replace("<", "\\u003c")
    Path(out_html).parent.mkdir(parents=True, exist_ok=True)
    Path(out_html).write_text(tpl.replace("/*DATA*/null", data), encoding="utf-8")
    n_both = sum(1 for x in items if x["before"])
    print(f"{len(items)} roads on the page ({n_both} with before and after, {len(items) - n_both} finished-road checks) -> {out_html}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
