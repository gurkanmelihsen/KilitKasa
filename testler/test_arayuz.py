"""Pencereleri gerçekten açar; düğmeler yerine aynı işlevleri çağırır."""
import ctypes
import os
import shutil
import subprocess
import sys
import threading
import time
import weakref
from datetime import datetime, timedelta
from unittest import mock

from PIL import Image

from kilitkasa import dil, kabuk, kasa, nobetci as nb
from kilitkasa.arayuz import ana as ana_modulu, islem, merkez as mk, sifre as sifre_modulu, surukle, tema as t
from kilitkasa.arayuz.kilavuz import KILAVUZ_SURUMU
from kilitkasa.arayuz.kosullar import KOSUL_SURUMU
from kilitkasa.arayuz.merkez import Merkez
from kilitkasa.arayuz.sifre_gucu import sifre_gucu
from kilitkasa.gunluk import hata_kaydet
from kilitkasa.hatalar import YanlisSifre
from kilitkasa.hesap import SifreDeneyici
from kilitkasa.ingilizce import METINLER
from kilitkasa.kullanim import Kullanim
from kilitkasa.kuyruk import SecimKuyrugu
from kilitkasa.sifreleme import AnaAnahtar

from .ortak import GeciciOrtam, icerik, oku, ornek, yaz

ANA = "dogru-at-pil-zimba"
YENI = "bambaska-bir-cumle"
CEVAPLAR = ["Karabaş", "Ayşe Gül", "Menekşe Sokak"]


class SahteTepsi:
    """Testler kullanıcının görev çubuğuna simge koymasın diye."""

    def __init__(self, *_):
        self.bildirimler, self.menu = [], None

    def goster(self, _ipucu, menu):
        self.menu = menu

    def gizle(self):
        self.menu = None

    def bildirim(self, *bildirim):
        self.bildirimler.append(bildirim)

    def kapat(self):
        pass


class ArayuzOrtami(GeciciOrtam):
    def setUp(self):
        super().setUp()
        self.kullanim, self.hatalar = Kullanim.BEKLIYOR, []
        for yama in (mock.patch.object(t.Kok, "hata_goster", self.hatalar.append),
                     mock.patch.object(islem, "hedefi_goster"), mock.patch.object(islem, "yasak_mi", lambda y: None),
                     mock.patch.object(mk, "Tepsi", SahteTepsi), mock.patch.object(kabuk, "_oku", return_value=None),
                     mock.patch.object(nb, "_ADIM", 0.03), mock.patch.dict(nb.KAPANMA_BEKLEMESI, {False: 0.1, True: 0.1}),
                     mock.patch.object(nb.KullanimIzleyici, "bak", lambda _: self.kullanim)):
            yama.start()
            self.addCleanup(yama.stop)
        self.x = os.path.join(self.tmp, "x")
        yaz(os.path.join(self.x, "a.txt"), b"icerik")
        self.merkez, self.pencere = Merkez(), None
        self.merkez.ayarlar.yaz("kilavuz_surumu", KILAVUZ_SURUMU)
        self.merkez.ayarlar.yaz("kosul_surumu", KOSUL_SURUMU)
        self.addCleanup(self._kapat)

    def _kapat(self):
        self.merkez.nobetci.durdur()
        for pencere in t.kok().pencereler():
            pencere.destroy()
        t.kok().update()

    def ac(self, komut, *yollar):
        for pencere in t.kok().pencereler():
            pencere.destroy()
        self.pencere = self.merkez.istek(komut, yollar)
        self.dondur()

    def bekle(self, kosul, sure=10):
        bitis = time.monotonic() + sure
        while not kosul():
            self.assertLess(time.monotonic(), bitis, "zamanında olmadı: " + self.metinler())
            t.kok().update()
            for hata in self.hatalar:
                raise hata
            time.sleep(0.005)

    def dondur(self):
        self.bekle(lambda: not self.pencere.yasiyor_mu() or not (
            getattr(self.pencere, "_calisiyor", False) or t.kok().bekleyen_is_var_mi()))

    def metinler(self):
        return " ".join(self.etiketler())

    def etiketler(self):
        bulunan, sira = [], [self.pencere] if self.pencere and self.pencere.yasiyor_mu() else []
        while sira:
            w = sira.pop()
            sira += w.winfo_children()
            if w.winfo_class() == "Label":
                bulunan.append(str(w.cget("text")))
        return bulunan

    def bas(self, metin):
        """Penceredeki düğmeye yazısından bulup basar."""
        sira = [self.pencere]
        while sira:
            w = sira.pop(0)
            if isinstance(w, t.ctk.CTkButton) and w.cget("text") == metin:
                w.invoke()
                t.kok().update()
                return
            sira += w.winfo_children()
        self.fail(f"“{metin}” düğmesi yok: {self.metinler()}")

    def gorunur(self, metin):
        self.assertIn(metin, self.metinler())

    def sifre_gir(self, *sifreler, secenek=False):
        for kutu, sifre in zip(self.pencere.sifre_kutulari, sifreler):
            kutu.delete(0, "end")
            kutu.insert(0, sifre)
        self.pencere.ek_secim.set(secenek)
        self.pencere.onayla()
        self.dondur()

    def kurtarmayi_onayla(self):
        self.gorunur("Kurtarma anahtarın")
        metin = self.pencere.kurtarma_metni
        self.pencere._kapat_istegi()
        self.gorunur("Önce kaydettiğini işaretle")
        self.pencere.kurtarma_gorunumu.sakladim.set(True)
        self.pencere._kapat_istegi()
        self.dondur()
        return metin

    def hesap_kur(self):
        self.ac("sifre-kur")
        self.sifre_gir(ANA, ANA)
        return self.kurtarmayi_onayla()

    def kilitle(self, *yollar, sifre=ANA):
        self.ac("dosya", *yollar)
        self.sifre_gir(sifre)

    def acar_mi(self, kasa_yolu, sifre):
        try:
            return bool(SifreDeneyici(sifre).anahtarlar(kasa_yolu))
        except YanlisSifre:
            return False


class KilitlemeAcmaTestleri(ArayuzOrtami):
    def test_ilk_kilitleme_acma_ve_tekrar_kilitleme(self):
        self.ac("klasor", self.x)
        self.sifre_gir("kisa", "kisa")
        self.gorunur("en az 10")
        self.sifre_gir(ANA, ANA + "x")
        self.gorunur("aynı değil")
        self.sifre_gir(ANA, ANA)
        self.kurtarmayi_onayla()
        self.assertEqual(kasa.durum(self.x), "kilitli")
        self.assertEqual(self.merkez.kayit.mevcut(), ([self.kasasi(self.x)], []))
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir("yanlis")
        self.gorunur("Şifre yanlış")
        self.sifre_gir(ANA)
        self.gorunur("şu an açık")
        self.assertEqual(self.merkez.kayit.mevcut(), ([], [self.x]))
        self.ac("klasor", self.x)
        self.assertEqual(kasa.durum(self.x), "kilitli")
        self.ac("kaldir", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.assertEqual(icerik(self.x), {"a.txt": b"icerik"})
        self.assertEqual(self.merkez.kayit.mevcut(), ([], []))
        self.assertEqual(self.merkez.nobetci.ogeler(), [])

    def test_kilit_kaldirilinca_icerik_kendiliginden_acilmaz(self):
        self.hesap_kur()
        dosya = yaz(os.path.join(self.tmp, "belge.txt"), b"icerik")
        self.kilitle(self.x)
        self.kilitle(dosya)
        self.ac("kaldir", dosya + kasa.UZANTI)
        self.sifre_gir(ANA)
        self.gorunur("artık şifresiz")
        self.ac("klasor", self.x)
        self.bas("Kilidi kaldır")
        self.dondur()
        self.sifre_gir(ANA)
        self.gorunur("artık şifresiz")
        islem.hedefi_goster.assert_not_called()
        self.bas("Göster")
        islem.hedefi_goster.assert_called_once_with(self.x)
        self.assertFalse(self.pencere.yasiyor_mu())

    def test_gecici_acilan_icerik_gosterilir(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        islem.hedefi_goster.assert_called_once_with(self.x)

    def test_kapaninca_pencere_ve_kilit_kendiliginden_kapanir(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.kullanim = Kullanim.KULLANIMDA
        self.bekle(lambda: "Kapatınca kendiliğinden kilitlenir" in self.metinler())
        self.kullanim = Kullanim.BELIRSIZ
        self.bekle(lambda: "kapanış anlaşılamıyor" in self.metinler())
        self.kullanim = Kullanim.KAPANDI
        self.bekle(lambda: not self.pencere.yasiyor_mu())
        self.assertEqual(kasa.durum(self.x), "kilitli")

    def test_pencere_kapansa_da_izleme_surer(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.pencere._kapat_istegi()
        self.assertFalse(self.pencere.yasiyor_mu())
        self.merkez._tepsiyi_guncelle()
        self.assertEqual(self.merkez._tepsi.menu[0], (f"kilitle:{self.x}", "“x” öğesini kilitle"))
        self.assertFalse(self.merkez._bos_mu())
        self.merkez._tepsi_olayi("ekran_kilitlendi")
        self.bekle(lambda: self.merkez._tepsi.bildirimler)
        self.assertEqual(self.merkez._tepsi.bildirimler[0][0], "x kilitlendi")
        self.bekle(self.merkez._bos_mu)
        self.assertEqual(kasa.durum(self.x), "kilitli")

    def test_kapanista_ayara_gore_kilitlenir(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.assertEqual(self.merkez.kapanis_nedeni(), "")
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.merkez.ayarlar.yaz("kapanista_kilitle", False)
        self.assertEqual(self.merkez.kapanis_nedeni(), "")
        self.merkez.kapaniyor()
        self.assertEqual(kasa.durum(self.x), "acik")
        self.merkez.ayarlar.yaz("kapanista_kilitle", True)
        self.assertEqual(self.merkez.kapanis_nedeni(), "1 açık öğe kilitleniyor.")
        self.merkez.kapaniyor()
        self.assertEqual(kasa.durum(self.x), "kilitli")

    def test_coklu_secim_ve_farkli_sifreler(self):
        self.hesap_kur()
        dosyalar = [yaz(os.path.join(self.tmp, f"{i}.txt"), str(i).encode()) for i in range(4)]
        self.kilitle(*dosyalar)
        kasalar = [d + kasa.UZANTI for d in dosyalar]
        self.assertTrue(all(map(os.path.exists, kasalar)))
        kasa.yeniden_sifrele(kasalar[3], SifreDeneyici(ANA).anahtarlar(kasalar[3])[0], self.k)
        self.ac("ac", *kasalar)
        self.sifre_gir(ANA)
        self.gorunur("farklı bir şifreyle")
        self.sifre_gir("deneme-sifre")
        self.assertEqual([oku(d) for d in dosyalar], [b"0", b"1", b"2", b"3"])
        self.merkez.nobetci.kilitle()
        self.bekle(lambda: not self.merkez.nobetci.ogeler())
        self.assertEqual([self.acar_mi(k, ANA) for k in kasalar], [True, True, True, False])
        self.assertTrue(self.acar_mi(kasalar[3], "deneme-sifre"))

    def test_mesgul_dosya_pencerede_bildirilir(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        with open(os.path.join(self.x, "a.txt"), "rb"):
            self.ac("klasor", self.x)
            self.gorunur("Bazı öğeler kilitlenmedi")
            self.assertEqual(kasa.durum(self.x), "acik")
        self.pencere.kapanirken()
        self.gorunur("Orada kapatınca kilitlenecek")
        self.ac("klasor", self.x)
        self.assertEqual(kasa.durum(self.x), "kilitli")

    def test_adi_gizlenen_dosya_programda_gercek_adiyla_gorunur(self):
        self.hesap_kur()
        self.merkez.ayarlar.yaz("ad_gizle", True)
        dosya = yaz(os.path.join(self.tmp, "b", "maaş.pdf"))
        self.kilitle(dosya)
        (gizli,) = self.merkez.kayit.mevcut()[0]
        self.assertNotIn("maaş", gizli)
        self.ac(None)
        self.gorunur("maaş.pdf")
        self.gorunur("Kilitlendi: bugün")
        self.merkez.kayit.guncelle(lambda veri: veri["zamanlar"].clear())
        self.pencere._govde.izle()
        self.assertNotIn("Kilitlendi:", self.metinler())
        self.ac("ac", gizli)
        self.gorunur("“maaş.pdf” açılacak")
        self.sifre_gir(ANA)
        self.assertEqual(oku(dosya), b"veri")

    def test_sifreyi_hatirlama(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.assertIsNone(self.merkez.oturum.al())
        self.merkez.ayarlar.yaz("hatirla_dk", 5)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.ac("klasor", self.x)
        self.ac("ac", self.kasasi(self.x))
        self.gorunur("şu an açık")
        self.merkez.ekran_kilitlendi()
        self.bekle(lambda: not self.merkez.nobetci.ogeler())
        self.ac("ac", self.kasasi(self.x))
        self.gorunur("açılacak")

    def test_denetim(self):
        self.hesap_kur()
        dosya = yaz(os.path.join(self.tmp, "b.txt"))
        self.kilitle(dosya)
        self.ac("denetle", dosya + kasa.UZANTI)
        self.sifre_gir(ANA)
        self.gorunur("sağlam")
        ham = bytearray(oku(dosya + kasa.UZANTI))
        ham[-1] ^= 1
        yaz(dosya + kasa.UZANTI, bytes(ham))
        self.ac("denetle", dosya + kasa.UZANTI)
        self.sifre_gir(ANA)
        self.gorunur("Sorunlu kasa var")

    def test_sorunlu_sonuc_penceresi_kapanir(self):
        self.pencere = islem.IslemPenceresi(self.merkez)
        self.pencere.sonuc("Bazı öğeler kilitlenmedi", sorunlar=[("a.txt", "Dosya açık.")], tekrar=self.fail)
        self.pencere.update()
        self.pencere._kapat_istegi()
        self.assertFalse(self.pencere.yasiyor_mu())


class SifreAkisiTestleri(ArayuzOrtami):
    def setUp(self):
        super().setUp()
        self.metin = self.hesap_kur()
        self.kilitle(self.x)
        self.kasa = self.kasasi(self.x)

    def yeni_sifre(self, **secenek):
        self.sifre_gir(YENI, YENI, **secenek)

    def test_degistirme(self):
        self.ac("sifre-degistir")
        self.sifre_gir(ANA)
        self.gorunur("1 kasa")
        self.yeni_sifre()
        self.gorunur("Ana şifren değişti")
        self.assertEqual((self.acar_mi(self.kasa, YENI), self.acar_mi(self.kasa, ANA)), (True, False))

    def test_degistirme_acik_ve_takili_olmayan_kasalar(self):
        """2.0.0'da bu iki kasa uyarı olmadan eski şifrede kalıyordu."""
        usb = os.path.join(self.tmp, "usb")
        y = os.path.join(usb, "y")
        yaz(os.path.join(y, "b.txt"))
        self.kilitle(y)
        self.ac("ac", self.kasa)
        self.sifre_gir(ANA)
        os.rename(usb, usb + "_cikti")
        self.ac("sifre-degistir")
        self.sifre_gir(ANA)
        with mock.patch.object(type(self.merkez.kayit), "ulasilamayan", return_value=[self.kasasi(y)]):
            self.yeni_sifre()
        self.gorunur("eskisinde kaldı")
        os.rename(usb + "_cikti", usb)
        self.assertTrue(self.acar_mi(self.kasasi(y), YENI))
        self.merkez.yuvalari_yay()
        self.bekle(lambda: not self.acar_mi(self.kasasi(y), ANA))
        self.merkez.nobetci.kilitle()
        self.bekle(lambda: not self.merkez.nobetci.ogeler())
        self.assertEqual((self.acar_mi(self.kasa, YENI), self.acar_mi(self.kasa, ANA)), (True, False))

    def test_bastan_sifreleme(self):
        onceki = self.merkez.hesap.yuvalar().kimlik
        self.ac("ac", self.kasa)
        self.sifre_gir(ANA)
        self.ac("sifre-degistir")
        self.sifre_gir(ANA)
        self.yeni_sifre(secenek=True)
        self.gorunur("Önce açık öğeleri kilitle")
        self.merkez.nobetci.kilitle()
        self.bekle(lambda: not self.merkez.nobetci.ogeler())
        self.ac("sifre-degistir")
        self.sifre_gir(ANA)
        self.yeni_sifre(secenek=True)
        yeni_metin = self.kurtarmayi_onayla()
        self.gorunur("Ana şifren değişti")
        self.assertNotEqual(self.merkez.hesap.yuvalar().kimlik, onceki)
        self.assertEqual((self.acar_mi(self.kasa, YENI), self.acar_mi(self.kasa, ANA)), (True, False))
        with self.assertRaises(YanlisSifre):
            self.merkez.hesap.kurtarmayla_ac(self.metin)
        self.assertTrue(self.merkez.hesap.kurtarmayla_ac(yeni_metin))

    def test_eski_surum_kasasi_degistirmede_gecer(self):
        eski = os.path.join(self.tmp, "eski", kasa.KASA_ADI)
        yaz(eski, oku(ornek("v1_klasor.kilit")))
        self.merkez.hesap.olustur("ornek-sifre")
        self.merkez.kayit.ekle([eski])
        self.ac("sifre-degistir")
        self.sifre_gir("ornek-sifre")
        self.yeni_sifre()
        self.gorunur("Farklı bir şifreyle kilitli") if "Farklı" in self.metinler() else None
        self.assertTrue(self.acar_mi(eski, YENI))
        self.assertTrue(self.acar_mi(self.kasa, ANA))

    def unuttum(self, komut="ac", *yollar):
        self.ac(komut, *(yollar or [self.kasa]))
        dugme = next(w for w in self._dugmeler() if w.cget("text") == "Şifremi unuttum")
        dugme.invoke()
        self.gorunur("Şifreni mi unuttun")

    def _dugmeler(self):
        sira = [self.pencere]
        while sira:
            w = sira.pop()
            sira += w.winfo_children()
            if isinstance(w, sifre_modulu.ctk.CTkButton):
                yield w

    def test_kurtarma_anahtari_degistirmeden_sinanir(self):
        kayit = oku(self.merkez.hesap.yol)
        self.ac(None)
        self.pencere.sayfa_ac("ayarlar")
        self.bas("Sına…")
        self.pencere = next(p for p in t.kok().pencereler() if p is not self.pencere)
        baska = AnaAnahtar.uret(YENI).kurtarma_uret()[1]
        for yanlis, mesaj in (("", "Eksik ya da fazla harf"), (self.metin[:-1] + ("A" if self.metin[-1] != "A" else "B"), "bir harf yanlış"),
                              (baska, "uymuyor")):
            self.pencere.akis.kutu.delete(0, "end")
            self.pencere.akis.kutu.insert(0, yanlis)
            self.bas("Devam")
            self.dondur()
            self.gorunur(mesaj)
            self.assertEqual(self.pencere.akis.kutu.get(), yanlis)
        self.pencere.akis.kutu.delete(0, "end")
        self.pencere.akis.kutu.insert(0, self.metin.lower())
        self.bas("Devam")
        self.dondur()
        self.gorunur("Kurtarma anahtarın doğru")
        self.assertEqual(oku(self.merkez.hesap.yol), kayit)

    def test_kurtarma_anahtari_yokken_sina_dugmesi_cikmaz(self):
        with mock.patch.object(type(self.merkez.hesap), "kurtarma_var_mi", return_value=False):
            self.ac(None)
            self.pencere.sayfa_ac("ayarlar")
            self.assertNotIn("Sına…", [w.cget("text") for w in self._dugmeler()])

    def test_kurtarma_anahtariyla_acma(self):
        self.unuttum()
        akis = self.pencere.akis
        akis._anahtar_sor()
        akis._anahtarla_ac(self.metin[:-1] + ("A" if self.metin[-1] != "A" else "B"))
        self.dondur()
        self.gorunur("bir harf yanlış")
        akis._anahtarla_ac(self.metin.lower())
        self.dondur()
        self.yeni_sifre()
        self.gorunur("şu an açık")
        self.assertTrue(self.merkez.hesap.dogru_mu(YENI))
        self.assertFalse(self.merkez.hesap.dogru_mu(ANA))

    def test_kurtarma_baska_bilgisayarda(self):
        os.remove(self.merkez.hesap.yol)
        self.unuttum()
        self.pencere.akis._anahtarla_ac(self.metin)
        self.dondur()
        self.yeni_sifre()
        self.gorunur("şu an açık")
        self.assertTrue(self.merkez.hesap.dogru_mu(YENI))

    def test_guvenlik_sorulari(self):
        self.ac("sorular")
        self.sifre_gir(ANA)
        akis = self.pencere.akis
        for cevaplar in (["ab", "cd", "ef"], CEVAPLAR):
            for kutu, cevap in zip(akis.cevaplar, cevaplar):
                kutu.delete(0, "end")
                kutu.insert(0, cevap)
            akis._kaydet(self.merkez.hesap.ac(ANA))
            self.dondur()
            self.gorunur("en az 3 harf" if cevaplar[0] == "ab" else "soruların hazır")
        self.unuttum()
        akis = self.pencere.akis
        akis._sorulari_sor()
        self.gorunur(sifre_modulu.ORNEK_SORULAR[0])
        akis._cevapla(["karabaş", "yanlış cevap", "menekşe sokak"])
        self.dondur()
        self.gorunur("en az biri yanlış")
        akis._cevapla([c.upper() for c in CEVAPLAR])
        self.dondur()
        self.yeni_sifre()
        self.gorunur("şu an açık")
        self.assertTrue(self.merkez.hesap.dogru_mu(YENI))

    def test_sifirlama(self):
        self.unuttum("sifre-degistir")
        self.pencere.akis._hicbiri()
        self.gorunur("eski kasalar açılamaz")
        next(w for w in self._dugmeler() if w.cget("text") == "Yeni şifreyle başla").invoke()
        self.yeni_sifre()
        self.kurtarmayi_onayla()
        self.gorunur("Yeni ana şifren hazır")
        self.assertEqual((self.acar_mi(self.kasa, ANA), self.acar_mi(self.kasa, YENI)), (True, False))


class YedekliSifreDegisimi(ArayuzOrtami):
    def test_eski_sifreyi_bilen_yedekten_de_acamaz(self):
        self.hesap_kur()
        klasor = os.path.join(self.tmp, "yedekler")
        self.merkez.ayarlar.yaz("yedek_klasoru", klasor)
        self.kilitle(self.x)
        sahipsiz = os.path.join(klasor, "listede olmayan.kilit")
        shutil.copy(os.path.join(klasor, os.listdir(klasor)[0]), sahipsiz)
        self.ac("sifre-degistir")
        self.sifre_gir(ANA)
        self.sifre_gir(YENI, YENI, secenek=True)
        self.kurtarmayi_onayla()
        self.gorunur("Ana şifren değişti")
        kalanlar = [ad for ad in os.listdir(klasor) if self.acar_mi(os.path.join(klasor, ad), ANA)]
        self.assertEqual((kalanlar, len(os.listdir(klasor))), (["listede olmayan.kilit"], 2))
        self.assertIn("listede olmayan.kilit", self.uyari_kutusu())

    def uyari_kutusu(self):
        sira = [self.pencere]
        while sira:
            w = sira.pop()
            if isinstance(w, t.ctk.CTkTextbox):
                return w.get("1.0", "end")
            sira += w.winfo_children()
        return ""


class AnaPencereTestleri(ArayuzOrtami):
    def test_ilk_acilis(self):
        self.ac(None)
        self.gorunur("üç adım")
        self.pencere.islem("sifre-kur")
        ana, self.pencere = self.pencere, next(p for p in t.kok().pencereler() if p is not self.pencere)
        self.sifre_gir(ANA, ANA)
        self.kurtarmayi_onayla()
        self.pencere = ana
        self.bekle(lambda: "Kullanmaya başla" in self.metinler())
        ana._govde._bitir()
        self.gorunur("buraya bırak")
        self.ac(None)
        self.gorunur("buraya bırak")

    @staticmethod
    def _sahipsiz_isler():
        """İşlevi silinmiş ama hâlâ bekleyen işler."""
        tk = t.kok().tk
        isler = {is_: tk.splitlist(tk.splitlist(tk.call("after", "info", is_))[0])[0] for is_ in tk.splitlist(tk.call("after", "info"))}
        return {is_ for is_, komut in isler.items() if not tk.call("info", "commands", komut)}

    def test_kapanan_pencereden_bekleyen_is_kalmaz(self):
        onceki = self._sahipsiz_isler()
        pencere = t.Pencere("deneme")
        pencere.after(200, lambda: None)
        pencere.destroy()
        self.assertEqual(self._sahipsiz_isler() - onceki, set())

    def _kilavuzu_sifirla(self):
        self.merkez.ayarlar.yaz("kilavuz_surumu", 0)
        self.ac(None)

    def test_ilk_acilista_kilavuz_gelir_ve_kuruluma_gecer(self):
        self._kilavuzu_sifirla()
        self.gorunur("burası kullanım kılavuzu")
        self.assertEqual(self.pencere.title(), "Kullanım kılavuzu - KilitKasa")
        self.gorunur("1 / 9")
        self.bas("İleri")
        self.bas("Geri")
        self.gorunur("1 / 9")
        for baslik in ("Dosya kasaya girer", "Sürükle bırak", "Çift tıkla", "Ana şifren", "Seçim senin", "Ayrı bir yedek tut", ".kilit dosyasını silme",
                       "arka kapısı yok"):
            self.bas("İleri")
            self.gorunur(baslik)
        self.bas("Kuruluma geç")
        self.gorunur("üç adım")
        self.ac(None)
        self.gorunur("üç adım")

    def test_kilavuz_klavyeyle_gezilir_ve_gecilir(self):
        self._kilavuzu_sifirla()
        self.pencere.goster()
        for tus, sayfa in (("<Left>", "1 / 9"), ("<Right>", "2 / 9"), ("<Right>", "3 / 9"), ("<Down>", "3 / 9"), ("<Left>", "2 / 9")):
            self.pencere.event_generate(tus)
            self.gorunur(sayfa)
        self.pencere.event_generate("<Escape>")
        self.gorunur("üç adım")
        self.pencere.event_generate("<Escape>")
        self.pencere.event_generate("<Right>")
        self.gorunur("üç adım")

    def test_kilavuz_sonradan_dugmeyle_acilir(self):
        self.hesap_kur()
        self.ac(None)
        self.gorunur("buraya bırak")
        self.bas("Kılavuz")
        self.gorunur("1 / 9")
        self.bas("9.  Riskler")
        self.gorunur("9 / 9")
        self.bas("Geri")
        self.gorunur("8 / 9")
        self.bas("Kılavuzu geç")
        self.gorunur("buraya bırak")

    def test_acik_kalan_oge_varken_kilavuz_araya_girmez(self):
        self.hesap_kur()
        self.merkez.kayit.acildi("yok", self.x, kalici=False)
        self._kilavuzu_sifirla()
        self.gorunur("x açık")
        self.merkez.kayit.acigi_unut(self.x)
        self.ac(None)
        self.gorunur("Hoş geldin")

    def test_eski_kilavuzu_goren_yenisini_bir_kez_gorur(self):
        self.hesap_kur()
        self.merkez.ayarlar.yaz("kilavuz_surumu", KILAVUZ_SURUMU - 1)
        self.ac(None)
        self.gorunur("1 / 9")
        self.assertFalse(self.pencere._ayar_dugmesi.winfo_ismapped() or self.pencere._kilavuz_dugmesi.winfo_ismapped())
        self.bas("Kılavuzu geç")
        self.gorunur("buraya bırak")
        self.ac(None)
        self.gorunur("buraya bırak")

    def _yerlesim(self, *beklenen):
        """Pencerede yalnızca başlık ve açık sayfa durur; liste de kendi sayfasının dibine kadar uzanır."""
        t.kok().update()
        duran = [w for w in self.pencere.winfo_children() if w.winfo_manager()]
        self.assertEqual((len(duran), duran[-1]), (2, self.pencere._govde))
        for ad in beklenen:
            etiket = next(w for w in self._hepsi() if w.winfo_class() == "Label" and str(w.cget("text")) == ad)
            liste = self.pencere._govde._liste
            self.assertTrue(etiket.winfo_viewable())
            self.assertTrue(liste.winfo_rooty() <= etiket.winfo_rooty() <= liste.winfo_rooty() + liste.winfo_height() - 20)

    def _hepsi(self):
        sira = [self.pencere]
        while sira:
            w = sira.pop()
            sira += w.winfo_children()
            yield w

    def test_sayfa_ve_liste_degisince_eski_cerceve_kalmaz(self):
        self.hesap_kur()
        self.merkez.kayit.ekle([yaz(os.path.join(self.tmp, "bir.txt.kilit"))])
        self.ac(None)
        self.pencere.goster()
        self._yerlesim("bir.txt")
        for _ in range(2):
            self.bas("Ayarlar")
            self._yerlesim()
            self.bas("Geri")
            self._yerlesim("bir.txt")
        self.merkez.kayit.ekle([yaz(os.path.join(self.tmp, "iki.txt.kilit"))])
        self.pencere._govde.yenile()
        self._yerlesim("bir.txt", "iki.txt")
        self.assertEqual(len([w for w in self._hepsi() if isinstance(w, t.Kayan)]), 1)
        yedi = [yaz(os.path.join(self.tmp, f"{n}.txt.kilit")) for n in range(7)]
        self.merkez.kayit.ekle(yedi)
        self.pencere._govde.yenile()
        self.assertEqual(len([w for w in self.pencere._govde.winfo_children() if isinstance(w, t.Kayan)]), 1)

    def test_kaydirma_cubugu_tekerlek_ve_klavye(self):
        self.ac(None)
        self.pencere.sayfa_ac("ayarlar")
        self.pencere.goster()
        sayfa = self.pencere._govde
        for _ in range(20):
            t.kok().update()
            time.sleep(0.01)
        son, (ust, boy, yol) = sayfa._boylar()[2], sayfa._tutamak_yeri()
        sayfa._cubuk.event_generate("<Button-1>", x=5, y=int(ust + 5))
        t.kok().update()
        self.assertLess(sayfa._konum, 2, "tutunca zıplamamalı")
        with mock.patch.object(sayfa, "_ciz", wraps=sayfa._ciz) as ciz:
            for y in range(20):
                sayfa._cubuk.event_generate("<B1-Motion>", x=5, y=int(ust + 5 + y))
            sayfa._cubuk.event_generate("<B1-Motion>", x=5, y=int(ust + 5 + yol / 2))
            t.kok().update()
            self.assertLessEqual(ciz.call_count, 3, "biriken hareketler tek çizime inmeli")
        self.assertAlmostEqual(sayfa._konum, son / 2, delta=son * 0.03)
        sayfa.git(0)
        dugme = next(w for w in self._hepsi() if isinstance(w, t.ctk.CTkSegmentedButton) and "English" in w.cget("values"))
        dugme.event_generate("<MouseWheel>", delta=-120)
        self.bekle(lambda: sayfa._konum == sayfa._hedef > 0)
        sayfa.goster(dugme)
        self.assertGreater(sayfa._konum, son / 2)
        sayfa.tekerlek(-120000)
        self.pencere.sayfa_ac("kasalar")
        self.bekle(lambda: not self.hatalar)

    def test_liste_arama_ve_ayarlar(self):
        self.hesap_kur()
        yedekte = r"Q:\arsiv\uzak.pdf.kilit"
        self.merkez.kayit.ekle([yaz(os.path.join(self.tmp, "vergi.pdf.kilit")), yaz(os.path.join(self.tmp, "foto.png.kilit")),
                                yedekte])
        self.merkez.kayit.acildi("yok", self.x, kalici=False)
        self.ac(None)
        for metin in ("Kilitli (3)", "vergi.pdf", "Q: diski takılı değil", "x açık", "izlenmiyor"):
            self.gorunur(metin)
        self.pencere._govde._ara.insert(0, "FOTO")
        self.pencere._govde._guncelle()
        self.gorunur("foto.png")
        self.assertNotIn("vergi.pdf", self.metinler())
        self.pencere.sayfa_ac("ayarlar")
        self.gorunur("Var. Doğru sakladığını sına")
        self.assertNotIn("Kurtarma anahtarın yok", self.metinler())

    def test_ayarlar_windows_programlari_erken_sonlandiriyorsa_soyler(self):
        self.ac(None)
        for kayitlar, beklenen in (({}, None), ({"AutoEndTasks": "0", "HungAppTimeout": "4000"}, None), ({"AutoEndTasks": "1"}, 5),
                                   ({"AutoEndTasks": "1", "HungAppTimeout": "4000"}, 4),
                                   ({"AutoEndTasks": "1", "HungAppTimeout": "bozuk"}, 5)):
            with self.subTest(kayitlar), mock.patch.object(kabuk, "_oku", lambda _yol, ad="", k=kayitlar: k.get(ad)):
                self.assertEqual(kabuk.kapanis_siniri(), beklenen)
                self.pencere.sayfa_ac("ayarlar")
                self.assertEqual(f"yalnızca {beklenen} sn tanıyor" in self.metinler(), beklenen is not None)

    def test_canli_acik_oge(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.ac(None)
        self.bekle(lambda: "sonra." in self.metinler())
        self.pencere._govde._uzat(self.x)
        self.gorunur("59:5")
        self.pencere._govde._acigi_kilitle(self.x)
        self.bekle(lambda: "Kilitli (1)" in self.metinler())

    def test_kilidi_pencereden_kaldirma(self):
        self.hesap_kur()
        dosya = yaz(os.path.join(self.tmp, "b", "rapor.txt"), b"rapor")
        self.kilitle(dosya)
        self.ac(None)
        ana = self.pencere
        self.bas("Kilidi kaldır")
        self.pencere = next(p for p in t.kok().pencereler() if p is not ana)
        self.dondur()
        self.gorunur("“rapor.txt”: kilidi kaldır")
        self.sifre_gir(ANA)
        self.gorunur("artık şifresiz")
        self.assertEqual((oku(dosya), self.merkez.kayit.mevcut()), (b"rapor", ([], [])))
        self.assertEqual(os.listdir(os.path.dirname(dosya)), ["rapor.txt"])

    def test_acik_ogenin_kilidini_kaldirma(self):
        self.hesap_kur()
        self.kilitle(self.x)
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self.ac(None)
        self.bas("Kilidi kaldır")
        self.assertEqual((self.merkez.nobetci.ogeler(), self.merkez.kayit.mevcut()), ([], ([], [])))
        self.assertEqual(icerik(self.x), {"a.txt": b"icerik"})

    def test_kurtarma_anahtari_uyarisi(self):
        self.merkez.hesap.olustur(ANA)
        self.ac(None)
        self.gorunur("Kurtarma anahtarın yok")

    def test_surukle_birak(self):
        self.hesap_kur()
        self.ac(None)
        yollar = [os.path.join(self.x, "a.txt"), yaz(os.path.join(self.tmp, "türkçe ğ.txt"))]
        self._birak(yollar)
        self.bekle(lambda: len(t.kok().pencereler()) == 2)
        self.pencere = next(p for p in t.kok().pencereler() if p is not self.pencere)
        self.dondur()
        self.gorunur("2 öğe kilitlenecek")

    def _birak(self, yollar):
        """Explorer'ın gönderdiği WM_DROPFILES iletisini aynı yapıyla pencereye gönderir."""
        k32 = ctypes.WinDLL("kernel32")
        k32.GlobalAlloc.restype = k32.GlobalLock.restype = ctypes.c_void_p
        k32.GlobalLock.argtypes = k32.GlobalUnlock.argtypes = [ctypes.c_void_p]
        veri = (20).to_bytes(4, "little") + bytes(12) + (1).to_bytes(4, "little") + \
            ("\0".join(yollar) + "\0\0").encode("utf-16-le")
        bellek = k32.GlobalAlloc(0x42, len(veri))
        ctypes.memmove(k32.GlobalLock(bellek), veri, len(veri))
        k32.GlobalUnlock(bellek)
        surukle._u32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        surukle._u32.PostMessageW(int(self.pencere.wm_frame(), 16), 0x0233, bellek, 0)

    def test_pencereler_ana_dongude_gorunur_kalir(self):
        for komut, yollar in (("sifre-degistir", ()), ("klasor", [self.x]), (None, ())):
            pencere = self.merkez.istek(komut, yollar)
            gorunur = []
            t.kok().after(700, lambda: (gorunur.append(pencere.winfo_viewable()), t.kok().quit()))
            t.kok().mainloop()
            self.assertEqual(gorunur, [1])
            pencere.destroy()

    def test_gorev_cubugu_simgesi_tam_boyda(self):
        self.ac(None)
        self.pencere.goster()
        t.kok().update()
        u32, tutamac = ctypes.WinDLL("user32"), ctypes.c_void_p(int(self.pencere.wm_frame(), 16))
        u32.SendMessageW.restype = ctypes.c_void_p
        self.assertEqual(u32.SendMessageW(tutamac, 0x7F, ctypes.c_size_t(1), None), t.gorev_cubugu_simgesi(self.pencere))
        with Image.open(t.varlik("kilit.ico")) as simge:
            olcekler = (1, 1.25, 1.5, 1.75, 2, 2.5, 3)
            self.assertLessEqual({(round(n * o),) * 2 for o in olcekler for n in (16, 24)}, simge.info["sizes"])

    def test_metinler(self):
        self.assertEqual([ana_modulu.boyut_metni(b) for b in (0, 1500, 2_000_000, 240 * 1024 ** 2, 3 * 1024 ** 3)],
                         ["0 B", "1 KB", "1,9 MB", "240 MB", "3,0 GB"])
        anlar = [datetime.now().replace(hour=9, minute=5) - timedelta(gun) for gun in (0, 1, 5)]
        self.assertEqual([ana_modulu.zaman_metni(an.timestamp()) for an in anlar],
                         ["bugün 09.05", "dün 09.05", anlar[2].strftime("%d.%m.%Y 09.05")])
        self.assertEqual(ana_modulu.boyut_metni(1_600_000), "1,5 MB")
        self.assertEqual([islem.sure_metni(s) for s in (5, 90, 3700)], ["0:05", "1:30", "1 sa 1 dk"])
        dil.sec("en")
        self.addCleanup(dil.sec, "tr")
        self.assertEqual([ana_modulu.zaman_metni(an.timestamp()) for an in anlar[:2]], ["today 09:05", "yesterday 09:05"])
        self.assertEqual((ana_modulu.boyut_metni(1_600_000), islem.sure_metni(3900)), ("1.5 MB", "1 h 5 min"))


class IngilizceTesti(ArayuzOrtami):
    """Ana akışları İngilizce dolaşır; hiçbir pencerede Türkçe kalmamalı."""

    def setUp(self):
        super().setUp()
        self.addCleanup(dil.sec, "tr")

    def _hepsi_ingilizce(self, beklenen):
        self.gorunur(beklenen)
        turkce = [m for m in self.etiketler() if m != "Türkçe" and (set("çğıöşüÇĞİÖŞÜ") & set(m.replace(kasa.KASA_ADI, ""))
                                                                    or METINLER.get(m, m) != m)]
        self.assertEqual(turkce, [])

    def _dili_sec(self, ad):
        sira = [self.pencere]
        while sira:
            w = sira.pop()
            if isinstance(w, t.ctk.CTkSegmentedButton) and ad in w.cget("values"):
                w._buttons_dict[ad].invoke()
                t.kok().update()
                return
            sira += w.winfo_children()
        self.fail("dil seçicisi yok")

    def test_ayardan_secilir_ve_pencere_hemen_degisir(self):
        self.ac(None)
        self.pencere.sayfa_ac("ayarlar")
        with mock.patch.object(kabuk.SagTikMenusu, "kurulu_mu", return_value=True), \
                mock.patch.object(kabuk.SagTikMenusu, "kur") as kur:
            self._dili_sec("English")
            self._hepsi_ingilizce("Lock when closed")
            kur.assert_called_once()
        self.gorunur("Back")
        self.assertEqual(self.merkez.ayarlar.oku()["dil"], "en")
        self._dili_sec("Türkçe")
        self.gorunur("Kapatınca kilitle")

    def test_kilavuz(self):
        dil.sec("en")
        self.ac(None)
        self.pencere.sayfa_ac("kilavuz")
        for baslik in ("this is the user guide", "What does locking do?", "How do I lock something?", "How do I open it?",
                       "What must you not lose?", "Updates and the internet", "Safe use", "Common mistakes", "Risks"):
            self._hepsi_ingilizce(baslik)
            self.pencere._govde.ileri()

    def test_ana_akislar(self):
        dil.sec("en")
        self.ac(None)
        self._hepsi_ingilizce("Three steps")
        self.ac("sifre-kur")
        self._hepsi_ingilizce("Set your master password")
        self.sifre_gir(ANA, YENI)
        self._hepsi_ingilizce("do not match")
        self.sifre_gir(ANA, ANA)
        self._hepsi_ingilizce("Your recovery key")
        self.pencere.kurtarma_gorunumu.sakladim.set(True)
        self.pencere._kapat_istegi()
        self.dondur()
        self.ac("dosya", self.x)
        self._hepsi_ingilizce("Lock “x”")
        self.sifre_gir("yanlis-sifre")
        self._hepsi_ingilizce("Wrong password")
        self.sifre_gir(ANA)
        self._hepsi_ingilizce("“x” locked")
        self.ac("klasor", self.x)
        self._hepsi_ingilizce("Locked: “x”")
        self.ac("denetle", self.kasasi(self.x))
        self._hepsi_ingilizce("Check “x”")
        self.sifre_gir(ANA)
        self._hepsi_ingilizce("No damage: “x”")
        self.ac("kaldir", self.kasasi(self.x))
        self._hepsi_ingilizce("Remove the lock from “x”")
        self.bas("I forgot my password")
        self._hepsi_ingilizce("Choose what you have")
        self.ac("sorular")
        self.sifre_gir(ANA)
        self._hepsi_ingilizce("all 3 answers")
        self.ac("ac", self.kasasi(self.x))
        self.sifre_gir(ANA)
        self._hepsi_ingilizce("Open now: “x”")
        self.bekle(lambda: self.merkez._tepsiyi_guncelle() or self.merkez._tepsi.menu)
        self.assertEqual(self.merkez._tepsi.menu[0][1], "Lock “x”")
        self.ac(None)
        self.pencere.sayfa_ac("kasalar")
        self._hepsi_ingilizce("x is open")


class CopToplamaTesti(ArayuzOrtami):
    def test_tk_nesnesi_yalnizca_arayuzun_is_parcaciginda_silinir(self):
        """Arka planda silinirse arayüzü bekler; arayüz de o iş parçacığının kilidini bekliyorsa program donar."""
        silenler, nesneler = [], []
        deger = t.ctk.BooleanVar()
        deger.dongu = deger
        weakref.finalize(deger, lambda: silenler.append(threading.current_thread()))
        del deger
        arka = threading.Thread(target=lambda: nesneler.extend([] for _ in range(50_000)))
        arka.start()
        arka.join()
        self.bekle(lambda: silenler)
        self.assertEqual(silenler, [threading.main_thread()])


class YazmaTesti(ArayuzOrtami):
    def test_imlec_sifre_kutusunda_baslar_ve_guc_gostergesi_guncellenir(self):
        self.ac("klasor", self.x)
        kutu, bitis = self.pencere.sifre_kutulari[0], time.monotonic() + 0.3
        self.bekle(lambda: time.monotonic() > bitis)
        self.assertIs(self.pencere.focus_lastfor(), kutu._entry)
        kutu.insert(0, "yesil kedi balkonda uyur")
        kutu._entry.focus_force()
        self.pencere.update()
        kutu._entry.event_generate("<KeyRelease>", keysym="r")
        self.pencere.update()
        self.gorunur("Güçlü")


class KlavyeTesti(ArayuzOrtami):
    def test_kurtarma_ekrani_yalnizca_klavyeyle_gecilir(self):
        self.ac("sifre-kur")
        self.sifre_gir(ANA, ANA)
        self.pencere.focus_force()
        self.pencere.update()
        for _ in range(8):
            t.kok().focus_get().tk_focusNext().focus_force()
            self.pencere.update()
            if "checkbox" in str(t.kok().focus_get()):
                break
        t.kok().focus_get().event_generate("<space>")
        self.pencere.update()
        self.assertTrue(self.pencere.kurtarma_gorunumu.sakladim.get())
        t.kok().focus_get().event_generate("<Return>")
        self.pencere.update()
        self.assertFalse(self.pencere.yasiyor_mu())


class YardimciTestler(GeciciOrtam):
    KOK = r"Software\KilitKasaTest"

    def test_sag_tik_menusu(self):
        self.addCleanup(kabuk.anahtar_sil, self.KOK)
        menu = kabuk.SagTikMenusu(self.KOK)
        self.assertFalse(menu.kurulu_mu())
        menu.kur()
        self.assertTrue(menu.kurulu_mu())
        self.assertIn(' dosya "%1"', kabuk._oku(self.KOK + r"\*\shell\KilitKasa\command"))
        menu.kaldir()
        self.assertFalse(menu.kurulu_mu())
        self.assertIsNone(kabuk._oku(self.KOK + r"\.kilit"))

    def test_acilis_hatirlatmasi(self):
        self.addCleanup(kabuk.anahtar_sil, self.KOK)
        kayit = kabuk.AcilisHatirlatmasi(self.KOK + r"\Run")
        kayit.ayarla(True)
        self.assertTrue(kayit.acik_mi())
        kayit.ayarla(False)
        self.assertFalse(kayit.acik_mi())

    def test_kuyruk_her_yolu_tek_surece_verir(self):
        kod = "import sys;from kilitkasa.kuyruk import SecimKuyrugu;print('|'.join(SecimKuyrugu('dosya').topla(sys.argv[1])))"
        surecler = [subprocess.Popen([sys.executable, "-B", "-c", kod, f"yol{i}"], stdout=subprocess.PIPE, text=True)
                    for i in range(8)]
        ciktilar = [s.communicate(timeout=30)[0].strip() for s in surecler]
        toplanan = [yol for c in ciktilar if c for yol in c.split("|")]
        self.assertEqual(sorted(toplanan), [f"yol{i}" for i in range(8)])
        self.assertLess(len([c for c in ciktilar if c]), 8)

    @mock.patch.multiple("kilitkasa.kuyruk", SESSIZLIK_TEK=0.5, SESSIZLIK_COKLU=1.5)
    def test_kuyruk_tek_ogede_az_coklu_secimde_uzun_bekler(self):
        hazir, basladi = threading.Event(), time.monotonic()
        self.assertEqual(SecimKuyrugu("dosya").topla("tek", hazir.set), ["tek"])
        self.assertLess(time.monotonic() - basladi, 1.5)
        self.assertTrue(hazir.is_set())

        sonuclar, gecikmeler = [], {"bir": 0, "iki": 0.1, "uc": 1.1}

        def gonder(yol):
            time.sleep(gecikmeler[yol])
            sonuclar.append(SecimKuyrugu("dosya").topla(yol))
        kollar = [threading.Thread(target=gonder, args=(yol,)) for yol in gecikmeler]
        for kol in kollar:
            kol.start()
        for kol in kollar:
            kol.join()
        self.assertEqual(sorted(sonuclar), [[], [], ["bir", "iki", "uc"]])

    def test_hata_kaydi_dosya_adi_sizdirmaz(self):
        gizli = os.path.join(self.tmp, "-".join(("cok", "gizli", "ad")))
        try:
            open(gizli)
        except OSError as hata:
            hata_kaydet(hata)
        kayit = oku(os.path.join(self.tmp, "_veri", "hata.log"))
        self.assertIn(b"FileNotFoundError", kayit)
        self.assertNotIn(b"cok-gizli-ad", kayit)

    def test_sifre_gucu(self):
        self.assertEqual(sifre_gucu("kisa")[0], 0)
        self.assertEqual(sifre_gucu("1234567890")[0], 1)
        self.assertEqual(sifre_gucu("aaaaaaaaaaaaaaaa")[0], 1)
        self.assertEqual(sifre_gucu("yesil kedi balkonda uyur")[0], 3)
