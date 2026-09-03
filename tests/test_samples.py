# -*- coding: utf-8 -*-
"""표본 자체를 시험한다.

표본이 현상을 안 만들면 이 저장소는 아무것도 못 보인다. 그래서 표본을 도구로
재는 것이 아니라, 표본이 그 현상을 정말 만드는지를 먼저 시험한다.
"""
import shutil
import tempfile
import unittest
from pathlib import Path

import fitz

from samples.make_samples import GAPS, TRACKS, build_all
from src.detect import report
from src.gaps import gaps_of, plain_text


class Samples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp(prefix="psg-samples-"))
        build_all(cls.dir)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def lines(self, name):
        return [l.strip() for l in plain_text(self.dir / name).splitlines() if l.strip()]

    def test_네_건이_만들어진다(self):
        for n in ("threshold.pdf", "tracking.pdf", "inversion.pdf", "plain.pdf"):
            self.assertTrue((self.dir / n).exists(), n)

    def test_threshold_는_줄마다_한_간격씩_보인다(self):
        self.assertEqual(len(self.lines("threshold.pdf")), len(GAPS))

    def test_threshold_가_답이_바뀌는_것을_보인다(self):
        got = self.lines("threshold.pdf")
        self.assertIn("ALPHABETA", got, "좁은 간격에서는 공백을 안 넣어야 한다")
        self.assertIn("ALPHA BETA", got, "넓은 간격에서는 공백을 넣어야 한다")

    def test_threshold_의_답이_한_번만_뒤집힌다(self):
        # 좁은 쪽부터 넓은 쪽으로 가며 「없음 → 있음」이 한 번만 일어나야 한다.
        # 두 번 이상이면 표본이 문턱이 아니라 다른 것을 보이고 있다.
        flips = 0
        prev = None
        for line in self.lines("threshold.pdf"):
            now = " " in line
            if prev is not None and now != prev:
                flips += 1
            prev = now
        self.assertEqual(flips, 1, "표본은 경계를 하나만 보여야 한다")

    def test_tracking_은_낱말을_가른다(self):
        got = self.lines("tracking.pdf")
        self.assertTrue(any(" " not in l for l in got), "좁은 자간에서는 안 갈라져야 한다")
        self.assertTrue(any(" " in l for l in got), "넓은 자간에서는 갈라져야 한다")
        self.assertEqual(len(got), len(TRACKS))

    def test_tracking_이_낱말_한가운데를_가른다(self):
        # 「AL PHABET」처럼 없던 자리에 공백이 들어가는 것이 요점이다
        got = [l for l in self.lines("tracking.pdf") if " " in l]
        self.assertTrue(got)
        self.assertTrue(any(l.replace(" ", "") == "ALPHABET" for l in got))

    def test_plain_은_공백이_문자로_있다(self):
        self.assertIn("ALPHA BETA", self.lines("plain.pdf"))

    def test_inversion_만_뒤집힘을_만든다(self):
        # 나머지 셋에서 뒤집힘이 나오면 그건 도구의 오탐이다
        from src.detect import same_font_flip
        for name in ("threshold.pdf", "tracking.pdf", "plain.pdf"):
            flip = same_font_flip(gaps_of(self.dir / name))
            self.assertEqual(flip["같은글꼴뒤집힘"], 0, f"{name} 에서 뒤집힘이 나오면 안 된다")
        self.assertGreaterEqual(
            same_font_flip(gaps_of(self.dir / "inversion.pdf"))["같은글꼴뒤집힘"], 1)

    def test_대조군에는_겹침이_없다(self):
        r = report(gaps_of(self.dir / "plain.pdf"))
        if r and r.get("겹침"):
            self.assertEqual(r["겹침"]["경계없음"], 0, "대조군에서 겹치면 도구가 헛것을 본다")

    def test_표본에_한글이_없다(self):
        # 한글 글꼴은 기기마다 있고 없고가 달라 재현이 깨진다
        for n in ("threshold.pdf", "tracking.pdf", "inversion.pdf", "plain.pdf"):
            for ch in plain_text(self.dir / n):
                self.assertFalse(0xAC00 <= ord(ch) <= 0xD7A3, f"{n} 에 한글이 있다: {ch!r}")

    def test_표본이_지어낸_낱말만_쓴다(self):
        # 줄마다 따로 본다. 이어붙여서 지우면 낱말 경계를 넘어 먹혀 검사가 헐거워진다.
        allowed = {"ALPHABETA", "ALPHABET", "ONETWOTHREEFOUR", "□" * 4}
        for name in ("threshold.pdf", "tracking.pdf", "inversion.pdf", "plain.pdf"):
            for line in self.lines(name):
                squeezed = "".join(line.split())
                self.assertIn(squeezed, allowed, f"{name} 에 지어내지 않은 낱말: {line!r}")



class Threshold(unittest.TestCase):
    """추출기의 문턱이 글자 크기와 무관한지. 무관해야 표본이 크기에 안 기댄다."""

    @staticmethod
    def has_space(size, gap_em):
        doc = fitz.open()
        page = doc.new_page()
        tw = fitz.TextWriter(page.rect)
        font = fitz.Font("helv")
        x = 72.0
        for ch in "ALPHA":
            tw.append((x, 200), ch, font=font, fontsize=size)
            x += font.text_length(ch, size)
        x += gap_em * size
        for ch in "BETA":
            tw.append((x, 200), ch, font=font, fontsize=size)
            x += font.text_length(ch, size)
        tw.write_text(page)
        raw = doc.tobytes()
        doc.close()
        d = fitz.open("pdf", raw)
        text = d[0].get_text()
        d.close()
        return " " in text

    def test_문턱이_크기에_안_기댄다(self):
        for size in (8.0, 12.0, 24.0):
            self.assertFalse(self.has_space(size, 0.10), f"{size}pt · 0.10em 에서 넣으면 안 된다")
            self.assertTrue(self.has_space(size, 0.20), f"{size}pt · 0.20em 에서 넣어야 한다")


if __name__ == "__main__":
    unittest.main()
