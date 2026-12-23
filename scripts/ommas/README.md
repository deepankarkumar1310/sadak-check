# OMMAS downloader

OMMAS only answers Indian networks, so this runs on your own computer.

## One-time setup

```bash
pip install playwright pandas lxml
playwright install chromium
```

## Download a district

From the repo folder:

```bash
python scripts/ommas/download_layerwise.py --state Bihar --district Begusarai --years 2017-2025 --month December
```

1. A Chrome window opens on OMMAS. Click through to **Layer Wise Length – Inprogress Road (Workwise)**,
   but don't pick anything in the dropdowns.
2. Press **Enter** in the terminal.
3. Watch: for each year it picks the dropdowns, presses View, clicks the district to reach the road rows
   and saves `data/ommas/raw/begusarai_<year>_dec.csv` (plus the page HTML).

Add `--scheme "PMGSY-I"` to pick a scheme (type it as the dropdown shows it).

## If it gets stuck

Run it with `--inspect`, open the report, then follow the prompts and view one year by hand. That
records the page's dropdowns (`inspect.json`) and the requests the page makes (`network_log.jsonl`),
which is enough to fix the script. The network log can also show the report's data URL, which would
let a later version skip the browser entirely and download whole states.

`data/ommas/raw/` is not committed; copy the CSVs you want to keep into `data/ommas/`.
