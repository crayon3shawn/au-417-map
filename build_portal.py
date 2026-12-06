#!/usr/bin/env python3
"""建入口頁：全澳郵區查詢 + 各州地圖導覽。

入口頁不放郵區多邊形，只放郵區號碼對應的身分與州界輪廓，所以很輕。
各州地圖的網址由 build.site_links() 決定：預設相對路徑（GitHub Pages），
TARGET=artifact 時用 data/artifacts.json 的絕對網址。

用法： python3 build_portal.py
輸出： dist/index.html
"""
import sys, json, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lib import expand, load, STATES
from build import (REPO_URL, LABELS, VISA, AREA_BITS, REBUILD_MASK, DEFAULT_INDUSTRY, STATE_ORDER, tokens_css,
                   national_flags, national_names, write_search_index, TARGET, theme_js, lamp_js, url_js, foot_js,
                   verdict_js, work_mask, site_links, robots_meta, CHANNEL, SITE_URL)

ROOT = pathlib.Path(__file__).resolve().parent

# 州名在概觀圖上的標註位置（經度, 緯度）。用重心會讓 ACT 疊在 NSW 上、
# VIC 和 NSW 擠在一起，所以手動指定。ACT 太小，不在圖上標，卡片列表有。
LABEL_POS = {
    "qld": (144.3, -22.2), "nsw": (146.3, -32.2), "vic": (144.2, -36.9),
    "sa": (135.0, -29.8), "wa": (120.5, -25.5), "tas": (146.7, -42.1),
    "nt": (133.4, -20.0),
}


FEW = 5   # 一般工地只有這麼少郵區算的話，直接把它們點名出來


def part(name):
    """樣板拆成結構／樣式／程式三個檔，建置時再合成單一自包含 HTML。
    產出完全一樣，拆的是原始碼不是成品。"""
    return (ROOT / "src" / name).read_text(encoding="utf-8")




def area_coverage(pcdata, real):
    """五張地區表各自涵蓋多少個實際存在的郵區，用來說明它們的大小差距。"""
    out = {}
    for area in ("remote", "northern", "regional", "bushfire", "disaster"):
        s = set()
        for st in STATES:
            s |= expand(pcdata["areas"][VISA].get(area, {}).get(st), st)
        out[area] = len(s & real)
    # 觀光餐旅看的是 remote 與 northern 的聯集。兩張表有重疊，不能相加。
    tour = set()
    for area in ("remote", "northern"):
        for st in STATES:
            tour |= expand(pcdata["areas"][VISA].get(area, {}).get(st), st)
    out["_tourism"] = len(tour & real)
    out["_total"] = len(real)
    return out


def summarise(state, s, work_pcs):
    """給沒有地圖的行政區一句準確的說明，取代含糊的「尚無地圖」。"""
    if s["rebuild"] == 0 and s["none"] == 0 and s["work"] > 0:
        return (f"整個州都在 Regional Australia 名單上，"
                f"一般建築工地在哪裡工作都算，所以不需要地圖。共 {s['work']} 個郵區。")
    if s["work"] == 0:
        return ("一般建築工地在這裡都不算——Regional Australia 名單上沒有這個行政區。"
                "但全境都被宣告為災區，災後重建工作在哪裡都算。")
    if s["work"] <= FEW:
        named = "、".join(f"{pc} {name}" for pc, name in work_pcs)
        return (f"一般建築工地只有 {named} 這個郵區算——Regional Australia 名單上沒有"
                f"這個行政區，是它落在鄰州的郵區區間裡。其餘 {s['rebuild'] + s['none']} 個郵區"
                f"全境都被宣告為災區，只有災後重建工作算。")
    return None


def build_about(payload):
    """說明頁。制度本身怎麼運作、官方認的範圍是什麼，全部集中在這一頁。

    為什麼獨立一頁而不是工具頁的一節：那些內容原本散在入口頁與州頁的下半部，
    而且是同一套東西寫了兩遍（州頁「三個重點」與入口頁三則說明講同一件事，
    連標題都一樣叫「災區是另一條路」）。更要緊的是它們**常駐**——1823 個
    「一般工作本來就算」的郵區（67%）的使用者查完答案，還要滾過八百字跟他
    無關的災害說明。實際量過：面板上的判定本身 98 字，兩頁的說明 2171 字。

    它跟入口頁共用同一份 payload：需要的只有 industries、area_coverage 與
    strings，那些本來就在裡面。地圖、郵區索引、輪廓它都用不到，但為了不讓
    兩邊的資料組法漂掉，寧可多帶一點也不要另外組一份。
    """
    html = (ROOT / "src" / "about.html").read_text(encoding="utf-8")
    for token, value in (("__ROBOTS__", robots_meta()),
                         ("__TOKENS__", tokens_css()),
                         ("__THEME__", theme_js()),
                         ("__URL__", url_js()),
                         ("__FOOT__", foot_js()),
                         ("__CSS__", part("about.css")),
                         ("__JS__", part("about.js").replace("// @ts-check\n", "", 1)),
                         ("__DATA__", json.dumps(payload, ensure_ascii=False,
                                                 separators=(",", ":")))):
        if token not in html:
            raise SystemExit(f"about.html 裡找不到注入點 {token}")
        html = html.replace(token, value)
    dest = ROOT / "dist" / "about.html"
    dest.write_text(html, encoding="utf-8")
    print(f"-> {dest.relative_to(ROOT)}  ({dest.stat().st_size/1e6:.2f} MB)")


def main():
    pcdata = load(ROOT / "data" / "postcodes.json")
    index  = load(ROOT / "data" / "portal-index.json")["postcodes"]
    out    = load(ROOT / "data" / "outline-au.json")["outlines"]
    # about 與 home 都不是「州」，不能混進 urls（它是 州key -> 網址 的對照）
    urls   = {n["label"].lower(): n["url"] for n in site_links()
              if not n.get("home") and not n.get("about")}
    inds   = load(ROOT / "data" / "industries.json")["industries"]
    default_mask = work_mask(inds[DEFAULT_INDUSTRY]["areas"][VISA])

    # 每個郵區在五張地區表裡的成員資格（跟州頁同一套位元）
    flags = {}
    for st in STATES:
        for area, bit in AREA_BITS.items():
            for pc in expand(pcdata["areas"][VISA].get(area, {}).get(st), st):
                flags[pc] = flags.get(pc, 0) | bit

    # 郵區索引：號碼 -> [州, 代表地名, 旗標]
    entries, stats = {}, collections.defaultdict(lambda: dict(work=0, rebuild=0, none=0))
    work_pcs = collections.defaultdict(list)     # 一般工地算的郵區，供少數例外時點名
    for pc, (st, name, others) in index.items():
        f = flags.get(int(pc), 0)
        # [州, 代表地名, 旗標, 其餘地名]——最後一個給搜尋用
        entries[pc] = [st, name, f, others]
        stats[st]["work" if f & default_mask else "rebuild" if f & REBUILD_MASK else "none"] += 1
        if f & default_mask:
            work_pcs[st].append((int(pc), name))

    states = []
    for st in ("qld", "nsw", "vic", "sa", "wa", "tas", "nt", "act"):
        s = stats[st]
        total = s["work"] + s["rebuild"] + s["none"]
        states.append({
            "key": st, "label": LABELS.get(st, STATES[st]["name"]), "abbr": st.upper(),
            "name": STATES[st]["name"], "url": urls.get(st),
            # mapped 與 url 是兩件事，不能互相代替：
            #   mapped －－ 這個專案有沒有替這個州做地圖（STATE_ORDER 決定，是專案的事實）
            #   url    －－ 這次建置手上有沒有它的網址（TARGET=artifact 只發部分頁面時會缺）
            # 頁面上凡是「宣稱某州沒有地圖」的地方一律看 mapped。用 url 判斷的話，
            # 局部的 Artifact 預覽會對 NSW 講出「還沒做地圖」這種假話。
            "mapped": st in STATE_ORDER,
            "total": total, "label_at": LABEL_POS.get(st),
            # 全境都在 regional 名單上（官網原文就是 All postcodes are eligible）。
            # 這種州不必做地圖——整張圖只會是一片綠。
            "all_work": s["rebuild"] == 0 and s["none"] == 0 and s["work"] > 0,
            "summary": summarise(st, s, sorted(work_pcs[st])),
            **s,
        })

    # 產業對應表直接從 industries.json 生成，頁面不寫死——對應改了頁面會跟著變
    ind = {"industries": inds}
    industries = []
    for key, v in ind["industries"].items():
        areas = v["areas"][VISA]
        # 送 key 不送標籤：其中兩張表的名字要跟著介面語言變，前端才有得選。
        industries.append({"label": v["label"], "label_en": v.get("label_en", v["en"]),
                           "en": v["en"], "scope": v.get("scope", ""),
                           "scope_en": v.get("scope_en", ""),
                           "areas": None if areas is None else list(areas)})

    # 行政區對照表。職缺廣告用的是「Central Coast」「Moreton Bay」這種行政區
    # 名，郵政資料裡沒有，所以另外從 ABS 的 LGA 圖層算出來（見 fetch/regions.py）。
    # 只留至少有一個郵區在索引裡的行政區，並且把索引裡沒有的郵區濾掉——
    # 那些是信箱型或不可投遞的號碼，列出來只會讓人點了說「查不到」。
    regions = []
    rpath = ROOT / "data" / "regions.json"
    if rpath.exists():
        for name, v in load(rpath)["regions"].items():
            pcs = [pc for pc in v["postcodes"] if str(pc) in index]
            if pcs:
                regions.append([name, v["state"], pcs])

    payload = {
        "industries": industries,
        "regions": regions,
        "industry_masks": [
            # areas 是給前端組「請參考官方 ○○」那句用的。兩頁的連結文字要一樣，
            # 同一個動作在流程裡不該有兩個講法。
            {"key": key, "label": v["label"], "label_en": v.get("label_en", v["en"]),
             "scope": v.get("scope", ""), "scope_en": v.get("scope_en", ""),
             "areas": list(v["areas"][VISA]),
             "mask": work_mask(v["areas"][VISA])}
            for key, v in inds.items() if v["areas"][VISA]
        ],
        "industry": DEFAULT_INDUSTRY,
        "area_coverage": area_coverage(pcdata, {int(p) for p in index}),
        "meta": {
            "source_url": pcdata["sources"][VISA]["url"],
            "home_url": next((n["url"] for n in site_links() if n.get("home")), "index.html"),
            "repo_url": REPO_URL,
            "about_url": next((n["url"] for n in site_links() if n.get("about")), None),
            "channel": CHANNEL,
            "site_url": SITE_URL,
            "visa": VISA,
            "page_date": pcdata["sources"][VISA]["page_last_updated"],
            "built_at": pcdata["fetched_at"][:10],
            "strings": load(ROOT / "data" / "strings.json")["s"],
            "nat": national_flags(),
            "index_url": write_search_index(),
            "index_inline": national_names() if TARGET == "artifact" else None,
            "n_postcodes": len(entries),
            "n_maps": sum(1 for s in states if s["url"]),
        },
        "states": states,
        "outlines": out,
    }

    html = (ROOT / "src" / "portal.html").read_text(encoding="utf-8")
    for token, value in (("__ROBOTS__", robots_meta()),
                         ("__TOKENS__", tokens_css()),
                         ("__THEME__", theme_js()),
                         ("__URL__", url_js()),
                         ("__FOOT__", foot_js()),
                         ("__VERDICT__", verdict_js()),
                         ("__LAMP__", lamp_js()),
                         ("__CSS__", part("portal.css")),
                         ("__JS__", part("portal.js").replace("// @ts-check\n", "", 1)),
                         ("__DATA__", json.dumps(payload, ensure_ascii=False, separators=(",", ":")))):
        if token not in html:
            raise SystemExit(f"樣板裡找不到注入點 {token}")
        html = html.replace(token, value)

    dest = ROOT / "dist" / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")

    build_about(payload)
    have = ", ".join(s["label"] for s in states if s["url"])
    print(f"可查郵區 {len(entries)} 個 · 已有地圖的州：{have}")
    for s in states:
        print(f"  {s['label']:6s} 一般工地 {s['work']:4d} · 只有重建 {s['rebuild']:4d} · 不算 {s['none']:4d}"
              + ("" if s["url"] else "   （尚無地圖）"))
    print(f"-> {dest.relative_to(ROOT)}  ({dest.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
