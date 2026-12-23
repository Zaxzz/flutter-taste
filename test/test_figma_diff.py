#!/usr/bin/env python3
"""Tests for tools/figma_diff.py — run: python3 -m unittest discover test"""
import os
import pathlib
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import figma_diff as d


def write_png(path, width, height, pixel):
    """Minimal RGB PNG writer (filter 0) for fixtures."""
    raw = b""
    for y in range(height):
        raw += b"\x00" + b"".join(bytes(pixel(x, y)) for x in range(width))

    def chunk(ctype, payload):
        c = struct.pack(">I", len(payload)) + ctype + payload
        return c + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(d.PNG_SIG + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class TestFigmaDiff(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def path(self, name):
        return os.path.join(self.dir, name)

    def test_identical_is_100(self):
        write_png(self.path("a.png"), 40, 40, lambda x, y: (250, 250, 249))
        write_png(self.path("b.png"), 40, 40, lambda x, y: (250, 250, 249))
        r = d.compare(self.path("a.png"), self.path("b.png"))
        self.assertEqual(r["similarity"], 100.0)
        self.assertEqual(r["foreground_similarity"], 100.0)

    def test_white_screen_cannot_inflate_foreground(self):
        # One small black square moved: plain similarity stays high,
        # foreground similarity must expose it.
        write_png(self.path("a.png"), 100, 100,
                  lambda x, y: (0, 0, 0) if x < 10 and y < 10 else (255, 255, 255))
        write_png(self.path("b.png"), 100, 100,
                  lambda x, y: (0, 0, 0) if x >= 90 and y < 10 else (255, 255, 255))
        r = d.compare(self.path("a.png"), self.path("b.png"))
        self.assertGreater(r["similarity"], 97)
        self.assertLess(r["foreground_similarity"], 60)

    def test_size_mismatch_is_error(self):
        write_png(self.path("a.png"), 40, 40, lambda x, y: (0, 0, 0))
        write_png(self.path("b.png"), 41, 40, lambda x, y: (0, 0, 0))
        with self.assertRaises(ValueError):
            d.compare(self.path("a.png"), self.path("b.png"))

    def test_ssim_identical_and_moved(self):
        write_png(self.path("a.png"), 64, 64,
                  lambda x, y: (0, 0, 0) if 16 <= x < 48 and 16 <= y < 48
                  else (255, 255, 255))
        write_png(self.path("b.png"), 64, 64,
                  lambda x, y: (0, 0, 0) if 24 <= x < 56 and 16 <= y < 48
                  else (255, 255, 255))
        same = d.compare(self.path("a.png"), self.path("a.png"))
        moved = d.compare(self.path("a.png"), self.path("b.png"))
        self.assertEqual(same["ssim_gray"], 1.0)
        self.assertLess(moved["ssim_gray"], 0.95)
        self.assertGreater(moved["ssim_gray"], 0.5)

    def test_background_tint_does_not_inflate_foreground(self):
        # Backgrounds differ by 4 steps (within tolerance): the
        # identical foreground must still score as foreground.
        write_png(self.path("a.png"), 40, 40,
                  lambda x, y: (0, 0, 0) if x < 10 else (250, 250, 249))
        write_png(self.path("b.png"), 40, 40,
                  lambda x, y: (0, 0, 0) if x < 10 else (246, 246, 245))
        r = d.compare(self.path("a.png"), self.path("b.png"))
        self.assertEqual(r["foreground_similarity"], 100.0)

    def test_bundled_skill_script_matches_tools(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "tools/figma_diff.py")) as f:
            tools = f.read()
        with open(os.path.join(
                root, "skills/figma-verify/scripts/figma_diff.py")) as f:
            self.assertEqual(tools, f.read())


class TestAudit3Regressions(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def path(self, name):
        return os.path.join(self.dir, name)

    def test_colored_header_foreground_not_inverted(self):
        # Header touches both top corners; corner-sampled background
        # used to tie/win and report 100% foreground for a missing
        # header. Mode-color background must not.
        write_png(self.path("a.png"), 40, 40,
                  lambda x, y: (15, 118, 110) if y < 8 else (255, 255, 255))
        write_png(self.path("b.png"), 40, 40, lambda x, y: (255, 255, 255))
        r = d.compare(self.path("a.png"), self.path("b.png"))
        self.assertEqual(r["foreground_pixels"], 320)
        self.assertEqual(r["foreground_similarity"], 0.0)

    def test_zero_size_and_truncated_ihdr_are_errors(self):
        write_png(self.path("z.png"), 1, 1, lambda x, y: (0, 0, 0))
        data = open(self.path("z.png"), "rb").read()
        zero = data[:20] + struct.pack(">I", 0) + data[24:]
        with open(self.path("z.png"), "wb") as f:
            f.write(zero)
        with self.assertRaises(ValueError):
            d.read_png(self.path("z.png"))
        with open(self.path("t.png"), "wb") as f:
            f.write(data[:20])
        with self.assertRaises(ValueError):
            d.read_png(self.path("t.png"))

    def test_decompression_capped_at_declared_size(self):
        def chunk(ctype, payload):
            c = struct.pack(">I", len(payload)) + ctype + payload
            return c + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)
        bomb = (d.PNG_SIG
                + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"\x00" * 5_000_000))
                + chunk(b"IEND", b""))
        with open(self.path("bomb.png"), "wb") as f:
            f.write(bomb)
        with self.assertRaises(ValueError):
            d.read_png(self.path("bomb.png"))


if __name__ == "__main__":
    unittest.main()


class FifthAuditGaming(unittest.TestCase):
    def test_huge_declared_dims_rejected(self):
        import struct as _s, zlib as _z
        def chunk(t, d):
            c = t + d
            return (_s.pack(">I", len(d)) + c
                    + _s.pack(">I", _z.crc32(c) & 0xFFFFFFFF))
        ihdr = _s.pack(">IIBBBBB", 30000, 30000, 8, 2, 0, 0, 0)
        data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", _z.compress(b"\x00" * 100))
                + chunk(b"IEND", b""))
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "bomb.png"
            p.write_bytes(data)
            with self.assertRaises(ValueError):
                d.read_png(str(p))

    def test_solid_color_swap_foreground_zero(self):
        with tempfile.TemporaryDirectory() as td:
            a = pathlib.Path(td) / "a.png"; write_png(a, 20, 20,
                          lambda x, y: (255, 0, 0))
            b = pathlib.Path(td) / "b.png"; write_png(b, 20, 20,
                          lambda x, y: (0, 200, 0))
            r = d.compare(str(a), str(b))
            self.assertEqual(r["foreground_similarity"], 0.0)
            self.assertIn("design_sha256_16", r)

    def test_periodic_foreground_not_aliased(self):
        # Dots on a regular grid must not become the background.
        with tempfile.TemporaryDirectory() as td:
            a = pathlib.Path(td) / "a.png"; write_png(a, 400, 400,
                          lambda x, y: (0, 0, 0) if (x % 8 == 0
                                       and y % 8 == 0)
                          else (255, 255, 255))
            b = pathlib.Path(td) / "b.png"; write_png(b, 400, 400,
                          lambda x, y: (255, 255, 255))
            r = d.compare(str(a), str(b))
            self.assertLess(r["foreground_similarity"], 100.0)

    def test_tolerance_validated_in_compare(self):
        with self.assertRaises(ValueError):
            d.compare("a.png", "b.png", tolerance=999)
