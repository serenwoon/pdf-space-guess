# -*- coding: utf-8 -*-
"""간격을 꺼내는 부분. span 안에서만 재는지, 공백을 어떻게 다루는지."""
import unittest

from src.gaps import Gap, _span_gaps


def span(chars, size=10.0, font="F"):
    """rawdict 의 span 모양을 흉내낸다. bbox 는 (x0, y0, x1, y1)."""
    out = []
    x = 0.0
    for c, w, gap in chars:
        x += gap
        out.append({"c": c, "bbox": (x, 0.0, x + w, size)})
        x += w
    return {"size": size, "font": font, "chars": out}


class SpanGaps(unittest.TestCase):
    def test_붙어있으면_간격이_0(self):
        g = list(_span_gaps(span([("가", 10, 0), ("나", 10, 0)]), 1))
        self.assertEqual(len(g), 1)
        self.assertAlmostEqual(g[0].gap_em, 0.0)
        self.assertFalse(g[0].has_space)

    def test_간격은_글자크기로_나눈다(self):
        g = list(_span_gaps(span([("가", 10, 0), ("나", 10, 5)], size=10.0), 1))
        self.assertAlmostEqual(g[0].gap_em, 0.5)

    def test_공백문자가_끼면_표시된다(self):
        g = list(_span_gaps(span([("가", 10, 0), (" ", 5, 0), ("나", 10, 0)]), 1))
        self.assertEqual(len(g), 1, "공백은 자리가 아니라 답이라 쌍을 하나만 낸다")
        self.assertTrue(g[0].has_space)
        self.assertEqual((g[0].before, g[0].after), ("가", "나"))

    def test_공백을_낀_쌍도_간격은_앞뒤_글자_사이로_잰다(self):
        # 공백 자리를 뺀 간격이 아니라, 넣은 자리와 안 넣은 자리를 같은 자로 재려는 것
        g = list(_span_gaps(span([("가", 10, 0), (" ", 5, 0), ("나", 10, 0)], size=10.0), 1))
        self.assertAlmostEqual(g[0].gap_em, 0.5)

    def test_줄이_바뀌면_건너뛴다(self):
        s = span([("가", 10, 0), ("나", 10, 0)], size=10.0)
        s["chars"][1]["bbox"] = (0.0, 20.0, 10.0, 30.0)   # 아래 줄로 내려감
        self.assertEqual(list(_span_gaps(s, 1)), [])

    def test_글자가_하나면_쌍이_없다(self):
        self.assertEqual(list(_span_gaps(span([("가", 10, 0)]), 1)), [])

    def test_크기가_0이면_안_잰다(self):
        self.assertEqual(list(_span_gaps(span([("가", 10, 0), ("나", 10, 5)], size=0.0), 1)), [])

    def test_쪽번호가_실린다(self):
        g = list(_span_gaps(span([("가", 10, 0), ("나", 10, 5)]), 7))
        self.assertEqual(g[0].page, 7)

    def test_as_dict_는_읽을_수_있는_열쇠를_쓴다(self):
        d = Gap("가", "나", 0.5, False, "F", 10.0, 1).as_dict()
        self.assertEqual(d["앞"], "가")
        self.assertEqual(d["간격em"], 0.5)


if __name__ == "__main__":
    unittest.main()
