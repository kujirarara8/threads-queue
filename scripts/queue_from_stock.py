"""発信/Threads_YYYY-MM-DD/ の在庫から、予約リスト queue/<出す日>.json を作る。

  python3 scripts/queue_from_stock.py <在庫フォルダ> [出す日 YYYY-MM-DD]

在庫フォルダの中身：
  本文10本_添付順.md … 見出しが「## 01｜タイトル」の形。見出しの下の本文だけを投稿する。
  画像12枚/          … Threads_YYYYMMDD_<投稿番号2桁>_<枚目2桁>.png（03・06・09に4枚ずつ）

出す日を省くと在庫フォルダの日付をそのまま使う。時刻は12:30から1時間おき（10本目21:30）。
画像は images/<出す日>/ に写して、queue からの相対パスで入れる。
作ったあとに publish.py --check と同じ検査（validate）を通す。
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

START_HOUR = 12
MINUTE = 30


def main(stock_dir, date=None):
    stock_dir = os.path.abspath(stock_dir)
    src_date = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(stock_dir)).group(1)
    date = date or src_date

    md_path = os.path.join(stock_dir, "本文10本_添付順.md")
    with open(md_path, encoding="utf-8") as f:
        md = f.read()

    # 「## 01｜タイトル」の見出しごとに、次の見出しまでを本文とする。
    # 「添付順：03_01.png → …」の行は制作メモなので、投稿する本文からは外す
    # （2026-12-20 に、この行がそのまま投稿されていたのを見つけて追加）。
    drop = re.compile(r"^\s*添付順\s*[:：]")
    bodies = {}
    for m in re.finditer(r"^## *(\d{1,2})[｜|│:：].*?\n(.*?)(?=^## *\d{1,2}[｜|│:：]|\Z)", md, re.M | re.S):
        lines = [l for l in m.group(2).splitlines() if not drop.match(l)]
        bodies[int(m.group(1))] = "\n".join(lines).strip()
    if len(bodies) != 10:
        raise SystemExit(f"本文が10本ではありません（{len(bodies)}本）: {md_path}")

    img_dir = os.path.join(stock_dir, "画像12枚")
    files = sorted(os.listdir(img_dir)) if os.path.isdir(img_dir) else []
    dest = os.path.join("images", date)
    os.makedirs(os.path.join(ROOT, dest), exist_ok=True)

    posts = []
    for n in sorted(bodies):
        imgs = []
        for fn in files:
            m = re.search(r"(\d{2})_(\d{2})\.(png|jpe?g)$", fn, re.I)
            if m and int(m.group(1)) == n:
                # 置き場でどの日のどの投稿か分かる名前に揃える（10/16分と同じ付け方）
                new = f"Threads_{date.replace('-', '')}_{m.group(1)}_{m.group(2)}.{m.group(3).lower()}"
                shutil.copy2(os.path.join(img_dir, fn), os.path.join(ROOT, dest, new))
                imgs.append(f"{dest}/{new}")
        posts.append({
            "id": f"{n:02d}",
            "time": f"{START_HOUR + n - 1:02d}:{MINUTE:02d}",
            "text": bodies[n],
            "images": sorted(imgs),
        })

    q = {"date": date, "posts": posts}
    out = os.path.join(ROOT, "queue", f"{date}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(q, f, ensure_ascii=False, indent=1)
        f.write("\n")

    from threads import validate
    problems = validate(q)
    n_img = sum(len(p["images"]) for p in posts)
    print(f"{out}（{len(posts)}本・画像{n_img}枚・{posts[0]['time']}〜{posts[-1]['time']}）")
    if src_date != date:
        print(f"  在庫 {src_date} の分を {date} に振り直しました")
    for p in problems:
        print("  -", p)
    if problems:
        raise SystemExit(1)
    print("  検査OK")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(*sys.argv[1:3])
