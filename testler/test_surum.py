"""Sürüm numarası kuralı."""
import unittest

from kilitaraci import SURUM, uygun_surum


class SurumTestleri(unittest.TestCase):
    def test_yasak_numara_yerine_sonraki_uygun_numara_gelir(self):
        for istenen, beklenen in (("2.8.61", "2.8.62"), ("2.61.4", "2.62.0"), ("61.0.0", "62.0.0"), ("2.161.0", "2.162.0"),
                                  ("2.6.1", "2.6.2"), ("6.1.0", "6.2.0"), ("16.1.3", "16.2.0"), ("2.6.10", "2.6.20")):
            with self.subTest(istenen):
                self.assertEqual(uygun_surum(istenen), beklenen)

    def test_uygun_numara_degismez(self):
        for surum in ("2.4.0", "2.6.0", "2.6.2", "6.0.1", "1.6.0", "2.8.60", SURUM):
            with self.subTest(surum):
                self.assertEqual(uygun_surum(surum), surum)

    def test_her_numara_ileri_gider_ve_yasagi_icermez(self):
        for istenen in ((a, b, c) for a in (*range(8), 16, 61) for b in range(64) for c in range(64)):
            cikan = uygun_surum(".".join(map(str, istenen)))
            self.assertNotIn("61", cikan.replace(".", ""))
            self.assertGreaterEqual(tuple(map(int, cikan.split("."))), istenen)
