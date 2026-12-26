# au-417-map — Australia 417 Specified Work Map

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Live Demo](https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-blue.svg)](https://crayon3shawn.github.io/au-417-map/) [![Tests: 125 passing](https://img.shields.io/badge/Tests-125%20passing-brightgreen.svg)](#%E4%B8%AD%E6%96%87%E5%BF%AB%E9%80%9F%E8%AA%AA%E6%98%8E)

**English** · [繁體中文（完整設計文件）](README.zh-TW.md)

An interactive map that answers one question for Working Holiday Makers in Australia:
**"Does work at this postcode count toward my 2nd or 3rd year 417 visa?"**

Live site (GitHub Pages, deployed from `main`): https://crayon3shawn.github.io/au-417-map/

## The problem

To get a second or third Working Holiday (subclass 417) visa, you need to complete
*specified work* in an eligible area. Home Affairs publishes which areas count as
**plain lists of postcode ranges**, split across five separate tables (Regional Australia,
Remote and Very Remote, Northern Australia, bushfire-declared areas and
natural-disaster-declared areas). Which table applies also depends on your industry.

In practice, people know the town they've been offered a job in, not its postcode, and
they can't picture a list like `4383–4384, 4387–4388, …` on a map. Getting it wrong
means months of work that don't count. This project turns those official lists into a
map you can search.

## What it does

- **Search by town or postcode.** Type `Cairns` or `4870` and get a verdict, with all
  three paths (regular work, bushfire recovery, disaster recovery) and their start dates.
- **Industry-aware.** Pick construction, agriculture, mining, fishing, forestry or
  tourism & hospitality. The map switches to the official table that applies, so you
  don't need to know the difference between "Regional" and "Remote" yourself.
- **One question per view.** Each view shows two colours: on the list or not. Separate
  views cover the regular, bushfire and natural-disaster tables.
- **State maps for QLD, NSW, VIC and WA**, plus a national portal with search across
  states. The search index is shared between pages.
- **Built for phones.** Pinch-zoom and pan are implemented by hand, with no map library.
- **417 only, on purpose.** The 462 visa uses the same postcode lists but different
  industry rules (no mining; fishing and forestry only in Northern Australia), so the
  site says plainly that it doesn't apply to 462.

## Data sources

| Data | Source | License |
|---|---|---|
| Specified-work postcode lists | [Home Affairs — Specified work (417)](https://immi.homeaffairs.gov.au/visas/getting-a-visa/visa-listing/work-holiday-417/specified-work) | Home Affairs copyright terms |
| Postal Area boundaries (ASGS 2021 POA) | [ABS](https://geo.abs.gov.au/arcgis/rest/services/ASGS2021/POA/MapServer) | CC BY 4.0 |
| State outlines (ASGS 2021 STE) | [ABS](https://geo.abs.gov.au/arcgis/rest/services/ASGS2021/STE/MapServer) | CC BY 4.0 |
| Locality names and coordinates | [matthewproctor/australianpostcodes](https://github.com/matthewproctor/australianpostcodes) | No license declared (see the zh-TW doc) |

Data is fetched once and frozen into `data/`. Builds read only `data/`, so whenever Home
Affairs changes a list, the update shows up in `git diff data/` before it reaches the site.

> ABS Postal Areas approximate Australia Post postcodes; they are not the legal
> boundaries. This is not a government website. Always check the official Home Affairs
> page before you apply.

## Tech stack

- **Python 3.11, standard library only.** Covers fetching, normalising and building.
- **Vanilla JS + CSS**, with SVG rendering and no framework or map library. Each page is
  built into one self-contained HTML file.
- **Tests:** `unittest`, plus Node smoke tests that run the generated page scripts.
- **CI/CD:** GitHub Actions builds, tests and deploys to GitHub Pages when you push to `main`.

## Local setup

Requirements: Python 3.11+. Node is optional but needed for the smoke tests.

```bash
git clone https://github.com/crayon3shawn/au-417-map.git
cd au-417-map
make all      # build all state pages + portal into dist/ (offline)
make test     # run the test suite (offline)
make serve    # build and preview at http://127.0.0.1:8731/index.html
make update   # re-fetch official data into data/ (needs network), then review git diff data/
```

## 中文快速說明

澳洲打工度假簽證 **417** 二簽／三簽「指定工作」合格郵遞區號的互動地圖。資料來自 Home Affairs
官方郵區表與 ABS 郵區邊界，可用地名或郵區查詢，並依產業切換對應的官方表。**不適用 462。**

```bash
make all                  # 建全部州頁 + 入口頁
make test                 # 125 項，不連網
make serve                # http://127.0.0.1:8731/index.html
```

完整的設計取捨、資料流程與授權說明見 [README.zh-TW.md](README.zh-TW.md)。

## Attribution

Contains data from the Australian Bureau of Statistics (ABS) under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): ASGS 2021 Postal Areas (POA)
and State and Territory (STE).

## License

The source code in this repository is licensed under the [MIT License](LICENSE).

The data is not covered by the MIT License and remains under its upstream terms:
boundary data from the Australian Bureau of Statistics (ABS), ASGS 2021 Postal
Areas (POA) and State and Territory (STE), is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Other upstream data
keeps its own terms, as listed under [Data sources](#data-sources).
