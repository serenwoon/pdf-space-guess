# -*- coding: utf-8 -*-
"""PDF 가 든 폴더를 받아, 공백을 넣을지 말지가 간격으로 설명되는지 본다.

    python -m src.cli <폴더> [--json 파일]

판정하지 않는다. 어디에 공백이 있어야 옳은지도 정하지 않는다. 같은 넓이가
두 답을 낸 자리를 셀 뿐이다.
"""
import argparse
import io
import json
import sys
import unicodedata
from pathlib import Path

from .detect import report, summarize
from .gaps import gaps_of, text_key

for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")


def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in str(s))


def pad(s, w):
    return " " * max(0, w - width(s)) + str(s)


def scan(folder):
    rows, failed, empty = [], [], []
    for pdf in sorted(Path(folder).glob("*.pdf")):
        try:
            gaps = gaps_of(pdf)
            key = text_key(pdf)
        except Exception as exc:          # noqa: BLE001 - 못 읽은 이유는 여기서 안 가른다
            failed.append((pdf.name, type(exc).__name__))
            continue
        r = report(gaps)
        if r is None:
            empty.append(pdf.name)        # 텍스트 층이 없는 PDF. 스캔본이면 여기 온다
            continue
        r["파일"] = pdf.stem
        r["텍스트키"] = key
        rows.append(r)
    return rows, failed, empty


def dedupe(rows):
    """텍스트가 같은 파일을 한 건으로 접는다. 접은 묶음도 같이 돌려준다.

    수를 부풀리지 않으려는 것이다. 파일 수를 그대로 발표하면, 같은 문서의
    재저장본이 섞여 있을 때 그 문서가 여러 번 세어진다.
    """
    seen, kept, groups = {}, [], {}
    for r in rows:
        k = r.get("텍스트키")
        if k in seen:
            groups.setdefault(seen[k], []).append(r["파일"])
            continue
        seen[k] = r["파일"]
        kept.append(r)
    return kept, {k: v for k, v in groups.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="PDF 에서 공백을 넣을지 말지가 글자 사이 간격으로 설명되는지 본다")
    ap.add_argument("folder", help="PDF 가 든 폴더")
    ap.add_argument("--json", dest="out", help="문서별 판정을 이 경로에 JSON 으로 쓴다")
    args = ap.parse_args(argv)

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"폴더가 없다: {folder}")
        return 2

    raw, failed, empty = scan(folder)
    rows, dup_groups = dedupe(raw)
    head = f"PDF {len(raw)}건"
    if dup_groups:
        folded = sum(len(v) for v in dup_groups.values())
        head += f" · 텍스트가 같아 접은 사본 {folded}건 → 고유 {len(rows)}건"
    if empty:
        head += f" · 텍스트 층 없음 {len(empty)}건 {empty}"
    if failed:
        head += f" · 못 읽음 {len(failed)}건 {[f for f, _ in failed]}"
    print(head)

    if not rows:
        print()
        print(f"잰 것이 없다. {folder} 에 텍스트가 든 pdf 가 없다.")
        return 1

    if dup_groups:
        print()
        print("  같은 텍스트를 낸 파일 묶음 — 아래 표와 집계는 각 묶음을 한 건으로 센다")
        for first, rest in sorted(dup_groups.items()):
            print(f"    {first} ← {', '.join(rest)}")

    s = summarize(rows)
    print()
    print(f"공백을 받은 자리와 못 받은 자리가 둘 다 있는 문서   {s['두무리가다있는문서']:>4}건")
    print(f"  그중 두 무리의 간격이 겹치는 문서                 {s['경계가없는문서']:>4}건")
    print(f"  그중 글꼴을 고정해도 겹치는 문서                  {s['글꼴고정해도갈리는문서']:>4}건")
    print()
    print(f"겹친 자리                                          {s['경계없는자리합']:>7,}개")
    print(f"  글꼴을 고정해도 뒤집힌 자리                       {s['글꼴고정뒤집힘합']:>7,}개")
    print(f"두 무리 사이 골짜기                                 {s['골짜기합']:>7,}개")
    print()
    print("  「겹친다」는 것은, 공백을 못 받은 간격이 공백을 받은 간격만큼 넓다는 뜻이다.")
    print("  넓이 하나로는 답이 안 갈린다 -- 그 문서 안에 경계가 없다.")
    print("  골짜기가 얇으면 간격이 두 무리로 갈려 있다는 뜻이고, 두꺼우면 자간이 고르게")
    print("  퍼진 조판이라 애초에 낱말 사이를 못 가른다. 어느 쪽인지는 이 표가 안 정한다.")
    print()

    kinds = s.get("종류별") or {}
    if kinds:
        print("0.25em 이상 벌어진 자리를 글꼴 종류로 갈라 보면")
        cols = ["종류", "공백 없음", "문서가 그림", "추출기가 지음", "없음 비율"]
        print("  " + "".join(pad(c, 15) for c in cols))
        for kind, v in sorted(kinds.items(), key=lambda kv: -kv[1]["침묵"]):
            tot = v["침묵"] + v["진짜"] + v["짐작"]
            share = f"{v['침묵'] / tot * 100:.1f}%" if tot else "-"
            print("  " + "".join(pad(c, 15) for c in
                                 [kind, f"{v['침묵']:,}", f"{v['진짜']:,}", f"{v['짐작']:,}", share]))
        print()
        print("  「문서가 그림」은 공백 글리프가 실제로 그려진 자리이고,")
        print("  「추출기가 지음」은 아무것도 안 그려졌는데 추출기가 넣은 자리다.")
        print("  「0.25em 이상」은 고른 값이다. 이 값이 이 표에 들어가 있다.")
        print()

    over = sorted((r for r in rows if r.get("겹침") and r["겹침"]["경계없음"] > 0),
                  key=lambda r: -r["겹침"]["경계없음"])
    if over:
        cols = ["파일", "글자쌍", "겹친자리", "글꼴고정", "가장좁은발화", "가장넓은침묵"]
        print("  " + "".join(pad(c, 14) for c in cols))
        for r in over[:20]:
            ov = r["겹침"]
            print("  " + "".join(pad(c, 14) for c in [
                r["파일"], f"{r['글자쌍']:,}", f"{ov['경계없음']:,}",
                f"{r.get('글꼴고정', {}).get('같은글꼴뒤집힘', 0):,}",
                f"{ov['가장좁은발화']:.3f}em", f"{ov['가장넓은침묵']:.3f}em",
            ]))
        if len(over) > 20:
            print(f"  … 그리고 {len(over) - 20}건 더 (전부 보려면 --json)")
        print()
        worst = max(over, key=lambda r: r.get("글꼴고정", {}).get("같은글꼴뒤집힘", 0))
        hit = worst.get("글꼴고정", {}).get("가장센것")
        if hit:
            print(f"  같은 글꼴 안에서 뒤집힌 자리 — {worst['파일']} · 글꼴 {hit['글꼴']}")
            print(f"    공백 없음  {hit['공백없음']['앞뒤']!r}  간격 {hit['공백없음']['간격em']}em")
            print(f"    공백 있음  {hit['공백있음']['앞뒤']!r}  간격 {hit['공백있음']['간격em']}em")
            print(f"    이 글꼴이 공백을 준 가장 좁은 간격  {hit['그글꼴의최저발화']}em")
            print(f"    → 더 넓은데 공백을 못 받았다. 글꼴이 같으니 글꼴 탓이 아니다.")
            print()

    if args.out:
        with io.open(args.out, "w", encoding="utf-8") as fh:
            json.dump({"요약": s, "문서": rows, "접은사본": dup_groups,
                       "못읽음": failed, "텍스트없음": empty},
                      fh, ensure_ascii=False, indent=1)
        print(f"문서별 판정을 {args.out} 에 썼다.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
