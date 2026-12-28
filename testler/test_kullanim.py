"""Gerçek süreçler ve pencerelerle kapanışın anlaşılması."""
import os
import subprocess
import sys
import time
from unittest import mock

from kilitaraci import kullanim
from kilitaraci.kullanim import Kullanim, KullanimIzleyici, baslikta_mi, explorer_yollari

from .ortak import GeciciOrtam, yaz

PROGRAM = """
import sys, tkinter
baslik, tutulan = sys.argv[1:]
f = open(tutulan, "rb") if tutulan else None
kok = tkinter.Tk(); kok.title(baslik); kok.geometry("260x40+40+40")
def komut():
    global f
    satir = sys.stdin.readline().strip()
    if satir == "birak": f.close()
    elif satir.startswith("baslik "): kok.title(satir[7:])
    else: kok.destroy(); return
    kok.update(); print("tamam", flush=True); kok.after(10, komut)
kok.update(); print("hazir", flush=True); kok.after(10, komut); kok.mainloop()
"""


class SahteProgram:
    def __init__(self, baslik, tutulan=""):
        self._surec = subprocess.Popen([sys.executable, "-X", "utf8", "-c", PROGRAM, baslik, tutulan], text=True,
                                       encoding="utf-8", stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self._surec.stdout.readline()

    def soyle(self, komut):
        self._surec.stdin.write(komut + "\n")
        self._surec.stdin.flush()
        self._surec.stdout.readline()

    def kapat(self):
        if self._surec.poll() is None:
            self._surec.stdin.close()
            self._surec.wait(10)
        self._surec.stdout.close()


class KullanimTestleri(GeciciOrtam):
    def setUp(self):
        super().setUp()
        self.dosya = yaz(os.path.join(self.tmp, "özel", "rapor taslağı.docx"))
        self.izleyici = KullanimIzleyici(self.dosya)

    def program(self, baslik, tutulan=""):
        p = SahteProgram(baslik, tutulan)
        self.addCleanup(p.kapat)
        return p

    def bak(self, beklenen, izleyici=None):
        self.assertEqual((izleyici or self.izleyici).bak(), beklenen)

    def test_dosyayi_tutan_program(self):
        self.bak(Kullanim.BEKLIYOR)
        p = self.program("Düzenleyici", self.dosya)
        self.bak(Kullanim.KULLANIMDA)
        self.bak(Kullanim.KULLANIMDA)
        p.soyle("birak")
        self.bak(Kullanim.KAPANDI)

    def test_yalnizca_basligindan_anlasilan_program(self):
        p = self.program("*rapor taslağı - Düzenleyici")
        self.bak(Kullanim.KULLANIMDA)
        self.bak(Kullanim.KULLANIMDA)
        p.soyle("baslik başka sekme - Düzenleyici")
        self.bak(Kullanim.BELIRSIZ)
        p.soyle("baslik rapor taslağı.docx - Düzenleyici")
        self.bak(Kullanim.KULLANIMDA)
        p.kapat()
        self.bak(Kullanim.KAPANDI)

    def test_acilip_hemen_kapatilan_pencere_de_sayilir(self):
        p = self.program("rapor taslağı.docx - Görüntüleyici")
        self.bak(Kullanim.KULLANIMDA)
        p.kapat()
        self.bak(Kullanim.KAPANDI)

    def test_bir_anlik_dokunus_kullanim_sayilmaz(self):
        p = self.program("Düzenleyici", self.dosya)
        self.bak(Kullanim.KULLANIMDA)
        p.kapat()
        self.bak(Kullanim.BEKLIYOR)

    def test_penceresiz_surec_kullanici_sayilmaz(self):
        kod = "import sys;f=open(sys.argv[1],'rb');print('hazir',flush=True);sys.stdin.read()"
        s = subprocess.Popen([sys.executable, "-c", kod, self.dosya], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        self.addCleanup(s.stdout.close)
        self.addCleanup(s.wait)
        self.addCleanup(s.stdin.close)
        s.stdout.readline()
        self.assertIn(s.pid, kullanim.tutan_surecler([self.dosya]))
        with mock.patch.object(kullanim, "_program", lambda surec: str(surec)):
            self.bak(Kullanim.BEKLIYOR)

    def test_klasordeki_dosya(self):
        izleyici = KullanimIzleyici(os.path.dirname(self.dosya))
        self.bak(Kullanim.BEKLIYOR, izleyici)
        p = self.program("rapor taslağı.docx - Görüntüleyici")
        self.bak(Kullanim.KULLANIMDA, izleyici)
        self.bak(Kullanim.KULLANIMDA, izleyici)
        p.kapat()
        self.bak(Kullanim.KAPANDI, izleyici)

    def test_baslik_eslesmesi(self):
        for ad, baslik, beklenen in (("a.txt", "a.txt - Not Defteri", True), ("a.txt", "aa.txt - Not Defteri", False),
                                     ("Notlar.docx", "notlar  -  Uyumluluk Modu - Word", True),
                                     ("not.txt", "notlar - Word", False), ("not.txt", "Bu bir not - Word", False),
                                     ("IŞIK.png", "ışık.png", False), ("ışık.png", "ışık.png", True)):
            with self.subTest(ad=ad, baslik=baslik):
                self.assertEqual(baslikta_mi(ad, baslik), beklenen)


class ExplorerTesti(GeciciOrtam):
    def test_explorer_penceresi_kapaninca(self):
        if os.environ.get("CI") or explorer_yollari():
            self.skipTest("Kullanıcının açık Explorer penceresine dokunmamak için atlandı")
        klasor = os.path.join(self.tmp, "gizli klasör #1 %20")
        yaz(os.path.join(klasor, "a.txt"))
        onceki = {p.tutamac for p in kullanim.pencereler()}

        def kapat():
            for p in kullanim.pencereler():
                if p.sinif == "CabinetWClass" and p.tutamac not in onceki and os.path.basename(klasor) in p.baslik:
                    kullanim._u32.PostMessageW(p.tutamac, 0x0010, 0, 0)
        self.addCleanup(kapat)
        izleyici, bitis = KullanimIzleyici(klasor), time.monotonic() + 10
        subprocess.run(f'explorer "{klasor}"')
        while izleyici.bak() != Kullanim.KULLANIMDA:
            self.assertLess(time.monotonic(), bitis, explorer_yollari())
            time.sleep(0.2)
        self.assertEqual(izleyici.bak(), Kullanim.KULLANIMDA)
        while izleyici.bak() != Kullanim.KAPANDI:
            kapat()
            self.assertLess(time.monotonic(), bitis)
            time.sleep(0.2)
