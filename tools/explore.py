"""Part 1 — khám phá corpus (file nháp, không nộp).

    python -m tools.explore
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations
from statistics import median

from kb.compile_wiki import shingles
from kb.crawl import load_pages

pages = load_pages()
by_slug = {p["slug"]: p for p in pages}

# ---------------------------------------------------------------- A. số trang theo section
print("== A. Số trang theo section")
sections = Counter(p["section"] for p in pages)
print(f"| {'Section':<16} | Số trang |")
print(f"|{'-' * 18}|----------|")
for name, n in sections.most_common():
    print(f"| {name:<16} | {n:>8} |")
total = sum(sections.values())
print(f"| {'TỔNG':<16} | {total:>8} |", "OK" if total == 110 else f"(!! khác 110)")

# ---------------------------------------------------------------- B. độ dài
print("\n== B. Độ dài trang (số ký tự markdown)")
by_len = sorted(pages, key=lambda p: len(p["markdown"]))
print("3 dài nhất:")
for p in by_len[-3:][::-1]:
    print(f"  {len(p['markdown']):>7}  {p['slug']}  [{p['section']}]")
print("3 ngắn nhất:")
for p in by_len[:3]:
    print(f"  {len(p['markdown']):>7}  {p['slug']}  [{p['section']}]")
lens = [len(p["markdown"]) for p in by_len]
print(f"median {median(lens):g} · tổng {sum(lens)} ký tự")

# ---------------------------------------------------------------- C. symbol phổ biến
print("\n== C. Top 15 symbol (số trang chứa symbol)")
sym_pages = Counter(s for p in pages for s in set(p["symbols"]))
for s, n in sym_pages.most_common(15):
    print(f"  {n:>3}  {s}")
print(f"tổng số symbol khác nhau: {len(sym_pages)}")

# ---------------------------------------------------------------- D. gần trùng
THRESHOLD = 0.5
print(f"\n== D. Cặp trang gần trùng (Jaccard shingle 5 từ >= {THRESHOLD})")
sh = {p["slug"]: shingles(p["markdown"]) for p in pages}
pairs = []
for a, b in combinations(sorted(sh), 2):
    A, B = sh[a], sh[b]
    if not A or not B:
        continue
    jac = len(A & B) / len(A | B)
    if jac >= THRESHOLD:
        pairs.append((jac, a, b))
pairs.sort(reverse=True)
cross = [x for x in pairs if by_slug[x[1]]["section"] != by_slug[x[2]]["section"]]
same = [x for x in pairs if by_slug[x[1]]["section"] == by_slug[x[2]]["section"]]
print(f"tổng {len(pairs)} cặp · khác section {len(cross)} · cùng section {len(same)}")
for label, group in (("khác section", cross), ("cùng section", same)):
    print(f"-- {label} ({len(group)} cặp):")
    for jac, a, b in group:
        print(f"  {jac:.2f}  {a}  <->  {b}")
section_pairs = Counter((by_slug[a]["section"], by_slug[b]["section"]) for _, a, b in cross)
print("cặp khác section theo (section, section):", dict(section_pairs))

# ---------------------------------------------------------------- E. thêm
print("\n== E. Thêm")
no_sym = [p["slug"] for p in pages if not p["symbols"]]
no_link = [p["slug"] for p in pages if not p["links"]]
print(f"trang không có symbol: {len(no_sym)}")
print(f"trang không có link:   {len(no_link)}")
print(f"không có cả hai:       {len(set(no_sym) & set(no_link))}")
