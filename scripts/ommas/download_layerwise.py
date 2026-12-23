"""Download the OMMAS "Layer Wise Length - Inprogress Road (Workwise)" report for many years.

Runs on YOUR computer (OMMAS only answers Indian networks). It opens a real Chrome window:

  1. You click your way to the Layer Wise report page once (as you normally would).
  2. You press Enter in this terminal.
  3. For each year, the script picks State / District / Year / Month in the dropdowns, presses the
     view button, drills down to the road-level rows, and saves every table it sees.

Output, one set per year, in --out (default data/ommas/raw/):
  <district>_<year>_<month>.html   the page as shown (kept so nothing is lost if parsing fails)
  <district>_<year>_<month>.csv    the biggest table on the page, as CSV
  network_log.jsonl                every request the report page made (helps automate it fully later)

Setup (once):
  pip install playwright pandas lxml
  playwright install chromium

Example:
  python scripts/ommas/download_layerwise.py --state Bihar --district Begusarai --years 2017-2025 --month December
Add --inspect to only record the page's dropdowns and network calls (no downloading), and send
data/ommas/raw/inspect.json to whoever maintains this script if the automatic steps fail.
"""
import argparse
import json
import re
import sys
import time
from io import StringIO
from pathlib import Path

import pandas as pd
from playwright.sync_api import sync_playwright

MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
VIEW_WORDS = re.compile(r"^\s*(view|show|go|submit|search|get report|view report)\s*$", re.I)


def norm(s):
    return re.sub(r"\s+", " ", (s or "")).strip().lower()


def frames(page):
    return [page.main_frame] + [f for f in page.frames if f != page.main_frame]


def all_selects(page):
    """Every <select> on the page and in its frames, with its visible option texts."""
    out = []
    for fr in frames(page):
        try:
            for i, el in enumerate(fr.query_selector_all("select")):
                if not el.is_visible():
                    continue
                opts = el.eval_on_selector_all("option", "os => os.map(o => [o.value, o.textContent])")
                out.append(dict(frame=fr, el=el, idx=i, id=el.get_attribute("id"), name=el.get_attribute("name"),
                                options=[(v, norm(t)) for v, t in opts]))
        except Exception:
            pass
    return out


def option_score(kind, wanted, text):
    """How well an option text matches what we want (0 = not at all)."""
    if kind == "year":
        y = str(wanted)
        if text == y:
            return 3
        # "2020-2021" / "2020-21" style: the financial year starting in `wanted`
        if re.fullmatch(rf"{y}\s*-\s*(\d{{2}}|\d{{4}})", text):
            return 2
        return 1 if y in text else 0
    if kind == "month":
        m = MONTHS.index(wanted)
        if text == wanted:
            return 3
        if text[:3] == wanted[:3] and len(text) <= 9:
            return 2
        return 1 if text in (str(m + 1), f"{m + 1:02d}") else 0
    w = norm(wanted)
    return 3 if text == w else (1 if w in text else 0)


def pick(page, kind, wanted, exclude=()):
    """Find the dropdown that contains `wanted` and select it. Returns the chosen select's key."""
    best = None
    for s in all_selects(page):
        key = (s["frame"].url, s["idx"])
        if key in exclude:
            continue
        for value, text in s["options"]:
            sc = option_score(kind, wanted, text)
            # a year dropdown is one whose options are mostly years
            if kind == "year" and sum(bool(re.match(r"^\d{4}", t)) for _, t in s["options"]) < 3:
                sc = 0
            if kind == "month" and sum(t[:3] in [m[:3] for m in MONTHS] for _, t in s["options"]) < 6:
                sc = 0
            if sc and (best is None or sc > best[0]):
                best = (sc, s, value, text)
    if not best:
        raise LookupError(f"no dropdown has an option for {kind} = {wanted!r}")
    _, s, value, text = best
    s["el"].select_option(value=value)
    print(f"  {kind:8} -> {text!r}  (dropdown id={s['id']!r} name={s['name']!r})")
    settle(page)
    return (s["frame"].url, s["idx"])


def settle(page, quiet_ms=800, timeout_s=60):
    """Wait until the page has stopped loading (OMMAS refills dropdowns with background requests)."""
    try:
        page.wait_for_load_state("networkidle", timeout=timeout_s * 1000)
    except Exception:
        pass
    time.sleep(quiet_ms / 1000)


def click_view(page):
    for fr in frames(page):
        for el in fr.query_selector_all("input[type=button], input[type=submit], button, a"):
            try:
                label = el.get_attribute("value") or el.inner_text()
            except Exception:
                continue
            if label and VIEW_WORDS.match(label) and el.is_visible():
                print(f"  click    -> {norm(label)!r}")
                el.click()
                settle(page, quiet_ms=2000, timeout_s=180)
                return
    raise LookupError("no View/Show/Go button found")


def biggest_table(page):
    best = None
    for fr in frames(page):
        try:
            html = fr.content()
        except Exception:
            continue
        try:
            for t in pd.read_html(StringIO(html)):
                if best is None or t.size > best.size:
                    best = t
        except ValueError:  # no tables in this frame
            pass
    return best


def drill_down(page, district, max_levels=3):
    """Click the district (then any 'total'-style link) until the table has a Road Name column."""
    for _ in range(max_levels):
        t = biggest_table(page)
        if t is not None and any("road" in norm(str(c)) and "name" in norm(str(c)) for c in t.columns.to_flat_index()):
            return True
        clicked = False
        for fr in frames(page):
            for a in fr.query_selector_all("a"):
                try:
                    txt = norm(a.inner_text())
                except Exception:
                    continue
                if txt == norm(district) and a.is_visible():
                    print(f"  drill    -> {txt!r}")
                    a.click()
                    settle(page, quiet_ms=2000, timeout_s=180)
                    clicked = True
                    break
            if clicked:
                break
        if not clicked:
            return False
    return False


def save(page, out, stem):
    html = "\n<!-- FRAME -->\n".join(fr.content() for fr in frames(page))
    (out / f"{stem}.html").write_text(html, encoding="utf-8")
    t = biggest_table(page)
    if t is None:
        print("  WARNING  no table found; saved the HTML only")
        return 0
    if isinstance(t.columns, pd.MultiIndex):
        t.columns = [" | ".join(str(x) for x in c if not str(x).startswith("Unnamed")) for c in t.columns]
    t.to_csv(out / f"{stem}.csv", index=False)
    print(f"  saved    -> {stem}.csv ({len(t)} rows)")
    return len(t)


def parse_years(s):
    a, _, b = s.partition("-")
    return list(range(int(a), int(b or a) + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", required=True)
    ap.add_argument("--district", required=True)
    ap.add_argument("--years", default="2017-2025", help="e.g. 2017-2025 or 2020")
    ap.add_argument("--month", default="December")
    ap.add_argument("--scheme", help="optional, e.g. 'PMGSY-I' (as written in the Scheme dropdown)")
    ap.add_argument("--out", type=Path, default=Path("data/ommas/raw"))
    ap.add_argument("--url", default="https://omms.nic.in/")
    ap.add_argument("--inspect", action="store_true", help="only record dropdowns and network calls")
    ap.add_argument("--no-wait", action="store_true", help=argparse.SUPPRESS)  # for testing
    ap.add_argument("--chrome", help=argparse.SUPPRESS)  # path to a Chromium binary, for testing
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    month = a.month.strip().lower()
    if month not in MONTHS:
        sys.exit(f"--month must be a month name, got {a.month!r}")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=a.no_wait, executable_path=a.chrome)
        page = browser.new_page(accept_downloads=True)
        log = open(a.out / "network_log.jsonl", "a", encoding="utf-8")
        page.on("request", lambda r: log.write(json.dumps(
            dict(method=r.method, url=r.url, post=r.post_data, type=r.resource_type)) + "\n"))
        page.goto(a.url)
        if not a.no_wait:
            input("\nIn the browser window, open the Layer Wise Length report page.\n"
                  "Don't pick anything in the dropdowns. Then come back here and press Enter... ")

        if a.inspect:
            info = [dict(frame=s["frame"].url, id=s["id"], name=s["name"], options=s["options"][:60])
                    for s in all_selects(page)]
            (a.out / "inspect.json").write_text(json.dumps(dict(url=page.url, selects=info), indent=1))
            print(f"Recorded {len(info)} dropdowns -> {a.out / 'inspect.json'}")
            if not a.no_wait:
                input("Now pick the options and view the report by hand, so the network calls are logged.\n"
                      "Press Enter when the road-level table is showing... ")
                save(page, a.out, "inspect_result")
            browser.close()
            return

        report_url = page.url
        done = 0
        for year in parse_years(a.years):
            stem = f"{norm(a.district).replace(' ', '_')}_{year}_{month[:3]}"
            print(f"\n{a.district} {month.title()} {year}")
            try:
                page.goto(report_url)
                settle(page)
                used = set()
                if a.scheme:
                    used.add(pick(page, "scheme", a.scheme, used))
                used.add(pick(page, "state", a.state, used))
                used.add(pick(page, "district", a.district, used))
                used.add(pick(page, "year", year, used))
                used.add(pick(page, "month", month, used))
                click_view(page)
                if not drill_down(page, a.district):
                    print("  WARNING  didn't reach the road-level table; saving what is shown")
                done += save(page, a.out, stem) > 0
            except Exception as e:
                print(f"  FAILED   {e}")
                try:
                    save(page, a.out, stem + "_FAILED")
                except Exception:
                    pass
        print(f"\nDone: {done} of {len(parse_years(a.years))} years saved in {a.out}/")
        browser.close()


if __name__ == "__main__":
    main()
