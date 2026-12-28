"""Bu bilgisayardaki ana şifre: kurma, açma, değiştirme, kurtarma ve sıfırlama."""
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import unicodedata

from . import windows as win
from .depo import atomik_yaz, veri_klasoru
from .hatalar import KilitHatasi, YanlisSifre
from .kasa import baslik_oku, eski_anahtar
from .sifreleme import AnaAnahtar, EskiBaslik, Yuvalar, kurtarma_coz, scrypt_turet

EN_AZ_SIFRE = 10
SORU_SAYISI = 3
EN_AZ_CEVAP = 3
SORU_SCRYPT = (18, 8, 1)
# Bu dosyadaki ve sifreleme.py içindeki eski ad anahtar hesabına girer; değişirse var olan şifre ve kasalar açılmaz.
_SORU_EKI = b"KilitAraci guvenlik sorulari"


def cevap_sadelestir(cevap):
    """Büyük/küçük harf, aksan, noktalama ve boşluk farkları cevabı yanlış yapmaz."""
    sade = unicodedata.normalize("NFKD", cevap.replace("ı", "i").replace("İ", "i").casefold())
    return re.sub(r"[\W_]+", "", "".join(c for c in sade if not unicodedata.combining(c)))


class Hesap:
    """Ana anahtarın bu bilgisayardaki kaydı. Şifre, kurtarma anahtarı ve cevapların kendisi saklanmaz."""

    def __init__(self):
        self.yol = os.path.join(veri_klasoru(), "ana_sifre.json")

    def var_mi(self):
        return os.path.exists(self.yol)

    def _oku(self):
        try:
            with open(self.yol, encoding="utf-8") as f:
                kayit = json.load(f)
            if not isinstance(kayit, dict) or "dogrulayici" not in kayit:
                raise ValueError
            return kayit
        except (OSError, ValueError) as hata:
            raise KilitHatasi("Ana şifre kaydı okunamadı:\n{yol}", yol=self.yol) from hata

    def yuvalar(self):
        """Güncel sarılı anahtarlar; hesap yoksa, okunamıyorsa ya da henüz sürüm 1 ise None."""
        try:
            return self._yuvalar(self._oku()) if self.var_mi() else None
        except KilitHatasi:
            return None

    @staticmethod
    def _yuvalar(kayit):
        if "yuvalar" not in kayit:
            return None
        try:
            return Yuvalar.coz(bytes.fromhex(kayit["kimlik"]), bytes.fromhex(kayit["yuvalar"]))
        except (KeyError, TypeError, ValueError) as hata:
            raise KilitHatasi("Ana şifre kaydı bozuk.") from hata

    def _kaydet(self, ana, sifre_anahtari, sorular=None):
        tuz, params = ana.yuvalar.sifre_tuzu
        # tuz, params ve dogrulayici alanlarını sürüm 1 de okur; iki sürüm bir süre yan yana çalışabilir.
        atomik_yaz(self.yol, {"surum": 2, "kimlik": ana.kimlik.hex(), "yuvalar": ana.yuvalar.ham.hex(),
                              "sorular": sorular, "damga": ana.damga, "tuz": tuz.hex(),
                              "params": list(params), "dogrulayici": self._ozet(sifre_anahtari)})
        return ana

    @staticmethod
    def _ozet(sifre_anahtari):
        return hashlib.sha256(b"KilitAraci-ana-sifre\x00" + sifre_anahtari).hexdigest()

    def _guncelle(self, ana, **alanlar):
        with win.AdliKilit("hesap"):
            kayit = self._oku()
            kayit.update(yuvalar=ana.yuvalar.ham.hex(), damga=ana.damga, **alanlar)
            atomik_yaz(self.yol, kayit)
        return ana

    def olustur(self, sifre):
        """Yeni bir ana anahtar üretir; eski kaydın üzerine yazmaz, onu kenara alır."""
        ana = AnaAnahtar.uret(sifre)
        self._kenara_al()
        return self._kaydet(ana, scrypt_turet(sifre, *ana.yuvalar.sifre_tuzu))

    def _kenara_al(self):
        if self.var_mi():
            kok = os.path.join(os.path.dirname(self.yol), f"ana_sifre.eski-{time.strftime('%Y%m%d-%H%M%S')}")
            os.rename(self.yol, f"{kok}-{secrets.token_hex(2)}.json")

    def ac(self, sifre):
        """Şifreyi doğrulayıp ana anahtarı döndürür; sürüm 1 kaydını ilk girişte yeni yapıya geçirir."""
        kayit = self._oku()
        yuvalar = self._yuvalar(kayit)
        if yuvalar:
            return self.damgala(yuvalar.sifreyle_ac(scrypt_turet(sifre, *yuvalar.sifre_tuzu)))
        try:
            anahtar = scrypt_turet(sifre, bytes.fromhex(kayit["tuz"]), kayit["params"])
        except (KeyError, TypeError, ValueError) as hata:
            raise KilitHatasi("Ana şifre kaydı bozuk.") from hata
        if not hmac.compare_digest(self._ozet(anahtar), str(kayit["dogrulayici"])):
            raise YanlisSifre("Şifre yanlış.")
        ana = AnaAnahtar.uret(sifre)
        return self._kaydet(ana, scrypt_turet(sifre, *ana.yuvalar.sifre_tuzu))

    def dogru_mu(self, sifre):
        try:
            return bool(self.ac(sifre))
        except YanlisSifre:
            return False

    def sifre_degistir(self, ana, yeni):
        """Aynı ana anahtarı yeni şifreyle sarar; kurtarma anahtarı ve sorular geçerli kalır."""
        ana = ana.sifre_degistir(yeni)
        tuz, params = ana.yuvalar.sifre_tuzu
        if not self.var_mi():
            return self._kaydet(ana, scrypt_turet(yeni, tuz, params))
        return self._guncelle(ana, kimlik=ana.kimlik.hex(), surum=2, tuz=tuz.hex(), params=list(params),
                              dogrulayici=self._ozet(scrypt_turet(yeni, tuz, params)))

    def yerine_koy(self, ana, sifre):
        """Kaydı bütünüyle yeni bir ana anahtarla değiştirir; güvenlik soruları da düşer."""
        return self._kaydet(ana, scrypt_turet(sifre, *ana.yuvalar.sifre_tuzu))

    def damgala(self, ana):
        """Hesabın kendi yuvasından çıkan anahtarın damgasını, eski kayıtlarda yoksa ekler."""
        return ana if self._oku().get("damga") else self._guncelle(ana)

    def benim_mi(self, ana):
        """Anahtar gerçekten bu hesabın mı? Kimlik kasalarda açıkta durduğu için tek başına kanıt değildir."""
        yuvalar = self.yuvalar()
        if not yuvalar or yuvalar.kimlik != ana.kimlik:
            return False
        damga = self._oku().get("damga")
        return not damga or hmac.compare_digest(str(damga).encode(), ana.damga.encode())

    def taklidi_reddet(self, ana):
        """Hesabın kimliğini taşıyan ama başka anahtarla kilitlenmiş kasa açılmaz.

        Açılsaydı yeniden kilitlenirken hesabın yuvalarını alır, içeriği bir daha açılamazdı.
        """
        yuvalar = self.yuvalar()
        if yuvalar and yuvalar.kimlik == ana.kimlik and not self.benim_mi(ana):
            raise KilitHatasi("Bu kasa senin anahtarını taklit ediyor; başkası hazırlamış olabilir. Açılmadı.")
        return ana

    def guncel(self, ana):
        """Bellekteki anahtara hesabın son yuvalarını takar; öğe açıkken şifre değişmiş olabilir."""
        return AnaAnahtar(ana.ham, self.yuvalar()) if self.benim_mi(ana) else ana

    def kurtarma_var_mi(self):
        yuvalar = self.yuvalar()
        return bool(yuvalar and yuvalar.kurtarma_var_mi)

    def kurtarma_uret(self, ana):
        """Yeni kurtarma anahtarı üretip kaydeder; metni yalnızca bir kez, burada döner."""
        ana, metin = self.guncel(ana).kurtarma_uret()
        return self._guncelle(ana), metin

    def kurtarmayla_ac(self, metin):
        yuvalar = self.yuvalar()
        if not yuvalar:
            raise YanlisSifre("Bu bilgisayarda kurtarma anahtarı kurulmamış.")
        return yuvalar.kurtarmayla_ac(kurtarma_coz(metin))

    def sorular(self):
        """Kurulu güvenlik sorularının metinleri."""
        try:
            kayit = self._oku().get("sorular") if self.var_mi() else None
            return list(kayit["metinler"]) if kayit else []
        except (KilitHatasi, KeyError, TypeError):
            return []

    def sorulari_kur(self, ana, soru_cevaplar):
        """Cevaplarla sarılan anahtar yalnızca bu Windows hesabında çözülür, kasalara yazılmaz.

        Cevaplar tahmin edilebilir; kasa dosyasını kopyalayan biri onları deneyerek kasayı açamamalıdır.
        """
        sade = [cevap_sadelestir(cevap) for _, cevap in soru_cevaplar]
        if len(soru_cevaplar) != SORU_SAYISI or len({soru for soru, _ in soru_cevaplar}) != SORU_SAYISI:
            raise KilitHatasi("{sayi} farklı soru seç.", sayi=SORU_SAYISI)
        if any(len(c) < EN_AZ_CEVAP for c in sade):
            raise KilitHatasi("Her cevap en az {en_az} harf ya da rakam içermeli.", en_az=EN_AZ_CEVAP)
        if len(set(sade)) != SORU_SAYISI:
            raise KilitHatasi("Cevaplar birbirinden farklı olmalı.")
        ana, tuz = self.guncel(ana), secrets.token_bytes(16)
        kapali = win.hesaba_kilitle(self._cevap_yuvasi(ana, sade, tuz), _SORU_EKI + ana.kimlik)
        return self._guncelle(ana, sorular={"metinler": [soru for soru, _ in soru_cevaplar], "tuz": tuz.hex(),
                                            "params": list(SORU_SCRYPT), "kapali": kapali.hex()})

    @staticmethod
    def _cevap_yuvasi(ana, sade, tuz):
        bos = Yuvalar(ana.kimlik, b"")
        return bos.sifre_koy(ana.ham, scrypt_turet("\n".join(sade), tuz, SORU_SCRYPT), tuz, SORU_SCRYPT).sifre

    def sorulari_kaldir(self):
        with win.AdliKilit("hesap"):
            kayit = self._oku()
            kayit["sorular"] = None
            atomik_yaz(self.yol, kayit)

    def sorularla_ac(self, cevaplar):
        kayit, yuvalar = self._oku(), self.yuvalar()
        try:
            soru = kayit["sorular"]
            tuz, params, kapali = bytes.fromhex(soru["tuz"]), tuple(soru["params"]), bytes.fromhex(soru["kapali"])
        except (KeyError, TypeError, ValueError):
            raise KilitHatasi("Güvenlik soruları kurulmamış.") from None
        try:
            yuva = win.hesaptan_coz(kapali, _SORU_EKI + yuvalar.kimlik)
        except OSError:
            raise KilitHatasi("Güvenlik soruları yalnızca kurulduğu Windows hesabında çalışır. "
                              "Kurtarma anahtarını kullan.") from None
        anahtar = scrypt_turet("\n".join(map(cevap_sadelestir, cevaplar)), tuz, params)
        try:
            ana = Yuvalar(yuvalar.kimlik, yuva).sifreyle_ac(anahtar)
        except YanlisSifre:
            raise YanlisSifre("Cevaplardan en az biri yanlış.") from None
        return AnaAnahtar(ana.ham, yuvalar)


class SifreDeneyici:
    """Bir şifreyi kasalarda dener. Aynı ana anahtarı kullanan kasalar için scrypt bir kez çalışır."""

    def __init__(self, sifre, hesap=None):
        self._sifre, self._hesap = sifre, hesap or Hesap()
        self._acilanlar, self._yanlislar, self._yeni = {}, set(), None

    def anahtarlar(self, kasa):
        """(kasayı açan anahtar, yeniden kilitlerken kullanılacak ana anahtar) ya da YanlisSifre."""
        baslik = baslik_oku(kasa)
        if isinstance(baslik, EskiBaslik):
            return eski_anahtar(kasa, self._sifre), self._yenisi()
        hesap = self._hesap.yuvalar()
        if hesap and hesap.kimlik == baslik.kimlik:
            ana = self._yuvayla(hesap)
            if ana:
                self._hesap.damgala(ana)
            else:
                ana = self._yuvayla(baslik.yuvalar)
                ana = ana and self._hesap.guncel(self._hesap.taklidi_reddet(ana))
        else:
            ana = self._yuvayla(baslik.yuvalar)
        if not ana:
            raise YanlisSifre("Şifre yanlış.")
        return ana, ana

    def _yuvayla(self, yuvalar):
        yuva = yuvalar.sifre
        if yuva not in self._acilanlar and yuva not in self._yanlislar:
            try:
                self._acilanlar[yuva] = yuvalar.sifreyle_ac(scrypt_turet(self._sifre, *yuvalar.sifre_tuzu))
            except YanlisSifre:
                self._yanlislar.add(yuva)
        ana = self._acilanlar.get(yuva)
        return ana and AnaAnahtar(ana.ham, yuvalar)

    def _yenisi(self):
        """Sürüm 1 kasası yeniden kilitlenirken: şifre ana şifreyse hesabın anahtarı, değilse yeni bir anahtar."""
        if not self._yeni:
            try:
                self._yeni = self._hesap.ac(self._sifre) if self._hesap.var_mi() else None
            except KilitHatasi:
                pass
            self._yeni = self._yeni or AnaAnahtar.uret(self._sifre)
        return self._yeni


class AnahtarDeneyici:
    """Eldeki ana anahtarı (oturumdan ya da kurtarmadan gelen) kasalarda dener."""

    def __init__(self, ana):
        self._ana = ana

    def anahtarlar(self, kasa):
        if not self._ana.uyar_mi(baslik_oku(kasa)):
            raise YanlisSifre("Bu kasa farklı bir şifreyle kilitlenmiş.")
        return self._ana, self._ana


class KurtarmaDeneyici:
    """Kurtarma metnini kasanın kendi yuvasında dener; hesabı olmayan bilgisayarda da çalışır."""

    def __init__(self, metin, hesap=None):
        self._gizli, self._hesap = kurtarma_coz(metin), hesap or Hesap()

    def anahtarlar(self, kasa):
        baslik = baslik_oku(kasa)
        if isinstance(baslik, EskiBaslik):
            raise YanlisSifre("Bu kasa eski sürümle kilitlenmiş; yalnızca şifresiyle açılır.")
        ana = self._hesap.taklidi_reddet(baslik.yuvalar.kurtarmayla_ac(self._gizli))
        return ana, ana
