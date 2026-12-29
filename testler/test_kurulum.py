"""Kurulumu geçici klasöre ve ayrı bir kayıt defteri anahtarına yaparak dener."""
import os
from unittest import mock

from kilitkasa import SURUM, dil, kabuk, kurulum as kr
from kilitkasa.arayuz import kurucu, tema as t
from kilitkasa.hatalar import KilitHatasi

from .ortak import oku, yaz
from .test_arayuz import ArayuzOrtami

KOK = r"Software\KilitKasaDeneme"


class KurulumTestleri(ArayuzOrtami):
    def setUp(self):
        okuyucu = kabuk._oku
        super().setUp()
        yama = mock.patch.object(kabuk, "_oku", okuyucu)
        yama.start()
        self.addCleanup(yama.stop)
        ortam = mock.patch.dict(os.environ, KILITKASA_KURULUM=os.path.join(self.tmp, "kurulum yeri ğ日"))
        ortam.start()
        self.addCleanup(ortam.stop)
        self.addCleanup(kabuk.anahtar_sil, KOK)
        self.acilan = os.path.join(self.tmp, "_MEI")
        self.paket = os.path.join(self.acilan, "kurulum")
        self._paketi_yaz(b"bir")

    def _paketi_yaz(self, icerik):
        yaz(os.path.join(self.acilan, "python.dll"), icerik)
        yaz(os.path.join(self.acilan, "varlik", "kilit.ico"), icerik)
        for ad in ("KilitKasa.exe", "LICENSE", "README.md", "README.en.md"):
            yaz(os.path.join(self.paket, ad), icerik)

    def _kayit(self, yol, ad=""):
        return kabuk._oku(KOK + "\\" + yol, ad)

    def test_kurulur_guncellenir_ve_kaldirilir(self):
        k = kr.Kurulum()
        self.assertFalse(k.kurulu_mu())
        k.kur(self.paket, masaustu=True, hatirlat=True)
        self.assertEqual(sorted(os.listdir(k.hedef)), ["KilitKasa.exe", "LICENSE", "README.en.md", "README.md", "_internal"])
        self.assertEqual(sorted(os.listdir(os.path.join(k.hedef, "_internal"))), ["python.dll", "varlik"])
        self.assertTrue(k.menu.kurulu_mu() and k.hatirlatma.acik_mi() and os.path.exists(k.masaustu_kisayolu))
        self.assertTrue(os.path.exists(k.menu_kisayolu))
        self.assertEqual([os.path.exists(y) for y in k.kaldirma_kisayollari], [True, False])
        dil.sec("en")
        self.addCleanup(dil.sec, "tr")
        k.kur(self.paket, masaustu=True, hatirlat=True)
        self.assertEqual([os.path.exists(y) for y in k.kaldirma_kisayollari], [False, True])
        self.assertEqual(self._kayit(kr._KALDIRMA, "DisplayVersion"), SURUM)
        self.assertEqual(self._kayit(kr._KALDIRMA, "UninstallString"), f'"{k.exe}" programi-kaldir')
        self.assertEqual(self._kayit(kabuk.SINIFLAR + r"\*\shell\KilitKasa\command"), f'"{k.exe}" dosya "%1"')
        benim = yaz(os.path.join(k.hedef, "notum.txt"), b"kullanicinin")
        self._paketi_yaz(b"iki")
        k.kur(self.paket, masaustu=False, hatirlat=False)
        self.assertEqual((oku(k.exe), oku(os.path.join(k.hedef, "_internal", "python.dll")), oku(benim)),
                         (b"iki", b"iki", b"kullanicinin"))
        self.assertFalse(k.hatirlatma.acik_mi() or os.path.exists(k.masaustu_kisayolu))
        with mock.patch.object(k, "bu_kopya_mi", return_value=True), mock.patch.object(kr.subprocess, "Popen") as komut:
            k.kaldir()
        self.assertEqual(komut.call_args.kwargs["env"]["KA_KLASOR"], k.hedef)
        self.assertFalse(any(map(os.path.exists, k.kaldirma_kisayollari)))
        self.assertFalse(k.menu.kurulu_mu() or os.path.exists(k.menu_kisayolu) or self._kayit(kr._KALDIRMA, "DisplayName"))

    def test_kurulan_kopya_kisa_yoldan_da_taninir(self):
        k = kr.Kurulum()
        self.assertFalse(k.bu_kopya_mi())
        k.kur(self.paket, masaustu=False, hatirlat=False)
        for yol in (k.hedef, kr.win.kisa_yol(os.path.realpath(k.hedef)), os.path.realpath(k.hedef).upper()):
            with mock.patch.object(kr, "uygulama_klasoru", return_value=yol):
                self.assertTrue(k.bu_kopya_mi(), yol)
        self.assertFalse(k.bu_kopya_mi())

    def test_program_acikken_guncelleme_eskiyi_bozmaz(self):
        k = kr.Kurulum()
        k.kur(self.paket, masaustu=False, hatirlat=False)
        self._paketi_yaz(b"iki")
        with open(os.path.join(k.hedef, "_internal", "python.dll"), "rb"), mock.patch.object(kr.win, "sabirla", lambda f, *a: f(*a)):
            with self.assertRaisesRegex(KilitHatasi, "şu an açık"):
                k.kur(self.paket, masaustu=False, hatirlat=False)
        self.assertEqual((oku(k.exe), oku(os.path.join(k.hedef, "_internal", "python.dll"))), (b"bir", b"bir"))
        self.assertEqual(sorted(os.listdir(k.hedef)), ["KilitKasa.exe", "LICENSE", "README.en.md", "README.md", "_internal"])

    def _eski_kurulum(self):
        k = kr.Kurulum()
        kok = os.path.dirname(k.hedef)
        eski = os.path.join(kok, "Eski")
        for ad in ("KilitAraci.exe", "LICENSE", os.path.join("_internal", "python.dll")):
            yaz(os.path.join(eski, ad), b"eski")
        kisayollar = [yaz(os.path.join(kok, *yol)) for yol in (
            ("Masaustu", "KilitAraci.lnk"), ("Baslat", "KilitAraci.lnk"), ("Baslat", "KilitAraci'yı kaldır.lnk"),
            ("Baslat", "Uninstall KilitAraci.lnk"))]
        anahtarlar = [kabuk.SINIFLAR + yol for yol in (r"\*\shell\KilitAraci", r"\Directory\shell\KilitAraci", r"\KilitAraci.Kasa")]
        anahtarlar.append(r"Software\Microsoft\Windows\CurrentVersion\Uninstall\KilitAraci")
        for yol in anahtarlar:
            kabuk._yaz(KOK + "\\" + yol, {"": "eski"})
        kabuk._yaz(KOK + "\\" + kabuk.CALISTIR, {"KilitAraci": "eski"})
        return kr.Kurulum(), eski, kisayollar, anahtarlar

    def test_eski_adla_kurulu_programin_yerini_alir(self):
        k, eski, kisayollar, anahtarlar = self._eski_kurulum()
        k.kur(self.paket, masaustu=True, hatirlat=False)
        self.assertFalse(os.path.exists(eski) or any(map(os.path.exists, kisayollar)))
        self.assertEqual([self._kayit(yol) for yol in anahtarlar], [None] * 4)
        self.assertIsNone(self._kayit(kabuk.CALISTIR, "KilitAraci"))
        self.assertTrue(k.menu.kurulu_mu() and os.path.exists(k.masaustu_kisayolu))

    def test_eski_kurulumda_kullanicinin_dosyasi_kalir(self):
        k, eski, _, _ = self._eski_kurulum()
        benim = yaz(os.path.join(eski, "notum.txt"))
        k.kur(self.paket, masaustu=False, hatirlat=False)
        self.assertEqual(os.listdir(eski), [os.path.basename(benim)])

    def test_eski_program_acikken_ya_da_kurulum_bozulunca_eskisi_kalir(self):
        k, eski, kisayollar, anahtarlar = self._eski_kurulum()
        dll = os.path.join(eski, "_internal", "python.dll")
        with open(dll, "rb"), mock.patch.object(kr.win, "sabirla", lambda f, *a: f(*a)):
            with self.assertRaisesRegex(KilitHatasi, "KilitAraci"):
                k.kur(self.paket, masaustu=False, hatirlat=False)
        with mock.patch.object(k, "_dosyalari_koy", side_effect=OSError), self.assertRaises(OSError):
            k.kur(self.paket, masaustu=False, hatirlat=False)
        self.assertFalse(k.kurulu_mu())
        self.assertEqual(oku(dll), b"eski")
        self.assertTrue(all(map(os.path.exists, kisayollar)))
        self.assertEqual([self._kayit(yol) for yol in anahtarlar], ["eski"] * 4)

    def test_pencereden_kurulur(self):
        self.pencere = kurucu.KurulumPenceresi(self.paket)
        self.gorunur("KilitKasa'yı kur")
        self.pencere.masaustu = False
        self.bas("Kur")
        self.dondur()
        self.gorunur("KilitKasa hazır")
        with mock.patch.object(kr.subprocess, "Popen") as ac:
            self.bas("KilitKasa'yı aç")
        self.assertEqual(ac.call_args.args[0], [self.pencere.kurulum.exe])
        self.assertTrue(self.merkez.surum_denetimi.acik_mi())
        self.merkez.surum_denetimi.ayarla(False)
        self.pencere = kurucu.KurulumPenceresi(self.paket)
        self.gorunur("KilitKasa'yı güncelle")
        self.assertFalse(self.pencere.denetle)

    def test_kurulum_dosyasi_kapaninca_kutuya_gider(self):
        dosya = os.path.join(self.tmp, "KilitKasa-Kur.exe")
        for istenen in (True, False):
            with self.subTest(istenen), mock.patch.object(kurucu, "kurulum_dosyasi", return_value=dosya), \
                    mock.patch.object(kurucu, "kapaninca_kutuya_tasi") as tasi:
                self.pencere = kurucu.KurulumPenceresi(self.paket)
                self.bas("Güncelle" if self.pencere.guncelleme else "Kur")
                self.dondur()
                self.gorunur("KilitKasa-Kur.exe")
                self.assertFalse(self.pencere.dosyayi_at)
                tasi.assert_not_called()
                self.pencere.dosyayi_at = istenen
                self.bas("Kapat")
                self.assertEqual(tasi.call_args_list, [mock.call(dosya)] if istenen else [])

    def test_vazgecilen_kurulumda_dosya_kalir(self):
        with mock.patch.object(kurucu, "kapaninca_kutuya_tasi") as tasi:
            self.pencere = kurucu.KurulumPenceresi(self.paket)
            self.bas("Vazgeç")
        tasi.assert_not_called()
        self.assertIsNone(kr.kurulum_dosyasi())

    def _kaldir_dugmesi(self):
        return next((w for w in self._hepsi() if isinstance(w, t.ctk.CTkButton) and w.cget("text") == "Kaldır"), None)

    def _hepsi(self):
        sira = [self.pencere]
        while sira:
            w = sira.pop()
            sira += w.winfo_children()
            yield w

    def _onayla(self):
        next(w for w in self._hepsi() if isinstance(w, t.ctk.CTkCheckBox)).toggle()

    def test_acik_oge_varken_kaldirilmaz(self):
        self.merkez.kayit.acildi("yok", self.x, kalici=False)
        self.ac("programi-kaldir")
        self.gorunur("Önce onları kilitle")
        self.assertIsNone(self._kaldir_dugmesi())

    def test_kaldirmadan_once_taranir_gosterilir_ve_onay_istenir(self):
        yaz(os.path.join(self.tmp, "Belgeler", "listede yok.pdf.kilit"))
        yaz(os.path.join(self.tmp, "AppData", "atlanir.kilit"))
        self.merkez.kayit.ekle([yaz(os.path.join(self.tmp, "listede.txt.kilit")), r"Q:\arsiv\uzak.zip.kilit"])
        with mock.patch.object(kr.Kurulum, "kaldir") as kaldir:
            self.pencere = self.merkez.istek("programi-kaldir")
            self.gorunur("Henüz hiçbir şey silinmedi")
            self.assertIsNone(self._kaldir_dugmesi())
            self.bekle(lambda: "3 kilitli öğe bulundu" in self.metinler())
            for ad in ("listede yok.pdf", "listede.txt", "uzak.zip"):
                self.gorunur(ad)
            self.bas("Kaldır")
            kaldir.assert_not_called()
            sira = [str(w) for w in self._hepsi() if isinstance(w, (t.ctk.CTkCheckBox, t.ctk.CTkButton))]
            ilk = str(self.pencere.tk_focusNext())
            self.assertTrue(ilk.startswith(next(s for s in sira if "checkbox" in s)), ilk)
            self._onayla()
            self.merkez.kayit.acildi("yok", self.x, kalici=False)
            self.bas("Kaldır")
            kaldir.assert_not_called()
            self.gorunur("Önce onları kilitle")
            self.merkez.kayit.acigi_unut(self.x)
            self.ac("programi-kaldir")
            self.bekle(lambda: self._kaldir_dugmesi())
            self._onayla()
            self.bas("Kaldır")
            kaldir.assert_called_once()
        self.gorunur("KilitKasa kaldırıldı")
        self.bas("Kapat")
        self.assertEqual(t.kok().pencereler(), [])

    def test_ayarlardan_yalnizca_kurulan_kopya_kaldirilir(self):
        self.ac(None)
        self.pencere.sayfa_ac("ayarlar")
        self.assertNotIn("Programı kaldır", self.metinler())
        with mock.patch.object(kr.Kurulum, "bu_kopya_mi", return_value=True):
            self.pencere.sayfa_ac("ayarlar")
        self.bas("Kaldır…")
        self.pencere = next(p for p in t.kok().pencereler() if isinstance(p, kurucu.KaldirmaPenceresi))
        self.bekle(lambda: "Kilitli dosya bulunamadı" in self.metinler())
        self._onayla()
        with mock.patch.object(kr.Kurulum, "kaldir"):
            self.bas("Kaldır")
        self.assertEqual(t.kok().pencereler(), [self.pencere])
