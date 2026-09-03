# -*- coding: utf-8 -*-
"""겹침·골짜기·글꼴고정. 문턱을 안 쓴다는 것이 지켜지는지."""
import unittest

from src.detect import overlap, report, same_font_flip, split, summarize, valley
from src.gaps import Gap


def g(gap_em, has_space, font="F", before="가", after="나", kind="Type0"):
    """has_space 를 True 로 주면 「진짜」 공백으로 만든다. 셋째 갈래는 따로 준다."""
    space = "진짜" if has_space is True else (None if has_space in (False, None) else has_space)
    return Gap(before, after, gap_em, space, font, 10.0, 1, kind=kind)


class Split(unittest.TestCase):
    def test_두_무리로_가른다(self):
        spoken, silent = split([g(0.5, True), g(0.1, False), g(0.2, False)])
        self.assertEqual(spoken, [0.5])
        self.assertEqual(silent, [0.1, 0.2])


class Overlap(unittest.TestCase):
    def test_한쪽만_있으면_판정을_안_낸다(self):
        self.assertIsNone(overlap([g(0.5, True), g(0.4, True)]))
        self.assertIsNone(overlap([g(0.5, False)]))

    def test_경계가_있으면_0(self):
        # 받은 것은 전부 넓고 못 받은 것은 전부 좁다 -- 넓이 하나로 갈린다
        gaps = [g(0.5, True), g(0.6, True), g(0.0, False), g(0.05, False)]
        self.assertEqual(overlap(gaps)["경계없음"], 0)

    def test_겹치면_센다(self):
        # 0.7 은 받은 것들만큼 넓은데 못 받았다
        gaps = [g(0.5, True), g(0.6, True), g(0.7, False), g(0.0, False)]
        ov = overlap(gaps)
        self.assertEqual(ov["경계없음"], 1)
        self.assertAlmostEqual(ov["가장넓은침묵"], 0.7)
        self.assertAlmostEqual(ov["가장좁은발화"], 0.5)


class ByKind(unittest.TestCase):
    def test_세_갈래로_가른다(self):
        from src.detect import by_kind
        gaps = [g(0.5, None), g(0.5, "진짜"), g(0.5, "짐작"), g(0.1, "짐작")]
        k = by_kind(gaps)["Type0"]
        self.assertEqual((k["침묵"], k["진짜"], k["짐작"]), (1, 1, 1),
                         "0.25em 미만은 안 센다")


class Valley(unittest.TestCase):
    def test_구간_안의_것만_센다(self):
        gaps = [g(0.02, False), g(0.10, False), g(0.20, False), g(0.60, True)]
        self.assertEqual(valley(gaps, 0.05, 0.5)["골짜기"], 2)


class SameFont(unittest.TestCase):
    def test_글꼴이_다르면_안_센다(self):
        # A 는 넓은데 못 받고, B 는 좁은데 받았다. 글꼴이 다르니 뒤집힘이 아니다.
        gaps = [g(0.7, False, font="A"), g(0.2, True, font="B")]
        self.assertEqual(same_font_flip(gaps)["같은글꼴뒤집힘"], 0)

    def test_같은_글꼴_안에서_뒤집히면_센다(self):
        gaps = [g(0.2, True, font="A"), g(0.7, False, font="A")]
        r = same_font_flip(gaps)
        self.assertEqual(r["같은글꼴뒤집힘"], 1)
        self.assertEqual(r["가장센것"]["글꼴"], "A")
        self.assertAlmostEqual(r["가장센것"]["차이em"], 0.5)

    def test_한쪽뿐인_글꼴은_건너뛴다(self):
        gaps = [g(0.7, False, font="A"), g(0.2, False, font="A")]
        self.assertEqual(same_font_flip(gaps)["같은글꼴뒤집힘"], 0)


class Report(unittest.TestCase):
    def test_빈_입력은_None(self):
        self.assertIsNone(report([]))

    def test_예시는_같은_글꼴_짝을_먼저_고른다(self):
        gaps = [g(0.7, False, font="A"),
                g(0.65, True, font="B"),     # 더 가깝지만 글꼴이 다르다
                g(0.3, True, font="A")]      # 멀지만 글꼴이 같다
        ex = report(gaps)["예시"]
        self.assertTrue(ex[0]["같은글꼴"], "글꼴이 다르면 「글꼴 탓」 반론이 남는다")

    def test_요약은_비율을_안_낸다(self):
        # 문서마다 글자쌍 수가 크게 달라 비율은 뜻이 흐려진다
        rows = [report([g(0.2, True), g(0.7, False)])]
        s = summarize(rows)
        self.assertEqual(s["경계가없는문서"], 1)
        self.assertNotIn("비율", "".join(s.keys()))


if __name__ == "__main__":
    unittest.main()
