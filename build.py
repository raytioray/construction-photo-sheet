#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""施工照片一覽 v1.0.1：把一個案子的施工照片，照日期排成一頁網頁（可以列印、可以傳給業主看）。

只用 Python 內建的東西，不用另外裝套件；不連網路；不刪、不改任何照片。
只讀「案件/<案名>/資料/」這一層的 照片_*.jpg / .jpeg / .png，不進 機密/、帳/ 或其他子資料夾。
只寫一個檔：一覽網頁（預設 案件/<案名>/成品/施工照片一覽_<案名>.html）。

用法：
  python3 build.py --case 案件/廚房翻修_林宅
  python3 build.py --case 案件/廚房翻修_林宅 --title "林宅廚房翻修 施工照片" --out 案件/廚房翻修_林宅/成品/林宅照片.html
  （Windows 找不到 python3 就用 py）
檔名規則：照片_<案子>_<拍什麼>_<月日四碼>.jpg，例：照片_林宅_拆除完成_1207.jpg
"""
import argparse, datetime, html, os, re, sys, urllib.parse

VERSION = "1.0.1"
PAT = re.compile(r"^照片_(?P<case>[^_]+)_(?P<what>.+)_(?P<md>\d{4})\.(?P<ext>jpe?g|png)$", re.I)
MAX_PHOTOS = 300


def find_photos(data_dir):
    ok, skipped = [], []
    for f in sorted(os.listdir(data_dir)):
        full = os.path.join(data_dir, f)
        if not os.path.isfile(full):
            continue  # 子資料夾（機密、帳…）一律不進去
        if not f.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        if not f.startswith(("照片_", "IMG_", "DSC", "PXL_")):
            continue  # LINE 截圖、收據這類不是施工照片，不放
        m = PAT.match(f)
        if not m:
            skipped.append(f)
            continue
        md = m.group("md")
        mm, dd = int(md[:2]), int(md[2:])
        try:
            datetime.date(2000, mm, dd)  # 2000 是閏年，0229 也算對
        except ValueError:
            skipped.append(f)
            continue
        ok.append({"file": f, "what": m.group("what"), "mm": mm, "dd": dd})
    return ok, skipped


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # 繁中 Windows 的終端機是 cp950，先換成 UTF-8 才印得出中文以外的符號
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="施工照片一覽：照日期排成一頁網頁")
    ap.add_argument("--case", required=True, help="案件資料夾，例：案件/廚房翻修_林宅")
    ap.add_argument("--out", help="輸出的網頁（預設 <案件>/成品/施工照片一覽_<案名>.html）")
    ap.add_argument("--title", help="網頁最上面的標題（預設：<案名> 施工照片）")
    a = ap.parse_args()

    case_dir = os.path.normpath(a.case)
    data_dir = os.path.join(case_dir, "資料")
    if not os.path.isdir(data_dir):
        sys.exit(f"找不到 {data_dir}。--case 要給案件資料夾（裡面有「資料」那一層），例：案件/廚房翻修_林宅")
    name = os.path.basename(case_dir)
    out = os.path.normpath(a.out or os.path.join(case_dir, "成品", f"施工照片一覽_{name}.html"))
    if {"機密", "帳"} & set(out.replace("\\", "/").split("/")):
        sys.exit("一覽網頁是給人看的，不要放進 機密/ 或 帳/。換一個輸出位置。")
    if not out.lower().endswith(".html"):
        sys.exit("輸出要是 .html 檔")

    photos, skipped = find_photos(data_dir)
    if len(photos) > MAX_PHOTOS:
        sys.exit(f"照片超過 {MAX_PHOTOS} 張（{len(photos)} 張），一頁放不下。先分段，或用 --case 指到比較小的資料夾。")
    if not photos:
        sys.exit(f"{data_dir} 裡沒有照規則命名的照片（照片_<案子>_<拍什麼>_<月日>.jpg）。" +
                 (f" 不合規則的有：{'、'.join(skipped[:10])}" if skipped else ""))

    # 照月日排；同一天照檔名排（跨年的案子 12 月會排在 1 月後面，見 README 不足的地方）
    photos.sort(key=lambda p: (p["mm"], p["dd"], p["file"]))

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    try:
        rel_base = os.path.relpath(data_dir, os.path.dirname(out) or ".")
    except ValueError:  # Windows 跨磁碟機時沒有相對路徑，改用完整路徑
        rel_base = os.path.abspath(data_dir)
    title = a.title or f"{name.split('_')[-1]} 施工照片"
    groups, cur = [], None
    for p in photos:
        key = f"{p['mm']}/{p['dd']}"
        if key != cur:
            groups.append((key, []))
            cur = key
        groups[-1][1].append(p)
    body = []
    for key, ps in groups:
        cells = "".join(
            f'<figure><img src="{html.escape(urllib.parse.quote(os.path.join(rel_base, p["file"]).replace(os.sep, "/"), safe="/:"))}" alt="{html.escape(p["what"])}" loading="lazy">'
            f'<figcaption>{html.escape(p["what"])}</figcaption></figure>' for p in ps)
        body.append(f'<section><h2>{key}</h2><div class="grid">{cells}</div></section>')
    page = f"""<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<style>body{{font-family:-apple-system,"PingFang TC","Microsoft JhengHei",sans-serif;margin:24px;color:#1a1c25}}h1{{font-size:26px;margin:0 0 4px}}p.n{{color:#5d5a52;margin:0 0 20px}}
h2{{font-size:20px;border-bottom:2px solid #1a1c25;padding-bottom:4px;margin:24px 0 10px}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px}}
figure{{margin:0;break-inside:avoid}}img{{width:100%;height:180px;object-fit:cover;border:1px solid #ddd;background:#eee}}figcaption{{font-size:15px;margin-top:4px}}
@media print{{body{{margin:10mm}}section{{break-inside:avoid}}}}</style></head><body>
<h1>{html.escape(title)}</h1><p class="n">共 {len(photos)} 張，照日期排。照片在 {html.escape(rel_base.replace(os.sep, "/"))}（這一頁只是看，不搬、不改照片）</p>
{''.join(body)}
</body></html>"""
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"施工照片一覽 v{VERSION}")
    print(f"已產生 {out}：{len(photos)} 張，{len(groups)} 天")
    for key, ps in groups:
        print(f"  {key}：" + "、".join(p["what"] for p in ps))
    if skipped:
        print(f"注意：檔名還沒照規則改、沒放進來的 {len(skipped)} 張：" + "、".join(skipped[:20]) + "（請 AI 先照 照片_<案子>_<拍什麼>_<月日>.jpg 改名）")
    print("子資料夾（機密、帳…）沒有讀。")


if __name__ == "__main__":
    main()
