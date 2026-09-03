# -*- coding: utf-8 -*-
"""Type 3 글꼴이 든 표본 PDF 를 손으로 짠다.

왜 손으로 짜나. PyMuPDF 로는 Type 3 글꼴을 만들 수 없는데, 이 저장소가 재는
침묵의 열에 아홉이 거기서 나오기 때문이다. 표본이 그 현상을 못 만들면 이
저장소는 실물 코퍼스를 가진 사람에게만 뜻이 있는 것이 된다.

Type 3 는 글꼴 파일을 붙이는 것이 아니라 **글자마다 그리는 방법을 PDF 연산자로
적어 두는** 글꼴이다. 그래서 글꼴 파일 없이 자족적으로 만들 수 있고, 남의
기기에서도 똑같이 재현된다. 여기서 'ㅁ' 은 그냥 네모 상자를 그린다 -- 무슨
글자인지는 이 표본의 관심사가 아니다.

두 줄을 그린다.

    줄 1   진짜 공백 글리프(폭 0.25em, 아무것도 안 그림)를 사이에 넣는다
    줄 2   글리프 없이 붓만 0.50em 옮긴다

둘 다 눈으로는 띄어 보인다. 그런데 추출하면 줄 1 에만 공백이 나온다.
**좁은 쪽이 공백을 받고 넓은 쪽이 못 받는다.** 그것이 이 표본이 보이려는 것이다.
"""
import io

BOX_WIDTH = 1000      # 'ㅁ' 의 폭. 1.0em
SPACE_WIDTH = 250     # 공백 글리프의 폭. 0.25em
JUMP_EM = 0.50        # 붓만 옮기는 간격. 0.50em
SIZE = 12.0

# 글자를 그리는 방법. d1 은 「이 글자의 폭은 이만큼」을 먼저 알리는 연산자다.
_BOX_PROC = b"%d 0 0 0 900 900 d1\n50 50 800 800 re f" % BOX_WIDTH
_SPACE_PROC = b"%d 0 0 0 0 0 d1\n" % SPACE_WIDTH   # 폭만 있고 아무것도 안 그린다

# 코드 -> 유니코드. 상자는 U+25A1(□), 공백 글리프는 U+0020 로 읽히게 한다.
_TOUNICODE = (
    b"/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n"
    b"1 begincodespacerange <00><ff> endcodespacerange\n"
    b"2 beginbfchar <61><25A1> <73><0020> endbfchar\n"
    b"endcmap CMapName currentdict /CMap defineresource pop end end"
)


def _obj_bytes(out, index, body):
    out.write(b"%d 0 obj" % index)
    if isinstance(body, tuple):
        head, data = body
        out.write(head.replace(b"@LEN@", b"%d" % len(data)))
        out.write(b"stream\n" + data + b"\nendstream")
    else:
        out.write(body)
    out.write(b"endobj\n")


def _write_pdf(objects, path):
    """번호 순서대로 넣고 xref 를 붙인다. 최소한만 쓴다."""
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        _obj_bytes(out, i, body)
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n"
              % (len(objects) + 1, xref))
    with open(path, "wb") as fh:
        fh.write(out.getvalue())
    return path


def _widths():
    """FirstChar 97('a') 부터 115('s') 까지의 폭 배열."""
    w = [0] * 19
    w[0] = BOX_WIDTH            # 97 'a' -> 상자
    w[18] = SPACE_WIDTH         # 115 's' -> 공백 글리프
    return b"[" + b" ".join(b"%d" % x for x in w) + b"]"


def _content():
    box_em = BOX_WIDTH / 1000.0
    # 줄 2 의 두 번째 조각이 시작할 x. 상자 둘 + 붓 이동.
    second = 50.0 + (box_em * 2 + JUMP_EM) * SIZE
    return (
        # 줄 1 -- 사이에 진짜 공백 글리프를 넣는다 (좁다: 0.25em)
        "BT /F1 {sz} Tf 50 150 Td (aasaa) Tj ET "
        # 줄 2 -- 글리프 없이 붓만 옮긴다 (넓다: 0.50em)
        "BT /F1 {sz} Tf 50 100 Td (aa) Tj ET "
        "BT /F1 {sz} Tf {x:.2f} 100 Td (aa) Tj ET"
    ).format(sz=SIZE, x=second)


def make_inversion(path):
    """좁은 쪽이 공백을 받고 넓은 쪽이 못 받는 표본."""
    font = (
        b"<</Type/Font/Subtype/Type3/FontBBox[0 0 1000 900]"
        b"/FontMatrix[0.001 0 0 0.001 0 0]"
        b"/CharProcs<</box 6 0 R/blank 7 0 R>>"
        b"/Encoding<</Type/Encoding/Differences[97/box 115/blank]>>"
        b"/FirstChar 97/LastChar 115/Widths" + _widths() +
        b"/ToUnicode 8 0 R>>"
    )
    objects = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 200]"
        b"/Resources<</Font<</F1 4 0 R>>>>/Contents 5 0 R>>",
        font,
        (b"<</Length @LEN@>>", _content().encode("latin-1")),
        (b"<</Length @LEN@>>", _BOX_PROC),
        (b"<</Length @LEN@>>", _SPACE_PROC),
        (b"<</Length @LEN@>>", _TOUNICODE),
    ]
    return _write_pdf(objects, path)
