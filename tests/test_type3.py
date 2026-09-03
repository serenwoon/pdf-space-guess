# -*- coding: utf-8 -*-
"""Type 3 표본이 뒤집힘을 정말 만드는지.

이 시험이 이 저장소에서 가장 중요하다. 뒤집힘 -- 넓은데 공백을 못 받고 좁은데
받는 것 -- 이 실물 코퍼스에서만 보이면, 코퍼스를 가진 사람만 이 저장소를
확인할 수 있다. 표본이 그것을 만들어야 남이 검증할 수 있다.
"""
import os
import shutil
import tempfile
import unittest

from samples.type3 import JUMP_EM, SPACE_WIDTH, make_inversion
from src.detect import by_kind, report, same_font_flip
from src.gaps import gaps_of, plain_text


class Inversion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="psg-t3-")
        cls.pdf = make_inversion(os.path.join(cls.dir, "inversion.pdf"))
        cls.gaps = gaps_of(cls.pdf)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_글꼴이_Type3_로_잡힌다(self):
        self.assertEqual({g.kind for g in self.gaps}, {"Type3"})

    def test_두_줄이_한_글꼴이다(self):
        self.assertEqual(len({g.font for g in self.gaps}), 1,
                         "글꼴이 둘이면 「글꼴 탓」 반론을 못 막는다")

    def test_좁은_쪽이_공백을_받는다(self):
        spoken = [g for g in self.gaps if g.has_space]
        self.assertEqual(len(spoken), 1)
        self.assertAlmostEqual(spoken[0].gap_em, SPACE_WIDTH / 1000.0, places=3)

    def test_넓은_쪽이_공백을_못_받는다(self):
        wide = [g for g in self.gaps if not g.has_space and g.gap_em > 0.1]
        self.assertEqual(len(wide), 1)
        self.assertAlmostEqual(wide[0].gap_em, JUMP_EM, places=3)

    def test_넓은_쪽이_좁은_쪽보다_정말_넓다(self):
        # 이것이 뒤집힘의 정의다. 이 부등호가 뒤집히면 표본이 아무것도 안 보인다.
        spoken = max(g.gap_em for g in self.gaps if g.has_space)
        silent = max(g.gap_em for g in self.gaps if not g.has_space)
        self.assertGreater(silent, spoken)

    def test_도구가_뒤집힘으로_센다(self):
        flip = same_font_flip(self.gaps)
        self.assertGreaterEqual(flip["같은글꼴뒤집힘"], 1)
        self.assertEqual(flip["가장센것"]["글꼴"], self.gaps[0].font)

    def test_겹침이_잡힌다(self):
        r = report(self.gaps)
        self.assertGreaterEqual(r["겹침"]["경계없음"], 1)
        self.assertGreater(r["겹침"]["가장넓은침묵"], r["겹침"]["가장좁은발화"])

    def test_종류별_표에_Type3_가_침묵으로_잡힌다(self):
        kinds = by_kind(self.gaps)
        self.assertIn("Type3", kinds)
        self.assertGreaterEqual(kinds["Type3"]["침묵"], 1)
        self.assertGreaterEqual(kinds["Type3"]["진짜"], 1, "좁은 쪽은 문서가 그린 공백이다")

    def test_눈으로는_두_줄_다_띄어_보인다(self):
        # 사람이 보면 둘 다 낱말이 갈라져 있는데 추출은 한 줄만 그렇게 낸다
        lines = [l for l in plain_text(self.pdf).splitlines() if l.strip()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(sum(1 for l in lines if " " in l), 1,
                         "한 줄만 공백이 나와야 뒤집힘이 보인다")

    def test_표본에_한글이_없다(self):
        for ch in plain_text(self.pdf):
            self.assertFalse(0xAC00 <= ord(ch) <= 0xD7A3)


if __name__ == "__main__":
    unittest.main()
