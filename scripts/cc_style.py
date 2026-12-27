"""CC 字幕樣式(顏色、位置、粗斜體):解析 YouTube srv3,再依時間套回字幕。"""
import json, os, re
import xml.etree.ElementTree as ET


def _pen(a):
    """srv3 的 pen -> 播放器用的樣式;白字這種預設值不記"""
    st = {}
    c = (a.get("fc") or "").lower()
    if re.fullmatch(r"#[0-9a-f]{6}", c) and c not in ("#ffffff", "#fefefe"):
        st["c"] = c
    o = (a.get("ec") or "").lower()
    if a.get("et") and re.fullmatch(r"#[0-9a-f]{6}", o):
        st["o"] = o
    for k in ("b", "i"):
        if a.get(k) == "1":
            st[k] = 1
    return st


def convert(path, vid):
    """-> [(開始秒, 結束秒, 文字)];樣式另外存到 parts/<vid>/style.json"""
    root = ET.parse(path).getroot()
    pens = {e.get("id"): _pen(e.attrib) for e in root.iter("pen")}
    wps = {e.get("id"): e.attrib for e in root.iter("wp")}
    rows, styles = [], []
    for p in root.iter("p"):
        text = " ".join("".join(p.itertext()).replace("\u200b", "").split())
        if not text:
            continue
        s = int(p.get("t", 0)) / 1000
        e = s + int(p.get("d", 0)) / 1000
        st = dict(pens.get(p.get("p"), {}))
        segs = [x for x in p.findall("s") if (x.text or "").replace("\u200b", "").strip()]
        if segs:   # 一句多色時,取字數最多的那段
            st.update(pens.get(max(segs, key=lambda x: len(x.text)).get("p"), {}))
        w = wps.get(p.get("wp"))
        if w and "ah" in w and "av" in w:
            st.update(x=int(w["ah"]), y=int(w["av"]), ap=int(w.get("ap", 7)))
        rows.append((s, e, text))
        if st:
            styles.append([s, e, st])
    folder = f"parts/{vid}"
    os.makedirs(folder, exist_ok=True)
    with open(f"{folder}/style.json", "w", encoding="utf-8") as f:
        json.dump(styles, f)
    return rows


def attach(cues, folder):
    """每句字幕找時間重疊最多的 CC 樣式(至少蓋住這句的一半)"""
    try:
        with open(f"{folder}/style.json", encoding="utf-8") as f:
            styles = json.load(f)
    except FileNotFoundError:
        return
    for c in cues:
        best, score = None, (c["e"] - c["s"]) * 0.5
        for s, e, st in styles:
            n = min(e, c["e"]) - max(s, c["s"])
            if n > score:
                best, score = st, n
        if best:
            c["st"] = best
