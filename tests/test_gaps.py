# -*- coding: utf-8 -*-
"""간격을 꺼내는 부분. 줄 안에서 재는지, 공백의 출처를 가르는지."""
import unittest

from src.gaps import Gap, _line_gaps


def span(chars, size=10.0, font="F"):
    """rawdict 의 span 모양을 흉내낸다. chars 는 (글자, 폭, 앞 간격) 목록."""
    out = []
    x = 0.0
    for item in chars:
        c, w, gap = item[0], item[1], item[2]
        synthetic = item[3] if len(item) > 3 else False
        x += gap
        out.append({"c": c, "bbox": (x, 0.0, x + w, size), "synthetic": synthetic})
        x += w
    return {"size": size, "font": font, "chars": out}


def line(*spans):
    return {"spans": list(spans)}


class LineGaps(unittest.TestCase):
    def test_붙어있으면_간격이_0(self):
        g = list(_line_gaps(line(span([("가", 10, 0), ("나", 10, 0)])), 1))
        self.assertEqual(len(g), 1)
        self.assertAlmostEqual(g[0].gap_em, 0.0)
        self.assertIsNone(g[0].space)
        self.assertFalse(g[0].has_space)

    def test_간격은_글자크기로_나눈다(self):
        g = list(_line_gaps(line(span([("가", 10, 0), ("나", 10, 5)], size=10.0)), 1))
        self.assertAlmostEqual(g[0].gap_em, 0.5)

    def test_문서가_그린_공백은_진짜(self):
        g = list(_line_gaps(line(span([("가", 10, 0), (" ", 5, 0, False), ("나", 10, 0)])), 1))
        self.assertEqual(len(g), 1, "공백은 자리가 아니라 답이라 쌍을 하나만 낸다")
        self.assertEqual(g[0].space, "진짜")
        self.assertEqual((g[0].before, g[0].after), ("가", "나"))

    def test_추출기가_지은_공백은_짐작(self):
        g = list(_line_gaps(line(span([("가", 10, 0), (" ", 5, 0, True), ("나", 10, 0)])), 1))
        self.assertEqual(g[0].space, "짐작")
        self.assertTrue(g[0].has_space)

    def test_공백을_낀_쌍도_간격은_앞뒤_글자_사이로_잰다(self):
        g = list(_line_gaps(line(span([("가", 10, 0), (" ", 5, 0), ("나", 10, 0)], size=10.0)), 1))
        self.assertAlmostEqual(g[0].gap_em, 0.5)

    def test_span_을_넘어_잰다(self):
        # 짐작된 공백은 제 span 을 따로 얻는다. span 안에서만 재면 이 쌍을 통째로 놓친다.
        a = span([("가", 10, 0)], size=10.0)
        b = span([(" ", 5, 0, True)], size=10.0)
        c = span([("나", 10, 0)], size=10.0)
        for s, x0 in ((b, 10.0), (c, 15.0)):
            for ch in s["chars"]:
                w = ch["bbox"][2] - ch["bbox"][0]
                ch["bbox"] = (x0, 0.0, x0 + w, 10.0)
        g = list(_line_gaps(line(a, b, c), 1))
        self.assertEqual(len(g), 1)
        self.assertEqual(g[0].space, "짐작")

    def test_줄_안이라도_세로로_어긋나면_건너뛴다(self):
        s = span([("가", 10, 0), ("나", 10, 0)], size=10.0)
        s["chars"][1]["bbox"] = (0.0, 20.0, 10.0, 30.0)
        self.assertEqual(list(_line_gaps(line(s), 1)), [])

    def test_글자가_하나면_쌍이_없다(self):
        self.assertEqual(list(_line_gaps(line(span([("가", 10, 0)])), 1)), [])

    def test_크기가_0이면_안_잰다(self):
        self.assertEqual(list(_line_gaps(line(span([("가", 10, 0), ("나", 10, 5)], size=0.0)), 1)), [])

    def test_쪽번호가_실린다(self):
        g = list(_line_gaps(line(span([("가", 10, 0), ("나", 10, 5)])), 7))
        self.assertEqual(g[0].page, 7)

    def test_as_dict_는_공백의_출처를_적는다(self):
        self.assertEqual(Gap("가", "나", 0.5, None, "F", 10.0, 1).as_dict()["공백"], "없음")
        self.assertEqual(Gap("가", "나", 0.5, "짐작", "F", 10.0, 1).as_dict()["공백"], "짐작")


if __name__ == "__main__":
    unittest.main()
