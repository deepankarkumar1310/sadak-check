"""Milestone 3, step 3: compare what people saw in sharp images with what the records say.

Input: the marks saved by the checking page (exported to a JSON file: either {road_id: marks} or a
list of {"id": road_id, "data": marks}), and the page's road list (site/check.html's data is rebuilt
from results/m3_sharp_dates.json by 10_check_page.py, so the same ids come back).

Readings, per road:
  - images agree with the records: earth or gravel before the recorded work and black-top after it
    (or, for a road the records call finished by early 2017, black-top in the first image after that);
  - black-top already before the recorded work: expected for upgrades of older roads (PMGSY-III),
    worth a look for new roads;
  - no black-top seen after the recorded work: the records and the image disagree; a road to check on
    the ground (the image may be old, blurred or of the wrong strip, which is why it is only a check);
  - can't tell: the person could not see the road clearly in one of the two images.

Usage: python scripts/11_score_checks.py marks.json results/m3_sharp_dates.json results/m3_checks.json results/m3_summary.md
"""
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

spec = importlib.util.spec_from_file_location("page", Path(__file__).with_name("10_check_page.py"))
page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(page)

READINGS = {
    "agree": "images agree with the records",
    "before": "black-top already before the recorded work",
    "disagree": "no black-top seen after the recorded work",
    "unsure": "can't tell from the images",
    "worse": "black-top before, earth or gravel after",
}


def load_marks(path):
    raw = json.load(open(path))
    if isinstance(raw, dict):
        return raw
    return {x["id"]: x.get("data", x) for x in raw}


def reading(road, m):
    after = m.get("after")
    if "first_rise" not in road["work"]:
        return {"blacktop": "agree", "earth": "disagree"}.get(after, "unsure")
    before = m.get("before")
    if "unsure" in (before, after) or None in (before, after):
        return "unsure"
    return {("earth", "blacktop"): "agree", ("blacktop", "blacktop"): "before",
            ("earth", "earth"): "disagree", ("blacktop", "earth"): "worse"}[(before, after)]


def main(marks_json, dates_json, out_json, out_md):
    marks = load_marks(marks_json)
    roads = json.load(open(dates_json))
    rows = []
    for i, r in enumerate(roads):
        rid = f"r{i:03d}"
        if rid not in marks:
            continue
        m = marks[rid]
        k = reading(r, m)
        rows.append(dict(id=rid, block=r["block"], road_name=r["road_name"], sanctioned_km=r["sanctioned_km"],
                         sanction_year=r["sanction_year"], work=r["work"], before=m.get("before"),
                         before_date=m.get("before_date"), after=m.get("after"), after_date=m.get("after_date"),
                         note=m.get("note", ""), reading=READINGS[k], key=k,
                         upgrade=r["sanction_year"] >= "2019"))  # PMGSY-III upgrades of older roads
    c = Counter(x["key"] for x in rows)
    clear = sum(v for k, v in c.items() if k != "unsure")
    json.dump(dict(roads=rows, counts=dict(c)), open(out_json, "w"), indent=1)

    L = ["# Milestone 3: sharp images against the records", "",
         f"{len(rows)} roads checked by eye in Esri World Imagery Wayback (0.3-0.5 m images), each at the last "
         "image before the work recorded in OMMAS and the first image after it.", "",
         "| reading | roads |", "|---|---|"]
    for k in ("agree", "before", "disagree", "worse", "unsure"):
        if c.get(k):
            L.append(f"| {READINGS[k]} | {c[k]} |")
    if clear:
        L += ["", f"Of the {clear} roads that could be seen clearly, the images agree with the records on "
              f"{c.get('agree', 0)} ({c.get('agree', 0) / clear:.0%})."]
    L += ["", "## Road by road", "",
          "| block | road | records | before | after | reading | note |", "|---|---|---|---|---|---|---|"]
    for x in sorted(rows, key=lambda x: (x["key"] != "disagree", x["block"], x["road_name"])):
        w = x["work"]
        rec = (f"{w['layer']} {w['km_before']:.2f} to {w['km_after']:.2f} km, {w['first_rise']} to {w['reached_90pct']}"
               if "first_rise" in w else f"surface complete by {w['done_by']}")
        b = f"{x['before']} ({x['before_date']})" if x["before"] else "-"
        a = f"{x['after']} ({x['after_date']})" if x["after"] else "-"
        note = x["note"].replace("|", "/").replace("\n", " ")
        L.append(f"| {x['block']} | {x['road_name']} | {rec} | {b} | {a} | {x['reading']} | {note} |")
    L += ["", "A road where the records and an image disagree is a road to look at on the ground, nothing more: "
          "the image may be older or blurrier than it seems, or show a neighbouring strip.", ""]
    open(out_md, "w").write("\n".join(L))
    print(dict(c), "->", out_json, out_md)


if __name__ == "__main__":
    main(*sys.argv[1:5])
