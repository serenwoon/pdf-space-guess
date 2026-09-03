# -*- coding: utf-8 -*-
"""CLI 가 없는 것을 있는 것처럼 안 말하는지, 그리고 네트워크를 안 쓰는지."""
import contextlib
import io
import socket
import tempfile
import unittest
from pathlib import Path

from samples.make_samples import build_all
from src import cli


def run(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = cli.main(argv)
    return code, buf.getvalue()


class Cli(unittest.TestCase):
    def test_없는_폴더면_2(self):
        code, out = run([str(Path(tempfile.gettempdir()) / "psg-없는폴더-zzz")])
        self.assertEqual(code, 2)
        self.assertIn("폴더가 없다", out)

    def test_빈_폴더면_표를_안_찍고_1(self):
        with tempfile.TemporaryDirectory() as d:
            code, out = run([d])
        self.assertEqual(code, 1)
        self.assertIn("잰 것이 없다", out)
        self.assertNotIn("겹친 자리", out, "0 으로 채운 표를 찍으면 「쟀는데 없다」로 읽힌다")

    def test_표본_폴더에서는_돈다(self):
        with tempfile.TemporaryDirectory() as d:
            build_all(d)
            code, out = run([d])
        self.assertEqual(code, 0)
        self.assertIn("공백을 받은 자리와 못 받은 자리", out)

    def test_json_을_쓴다(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            build_all(d)
            out_path = Path(d) / "r.json"
            code, _ = run([d, "--json", str(out_path)])
            self.assertEqual(code, 0)
            with io.open(out_path, encoding="utf-8") as fh:
                data = json.load(fh)
        self.assertIn("요약", data)
        self.assertIn("문서", data)


class NoNetwork(unittest.TestCase):
    def test_소켓을_막아도_돈다(self):
        real = socket.socket

        def blocked(*a, **k):
            raise AssertionError("이 저장소는 네트워크를 쓰면 안 된다")

        socket.socket = blocked
        try:
            with tempfile.TemporaryDirectory() as d:
                build_all(d)
                code, _ = run([d])
            self.assertEqual(code, 0)
        finally:
            socket.socket = real


if __name__ == "__main__":
    unittest.main()
