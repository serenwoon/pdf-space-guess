# -*- coding: utf-8 -*-
"""PDF 한 쪽에서 글자와 글자 사이의 가로 간격을 꺼낸다.

추출기는 공백 문자를 PDF 에서 그대로 읽는 것이 아니다. PDF 는 글자를 어디에
그릴지만 적어 두고, 낱말 사이를 띄울 때는 공백을 그리는 대신 그냥 붓을
옮긴다. 그래서 텍스트를 꺼내는 쪽이 「이만큼 벌어졌으니 여기는 공백이다」를
짐작해야 한다.

이 파일은 그 짐작의 재료 -- 글자 사이 간격 -- 를 그대로 꺼낸다. 짐작이
맞았는지는 여기서 안 따진다. detect.py 가 한다.

span 을 안 넘는 이유가 있다. span 경계의 큰 간격은 표 칸이나 단 사이라
낱말 사이가 아니다. 한 span 안에서만 재면 그것들이 안 섞인다.
"""
import fitz  # PyMuPDF


UNKNOWN_KIND = "모름"


class Gap(object):
    """한 span 안에서 이웃한 두 글자 사이."""

    __slots__ = ("before", "after", "gap_em", "has_space", "font", "kind", "size", "page")

    def __init__(self, before, after, gap_em, has_space, font, size, page, kind=UNKNOWN_KIND):
        self.before = before        # 앞 글자
        self.after = after          # 뒷 글자
        self.gap_em = gap_em        # 간격을 글자 크기로 나눈 값
        self.has_space = has_space  # 그 사이에 공백 문자가 나왔나
        self.font = font            # 글꼴 이름
        self.kind = kind            # 글꼴 종류 (Type3 · Type0 · TrueType …)
        self.size = size
        self.page = page

    def as_dict(self):
        return {
            "앞": self.before, "뒤": self.after, "간격em": round(self.gap_em, 4),
            "공백": self.has_space, "글꼴": self.font, "종류": self.kind,
            "크기": round(self.size, 2), "쪽": self.page,
        }


def font_kinds(page):
    """그 쪽에 쓰인 글꼴의 이름 -> 종류. rawdict 의 span 은 이름만 주고 종류를 안 준다.

    종류가 필요한 이유가 있다. 이 저장소가 재는 침묵의 열에 아홉이 Type 3
    글꼴에서 나오는데, rawdict 만 보면 그 사실이 안 보인다.
    """
    kinds = {}
    for item in page.get_fonts(full=True):
        # (xref, ext, type, basefont, name, encoding, ...)
        xref, typ, base, name = item[0], item[2], item[3], item[4]
        keys = [base, name]
        # 서브셋 글꼴은 BaseFont 에 "ABCDEF+" 접두사가 붙는데 rawdict 는 떼고 준다
        if base and "+" in base:
            keys.append(base.split("+", 1)[1])
        # BaseFont 가 비면 rawdict 가 "Type3 (4 0 R)" 처럼 지어낸다
        keys.append("%s (%d 0 R)" % (typ, xref))
        for key in keys:
            if key:
                kinds[key] = typ
    return kinds


def _span_gaps(span, page_no, kinds=None):
    """span 하나에서 이웃한 글자쌍의 간격을 낸다.

    공백 문자는 「자리」가 아니라 「답」이라, 공백을 사이에 낀 쌍은 has_space=True
    로 표시하고 간격은 공백 앞뒤 글자 사이로 잰다. 그래야 넣은 자리와 안 넣은
    자리를 같은 자로 견줄 수 있다.
    """
    size = span.get("size") or 0.0
    if size <= 0:
        return
    chars = span.get("chars") or []
    font = span.get("font") or "?"
    kind = (kinds or {}).get(font, UNKNOWN_KIND)

    prev = None
    space_between = False
    for ch in chars:
        c = ch.get("c", "")
        if not c:
            continue
        if c.isspace():
            if prev is not None:
                space_between = True
            continue
        if prev is not None:
            # 줄이 바뀐 것으로 보이면 낱말 사이가 아니다
            if abs(ch["bbox"][1] - prev["bbox"][1]) <= size * 0.5:
                yield Gap(
                    before=prev.get("c", ""), after=c,
                    gap_em=(ch["bbox"][0] - prev["bbox"][2]) / size,
                    has_space=space_between, font=font, size=size, page=page_no,
                    kind=kind,
                )
        prev = ch
        space_between = False


def gaps_of(pdf_path):
    """PDF 한 건의 모든 글자쌍 간격. 못 열면 예외를 그대로 올린다."""
    out = []
    doc = fitz.open(pdf_path)
    try:
        for page_no, page in enumerate(doc, start=1):
            kinds = font_kinds(page)
            data = page.get_text("rawdict")
            for block in data.get("blocks", []):
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        out.extend(_span_gaps(span, page_no, kinds))
    finally:
        doc.close()
    return out


def plain_text(pdf_path):
    """같은 PDF 를 평범하게 읽은 문자열. 간격이 말하는 것과 견주려고 쓴다."""
    doc = fitz.open(pdf_path)
    try:
        return "".join(page.get_text() for page in doc)
    finally:
        doc.close()


def text_key(pdf_path):
    """텍스트 내용의 해시. 파일이 달라도 텍스트가 같으면 같은 값이 나온다.

    폴더에 같은 문서의 사본이 섞여 있으면 건수가 조용히 부풀어 오른다. 파일
    해시로는 못 잡는다 -- 메타데이터만 다른 재저장본은 바이트가 다르기 때문이다.
    그래서 텍스트로 잡는다.
    """
    import hashlib
    return hashlib.sha256(plain_text(pdf_path).encode("utf-8", "replace")).hexdigest()
