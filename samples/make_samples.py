# -*- coding: utf-8 -*-
"""표본 PDF 를 만든다. 전부 지어낸 것이고 기관 이름도 사업 이름도 없다.

표본은 라틴 문자로 쓴다. 한글 글꼴은 기기마다 있고 없고가 달라서, 표본이
글꼴에 기대면 남의 기기에서 재현이 안 된다. 여기서 재는 것은 「추출기가 글자
사이 간격을 보고 공백을 짐작한다」는 것이고, 그 짐작은 언어와 무관하다.

🔴 표본이 보이는 것과 못 보이는 것을 갈라 둔다.

    threshold  추출기의 문턱이 어디에 있나. 좁으면 안 넣고 넓으면 넣는다
    tracking   더 넓어지면 낱말 한가운데를 가른다
    inversion  🔴 넓은데 안 넣고 좁은데 넣는다 -- 실물에서 나온 그 뒤집힘
    plain      대조군

inversion 만 Type 3 글꼴을 쓴다. 표준 글꼴로는 뒤집힘을 못 만드는데,
그 「못 만든다」가 실은 답이었다 -- 뒤집힘은 Type 3 글꼴에서만 난다.
만드는 방법은 samples/type3.py 에 있다.
"""
import argparse
from pathlib import Path

import fitz  # PyMuPDF

try:                                  # 패키지로 부를 때
    from .type3 import make_inversion
except ImportError:                   # python samples/make_samples.py 로 부를 때
    from type3 import make_inversion

FONT = "helv"
SIZE = 12.0
LEFT, RIGHT = "ALPHA", "BETA"

# 간격을 이만큼씩 벌려 가며 한 줄씩 그린다. 0.15em 언저리에서 답이 바뀐다.
GAPS = (0.00, 0.05, 0.10, 0.13, 0.15, 0.20, 0.30, 0.50)

# 등간격 배치. 0.71em 언저리에서 낱말이 갈라지기 시작한다.
TRACKS = (0.60, 0.65, 0.70, 0.75, 0.85, 0.95)


def _line(writer, font, y, build):
    build(writer, font, y)


def two_words(gap_em, page, y):
    """LEFT 와 RIGHT 를 gap_em 만큼 띄워 그린다. 공백 문자는 안 쓴다."""
    tw = fitz.TextWriter(page.rect)
    font = fitz.Font(FONT)
    x = 72.0
    for ch in LEFT:
        tw.append((x, y), ch, font=font, fontsize=SIZE)
        x += font.text_length(ch, SIZE)
    x += gap_em * SIZE
    for ch in RIGHT:
        tw.append((x, y), ch, font=font, fontsize=SIZE)
        x += font.text_length(ch, SIZE)
    tw.write_text(page)


def tracked(track_em, page, y, text="ALPHABET"):
    """글자를 등간격으로 흩어 놓는다. 자간을 늘린 조판을 흉내낸 것이다."""
    tw = fitz.TextWriter(page.rect)
    font = fitz.Font(FONT)
    x = 72.0
    for ch in text:
        tw.append((x, y), ch, font=font, fontsize=SIZE)
        x += track_em * SIZE
    tw.write_text(page)


def make_threshold(path):
    """간격을 키워 가며 같은 두 낱말을 여러 줄 그린다."""
    doc = fitz.open()
    page = doc.new_page()
    y = 80.0
    for g in GAPS:
        two_words(g, page, y)
        y += 28.0
    doc.save(path)
    doc.close()


def make_tracking(path):
    """자간을 키워 가며 같은 낱말을 여러 줄 그린다."""
    doc = fitz.open()
    page = doc.new_page()
    y = 80.0
    for t in TRACKS:
        tracked(t, page, y)
        y += 28.0
    doc.save(path)
    doc.close()


def make_plain(path):
    """대조군. 공백을 문자로 쓴다. 여기서는 짐작할 것이 없다."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 80), f"{LEFT} {RIGHT}", fontname=FONT, fontsize=SIZE)
    page.insert_text((72, 108), "ONE TWO THREE FOUR", fontname=FONT, fontsize=SIZE)
    doc.save(path)
    doc.close()


BUILDERS = {
    "threshold.pdf": make_threshold,
    "tracking.pdf": make_tracking,
    "inversion.pdf": make_inversion,
    "plain.pdf": make_plain,
}


def build_all(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for name, fn in BUILDERS.items():
        p = out / name
        fn(str(p))
        made.append(p)
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description="표본 PDF 를 만든다")
    ap.add_argument("--out", default="samples/generated", help="만들 곳")
    args = ap.parse_args(argv)
    for p in build_all(args.out):
        print(f"만듦: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
