"""Kasa işlemleri: kilitleme, açma, denetleme, anahtar yenileme ve yarım kalan işleri kurtarma.

Orijinaller, şifreli kopya diskten okunup doğrulanmadan ve bu sırada
değişmedikleri görülmeden silinmez. Her adım yarıda kesilebilir; `kurtar`
kalan geçici adlardan hangi adımda kalındığını anlar.

Geçici olarak açılan kasa silinmez, gizli `.kilit-sakla-…` adıyla kenarda durur.
İçerik değişmeden kapanırsa yeniden şifrelemek yerine o kopya geri konur.
"""
import base64
import io
import json
import os
import re
import secrets
import shutil
import stat
import tarfile
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from . import windows as win
from .dil import cevir, isaret
from .hatalar import Degisti, KilitHatasi, Kullanimda, YanlisSifre
from .sifreleme import (AnaAnahtar, PARCA, TUR_DOSYA, TUR_KLASOR, ArkadaOzet, Baslik, CozenOkuyucu, EskiAnahtar,
                        EskiBaslik, SifreliYazici, parcalari_coz)
from .yasaklar import yasak_mi

UZANTI = ".kilit"
_MESGUL_DENEMESI = 5
KASA_ADI = "KİLİTLİ.kilit"
META_ADI = "kilit-meta.json"
ICERIK = "icerik/"
TAMAM_ADI = "tamam.json"
BOS_ALAN_PAYI = 32 * 1024 * 1024
KUCUK_DOSYA = 256 * 1024
OKUYUCU_SAYISI = 8
AKIS_SINIRI = 1024 * 1024
INDIRILME_ISARETI = "Zone.Identifier"
_GECICI = re.compile(r"\.kilit-(yaz|ac|sil|sakla)-[0-9a-f]{8}(?:~(.+))?", re.DOTALL)

SIMGE = os.path.expandvars(r"%SystemRoot%\System32\shell32.dll") + ",47"
# Eski adla kalır; değişirse önceden kilitlenmiş klasörlerin simge dosyası tanınmaz.
INI_IMZA = "; KilitAraci kilit simgesi"


@dataclass(frozen=True)
class Oge:
    yol: str
    ad: str
    st: os.stat_result

    @property
    def klasor_mu(self):
        return stat.S_ISDIR(self.st.st_mode)

    @property
    def iz(self):
        """İçerik değişince değişen değerler; klasör tarihleri taşımadan etkilendiği için sayılmaz."""
        return None if self.klasor_mu else (self.st.st_size, self.st.st_mtime_ns)


def _gecici_ad(tur, ek=""):
    return f".kilit-{tur}-{secrets.token_hex(4)}" + (f"~{ek}" if ek else "")


def _bos_ad(dizin, ad):
    kok, uzanti = os.path.splitext(ad)
    aday, sira = ad, 2
    while os.path.lexists(os.path.join(dizin, aday)):
        aday, sira = f"{kok} ({sira}){uzanti}", sira + 1
    return aday


def _gez(yol, ad):
    try:
        st = os.lstat(yol)
        if st.st_file_attributes & win.YENIDEN_AYRISTIRMA:
            raise KilitHatasi("Bağlantı ya da yalnızca bulutta duran öğe kilitlenemez:\n{yol}", yol=win.kisa_yol(yol))
        yield Oge(yol, ad, st)
        if stat.S_ISDIR(st.st_mode):
            for alt in sorted(os.listdir(yol)):
                yield from _gez(os.path.join(yol, alt), f"{ad}/{alt}")
    except FileNotFoundError:
        raise Degisti("Öğe kilitlenirken değişti. Hiçbir şey silinmedi.") from None


def _toplam_boyut(ogeler):
    return sum(o.st.st_size for o in ogeler if not o.klasor_mu)


def _yer_kontrol(dizin, gereken):
    if shutil.disk_usage(dizin).free < gereken + BOS_ALAN_PAYI:
        raise KilitHatasi("Diskte yeterli boş yer yok. Bu işlem için geçici olarak yaklaşık {boyut} GB gerekiyor.",
                          boyut=f"{(gereken + BOS_ALAN_PAYI) / 1024 ** 3:.1f}")


class KlasorSimgesi:
    """Kilitli klasörün Explorer'da kilit simgesiyle görünmesini sağlayan desktop.ini."""

    def __init__(self, klasor):
        self.klasor = klasor
        self.yol = os.path.join(klasor, "desktop.ini")

    def bizim_mi(self):
        try:
            with open(self.yol, "rb") as f:
                ham = f.read(4096)
            return INI_IMZA in (ham.decode("utf-16") if ham[:2] == b"\xff\xfe" else ham.decode("utf-8", "ignore"))
        except (OSError, UnicodeDecodeError):
            return False

    def koy(self, kok_bilgi):
        """Değişim tarihi 'şimdi' olur; yoksa Explorer eski resim önizlemesini göstermeyi sürdürür."""
        try:
            if not os.path.exists(self.yol):
                with open(self.yol, "w", encoding="utf-16", newline="") as f:
                    f.write(f"[.ShellClassInfo]\r\nIconResource={SIMGE}\r\n"
                            f"InfoTip={cevir('Kilitli (KilitKasa)')}\r\n{INI_IMZA}\r\n")
                win.ozellik_yaz(self.yol, win.GIZLI | win.SISTEM)
        except OSError:
            pass
        simdi = time.time_ns()
        win.bilgi_uygula(self.klasor, [kok_bilgi[0], simdi, simdi, kok_bilgi[3] | win.SALT_OKUNUR])
        win.kabuga_bildir(self.klasor)

    def kaldir(self):
        if self.bizim_mi():
            win.ozellik_yaz(self.yol, win.NORMAL)
            os.remove(self.yol)


def _ust_duzey(klasor):
    simge = KlasorSimgesi(klasor)
    return [ad for ad in sorted(os.listdir(klasor))
            if ad != KASA_ADI and not _GECICI.fullmatch(ad)
            and not (ad.lower() == "desktop.ini" and simge.bizim_mi())]


def kasa_yolu(hedef):
    hedef = os.path.abspath(hedef)
    return os.path.join(hedef, KASA_ADI) if os.path.isdir(hedef) else hedef + UZANTI


def durum(klasor):
    """'acik', 'kilitli' ya da kilitlendikten sonra dosya eklenmişse 'kilitli_ekli'."""
    klasor = win.uzun_yol(klasor)
    if not os.path.exists(os.path.join(klasor, KASA_ADI)):
        return "acik"
    return "kilitli_ekli" if _ust_duzey(klasor) else "kilitli"


def baslik_oku(kasa):
    with open(win.uzun_yol(kasa), "rb") as f:
        return Baslik.oku(f)


def eski_anahtar(kasa, sifre):
    """Sürüm 1 kasasında şifreyi ilk parçayla doğrular; uymazsa YanlisSifre."""
    with open(win.uzun_yol(kasa), "rb") as f:
        baslik = Baslik.oku(f)
        anahtar = EskiAnahtar.turet(sifre, baslik)
        next(parcalari_coz(f, anahtar, baslik))
    return anahtar


def _anahtari_dogrula(baslik, anahtar):
    if not anahtar.uyar_mi(baslik):
        raise YanlisSifre("Bu anahtar bu kasaya ait değil.")


def _yazilani_dogrula(yol, anahtar, ozet, bildir):
    with open(yol, "rb") as f, ArkadaOzet() as okunan:
        for parca in parcalari_coz(f, anahtar, Baslik.oku(f)):
            okunan.ekle(parca)
            bildir(len(parca))
        ayni_mi = okunan.sonuc() == ozet
    if not ayni_mi:
        raise KilitHatasi("Yazılan kasa doğrulanamadı. Hiçbir şey silinmedi.")


class _Sayac:
    """Bayt bazlı ilerleme; geri çağrı Iptal fırlatarak işlemi durdurabilir."""

    def __init__(self, geri_cagri, toplam):
        self._cagri, self._toplam, self._yapilan = geri_cagri, max(toplam, 1), 0

    def __call__(self, bayt):
        self._yapilan += bayt
        if self._cagri:
            self._cagri(min(self._yapilan / self._toplam, 1.0))


def _oku(yol):
    with open(yol, "rb") as f:
        return f.read()


def _onden_okuyarak(ogeler):
    """(öğe, küçük dosyanın içeriğini veren iş ya da None) çiftlerini sırayla verir.

    Virüs tarayıcı her yeni dosyayı ilk açılışta tarar; küçük dosyalar bu yüzden birkaç koldan okunur.
    """
    with ThreadPoolExecutor(OKUYUCU_SAYISI) as okuyucular:
        bekleyen = deque()
        try:
            for oge in ogeler:
                kucuk = not oge.klasor_mu and oge.st.st_size <= KUCUK_DOSYA
                bekleyen.append((oge, okuyucular.submit(_oku, oge.yol) if kucuk else None))
                if len(bekleyen) > 4 * OKUYUCU_SAYISI:
                    yield bekleyen.popleft()
            while bekleyen:
                yield bekleyen.popleft()
        finally:
            okuyucular.shutdown(wait=True, cancel_futures=True)


def _akislari_oku(oge):
    """Öğeye bağlı ek veri akışları. Kasaya sığmayacak kadar büyükse, sessizce kaybolmasın diye kilitleme durur."""
    boylar = win.ek_akislar(oge.yol)
    if sum(boylar.values()) > AKIS_SINIRI:
        raise KilitHatasi("“{ad}” öğesine bağlı büyük bir ek veri var ({akislar}) ve kasaya konamıyor. Hiçbir şey silinmedi.",
                          ad=os.path.basename(oge.yol), akislar=", ".join(boylar))
    return {ad: base64.b64encode(_oku(f"{oge.yol}:{ad}")).decode("ascii") for ad in boylar}


def _akislari_yaz(yol, akislar):
    for ad, veri in akislar.items():
        if not ad or any(c in ad for c in '\\/:\0'):
            raise KilitHatasi("Kasa beklenmedik bir yol içeriyor; açılmadı.")
        try:
            with open(f"{yol}:{ad}", "wb") as f:
                f.write(base64.b64decode(veri))
        except OSError:
            # FAT ve exFAT disklerde ek akış yoktur; dosyanın kendisi yine eksiksizdir.
            return


def _disaridaki_baglar(ogeler):
    """Kilitlenen dosyaların başka yerlerdeki sabit bağları; içerik oralarda şifresiz durmaya devam eder."""
    dosyalar, sonuc = {}, []
    for oge in ogeler:
        if not oge.klasor_mu and oge.st.st_nlink > 1:
            dosyalar.setdefault((oge.st.st_dev, oge.st.st_ino), []).append(oge)
    for ayni in dosyalar.values():
        if ayni[0].st.st_nlink > len(ayni):
            icerdeki = {os.path.normcase(os.path.realpath(win.kisa_yol(o.yol))) for o in ayni}
            disarida = [ad for ad in win.sabit_baglar(ayni[0].yol) if os.path.normcase(ad) not in icerdeki]
            sonuc += disarida or [cevir("{ad} (başka bir klasördeki eşi; yeri bulunamadı)", ad=os.path.basename(ayni[0].yol))]
    return sorted(sonuc)


class _SayanDosya:
    def __init__(self, f, bildir):
        self._f, self._bildir = f, bildir

    def read(self, n=-1):
        veri = self._f.read(n)
        self._bildir(len(veri))
        return veri


@dataclass(frozen=True)
class Saklanan:
    """Açılan kasanın kenarda duran şifreli kopyası ve açıldığı andaki içeriğin izi."""

    yol: str
    izler: dict

    def ayni_mi(self, ogeler):
        return os.path.exists(self.yol) and {o.ad: _derin_iz(o) for o in ogeler} == self.izler

    def sil(self):
        win.sil(self.yol)


def _derin_iz(oge):
    """Boyut ve değişim tarihine NTFS'in kendi değişim damgasını ekler; tarihi geri alan programlar da yakalanır."""
    return None if oge.klasor_mu else (*oge.iz, win.degisim_damgasi(oge.yol))


def _saklananlar(dizin, dosya_adi):
    """Bu hedefe ait saklanan kopyalar; dosya_adi klasör kasasında boştur."""
    eslesmeler = [(ad, _GECICI.fullmatch(ad)) for ad in os.listdir(dizin)]
    return [os.path.join(dizin, ad) for ad, e in eslesmeler if e and e[1] == "sakla" and (e[2] or "") == dosya_adi]


class Kilitleme:
    """Bir dosyayı ya da klasörün içeriğini kasaya koyar."""

    def __init__(self, hedef, anahtar, ilerleme=None, saklanan=None):
        self.saklanan = saklanan
        self.hedef = win.uzun_yol(hedef)
        self.anahtar, self.ilerleme = anahtar, ilerleme
        self.klasor_mu = os.path.isdir(self.hedef)
        self.dizin = self.hedef if self.klasor_mu else os.path.dirname(self.hedef)
        self.ek = "" if self.klasor_mu else os.path.basename(self.hedef)

    def calistir(self):
        """Diskte şifresiz kalan kopyaların listesini döndürür: silinemeyenler ve başka yerdeki sabit bağlar."""
        with win.AdliKilit.dizin(self.dizin):
            self._on_kontrol()
            kasa = kasa_yolu(self.hedef)
            kok_bilgi = win.bilgi_al(os.stat(self.hedef)) if self.klasor_mu else None
            ust_adlar = _ust_duzey(self.hedef) if self.klasor_mu else [os.path.basename(self.hedef)]
            ogeler = self._listele(self.dizin, ust_adlar)
            self._mesgulse_dur(ogeler)
            baglar = _disaridaki_baglar(ogeler)
            gecici = os.path.join(self.dizin, _gecici_ad("yaz", self.ek))
            saklananlar = _saklananlar(self.dizin, self.ek)
            try:
                if not self._saklanani_koy(gecici, ogeler):
                    self._yer_ac(ogeler, saklananlar)
                    self._yaz(gecici, ogeler, kok_bilgi)
                kenar = self._degistir(gecici, kasa, ust_adlar, ogeler)
            except BaseException:
                win.sil(gecici)
                raise
            kalan = [win.kisa_yol(p) for p in win.sil(kenar)]
            for eski in saklananlar:
                win.sil(eski)
            if self.klasor_mu:
                KlasorSimgesi(self.hedef).koy(kok_bilgi)
            return kalan + baglar

    def _saklanani_koy(self, gecici, ogeler):
        """İçerik hiç değişmediyse saklanan kasayı, güncel anahtar yuvalarıyla, yazılmış kasanın yerine koyar."""
        if not self.saklanan or not self.saklanan.ayni_mi(ogeler):
            return False
        baslik = baslik_oku(self.saklanan.yol)
        if not isinstance(self.anahtar, AnaAnahtar) or not self.anahtar.uyar_mi(baslik):
            return False
        try:
            self._saklanani_dogrula(baslik)
        except KilitHatasi:
            return False
        win.sabirla(os.rename, self.saklanan.yol, gecici)
        with open(gecici, "r+b") as f:
            baslik.yuvalari_yaz(f, self.anahtar.yuvalar, _diske_indir)
        os.utime(gecici)
        return True

    def _saklanani_dogrula(self, baslik):
        bildir = _Sayac(self.ilerleme, os.path.getsize(self.saklanan.yol))
        with open(self.saklanan.yol, "rb") as f:
            Baslik.oku(f)
            for parca in parcalari_coz(f, self.anahtar, baslik):
                bildir(len(parca))

    def _yer_ac(self, ogeler, saklananlar):
        """Yer darsa içeriği değişmiş eski kopyalardan vazgeçer; yoksa öğe hiç kilitlenemezdi."""
        try:
            _yer_kontrol(self.dizin, _toplam_boyut(ogeler))
        except KilitHatasi:
            for eski in saklananlar:
                win.sil(eski)

    def _on_kontrol(self):
        gorunen = win.kisa_yol(self.hedef)
        if not os.path.exists(self.hedef):
            raise KilitHatasi("Bulunamadı:\n{yol}", yol=gorunen)
        neden = yasak_mi(gorunen)
        if neden:
            raise KilitHatasi(neden)
        if not self.klasor_mu and self.hedef.lower().endswith(UZANTI):
            raise KilitHatasi("Bu zaten kilitli bir dosya.")
        _kurtar(self.dizin)
        if os.path.exists(kasa_yolu(self.hedef)):
            raise KilitHatasi(isaret("Bu klasör zaten kilitli.") if self.klasor_mu
                              else isaret("Bu dosyanın yanında zaten kilitli bir kopyası var."))

    @staticmethod
    def _mesgulse_dur(ogeler):
        """Açık dosya sonunda taşınamaz; bu, bütün içerik şifrelendikten sonra değil baştan anlaşılsın."""
        try:
            for oge in ogeler:
                if not oge.klasor_mu:
                    win.sabirla(win.tutan_yoksa_gec, oge.yol, deneme=_MESGUL_DENEMESI)
        except OSError:
            raise Kullanimda("Bir dosya başka bir programda açık. Kapatıp tekrar dene. "
                             "Hiçbir şey silinmedi.") from None

    @staticmethod
    def _listele(dizin, ust_adlar):
        return [oge for ad in ust_adlar for oge in _gez(os.path.join(dizin, ad), ICERIK + ad)]

    def _yaz(self, gecici, ogeler, kok_bilgi):
        toplam = _toplam_boyut(ogeler)
        _yer_kontrol(self.dizin, toplam)
        bildir = _Sayac(self.ilerleme, 2 * toplam)
        baslik = Baslik.yeni(TUR_KLASOR if self.klasor_mu else TUR_DOSYA, self.anahtar)
        with open(gecici, "wb") as f, SifreliYazici(f, self.anahtar, baslik) as yazici:
            win.gizle(gecici)
            with tarfile.open(fileobj=yazici, mode="w", format=tarfile.PAX_FORMAT, dereference=True,
                              copybufsize=PARCA) as t:
                for oge, okuma in _onden_okuyarak(ogeler):
                    self._oge_ekle(t, oge, okuma, bildir)
                self._meta_ekle(t, ogeler, kok_bilgi)
            ozet = yazici.bitir()
            _diske_indir(f)
        _yazilani_dogrula(gecici, self.anahtar, ozet, bildir)

    @staticmethod
    def _oge_ekle(t, oge, okuma, bildir):
        kayit = t.gettarinfo(oge.yol, arcname=oge.ad)
        if oge.klasor_mu:
            t.addfile(kayit)
            return
        try:
            with io.BytesIO(okuma.result()) if okuma else open(oge.yol, "rb") as f:
                kayit.size = oge.st.st_size
                t.addfile(kayit, _SayanDosya(f, bildir))
        except PermissionError:
            raise Kullanimda("“{ad}” okunamadı; başka bir programda açık olabilir. Hiçbir şey silinmedi.",
                             ad=os.path.basename(oge.yol)) from None
        except OSError as hata:
            if "end of data" in str(hata):
                raise Degisti("Dosya kilitlenirken değişti. Hiçbir şey silinmedi.") from None
            raise

    def _meta_ekle(self, t, ogeler, kok_bilgi):
        meta = {"surum": 1, "tur": "klasor" if self.klasor_mu else "dosya", "kok": kok_bilgi,
                "ogeler": {o.ad: win.bilgi_al(o.st) for o in ogeler},
                "akislar": {o.ad: akislar for o in ogeler if (akislar := _akislari_oku(o))}}
        veri = json.dumps(meta).encode("utf-8")
        kayit = tarfile.TarInfo(META_ADI)
        kayit.size, kayit.mtime = len(veri), int(time.time())
        t.addfile(kayit, io.BytesIO(veri))

    def _degistir(self, gecici, kasa, ust_adlar, ogeler):
        """Orijinalleri kenara alır, değişmediklerini doğrular ve kasayı yerine koyar."""
        kenar = os.path.join(self.dizin, _gecici_ad("sil", self.ek))
        tasinan = []
        try:
            if self.klasor_mu:
                os.mkdir(kenar)
                win.gizle(kenar)
            for ad in ust_adlar:
                eski = os.path.join(self.dizin, ad)
                yeni = os.path.join(kenar, ad) if self.klasor_mu else kenar
                win.sabirla(os.rename, eski, yeni)
                tasinan.append((eski, yeni))
            self._degismedi_mi(ogeler, tasinan)
            win.sabirla(os.rename, gecici, kasa)
        except BaseException as hata:
            self._geri_al(kenar, tasinan)
            if isinstance(hata, FileExistsError):
                raise Degisti("Kilitlenirken yanına aynı adda bir kasa geldi. Hiçbir şey silinmedi.") from None
            if isinstance(hata, OSError) and getattr(hata, "winerror", None) in win.MESGUL_HATALARI:
                raise Kullanimda("Bir dosya başka bir programda açık. Kapatıp tekrar dene. "
                                 "Hiçbir şey silinmedi.") from None
            raise
        win.ozellik_yaz(kasa, win.NORMAL)
        return kenar

    @staticmethod
    def _degismedi_mi(ogeler, tasinan):
        simdi = {}
        for eski, yeni in tasinan:
            for oge in _gez(yeni, ICERIK + os.path.basename(eski)):
                if not oge.klasor_mu:
                    # Dosya taşınsa da onu açık tutan program yazmayı sürdürebilir; yazdıkları silinip giderdi.
                    win.sabirla(win.yazan_yoksa_gec, oge.yol)
                simdi[oge.ad] = oge.iz
        if simdi != {o.ad: o.iz for o in ogeler}:
            raise Degisti("Kilitlenirken içine dosya eklendi ya da bir dosya değişti. "
                          "Hiçbir şey silinmedi, tekrar dene.")

    def _geri_al(self, kenar, tasinan):
        for eski, yeni in reversed(tasinan):
            hedef = os.path.join(self.dizin, _bos_ad(self.dizin, os.path.basename(eski)))
            win.sabirla(os.rename, yeni, hedef)
        if self.klasor_mu and os.path.isdir(kenar):
            os.rmdir(kenar)


class Acma:
    """Kasayı çözer, içeriği yerine koyar ve kasayı siler; `sakla` ise şifreli kopyayı kenarda tutar."""

    def __init__(self, kasa, anahtar, ilerleme=None, sakla=False):
        self.sakla, self.saklanan = sakla, None
        self.kasa = win.uzun_yol(kasa)
        self.dizin = os.path.dirname(self.kasa)
        self.anahtar, self.ilerleme = anahtar, ilerleme

    def calistir(self):
        """Açılan klasörün ya da dosyanın yolunu döndürür."""
        with win.AdliKilit.dizin(self.dizin):
            _kurtar(self.dizin)
            if not os.path.exists(self.kasa):
                raise KilitHatasi("Kasa bulunamadı; başka bir pencerede açılmış olabilir.")
            sahne = os.path.join(self.dizin, _gecici_ad("ac"))
            try:
                self._cikar(sahne)
            except BaseException:
                win.sil(sahne)
                raise
            hedef = _yerlestir(sahne)
            if self.sakla:
                self.saklanan = self._saklanani_bul(hedef)
            return win.kisa_yol(hedef)

    def _saklanani_bul(self, hedef):
        klasor_mu = os.path.isdir(hedef)
        yollar = _saklananlar(self.dizin, "" if klasor_mu else os.path.basename(hedef))
        if len(yollar) != 1 or not win.degisimi_damgalar_mi(self.dizin):
            return None
        ust_adlar = _ust_duzey(hedef) if klasor_mu else [os.path.basename(hedef)]
        ogeler = Kilitleme._listele(self.dizin, ust_adlar)
        return Saklanan(yollar[0], {o.ad: _derin_iz(o) for o in ogeler})

    def _cikar(self, sahne):
        boyut = os.path.getsize(self.kasa)
        _yer_kontrol(self.dizin, boyut)
        meta = None
        with open(self.kasa, "rb") as f:
            baslik = Baslik.oku(f)
            _anahtari_dogrula(baslik, self.anahtar)
            os.mkdir(sahne)
            win.gizle(sahne)
            os.mkdir(os.path.join(sahne, ICERIK.rstrip("/")))
            akis = CozenOkuyucu(self._sayarak(parcalari_coz(f, self.anahtar, baslik), _Sayac(self.ilerleme, boyut)))
            try:
                with tarfile.open(fileobj=akis, mode="r|") as t:
                    for uye in t:
                        if uye.name == META_ADI:
                            meta = json.loads(t.extractfile(uye).read().decode("utf-8"))
                        else:
                            self._uye_yaz(t, uye, sahne)
            except (tarfile.TarError, ValueError) as hata:
                raise KilitHatasi("Kasa içeriği okunamadı.") from hata
            akis.tuket()
        if meta is None:
            raise KilitHatasi("Kasa eksik: bilgi kaydı yok.")
        akislar, isaret = meta.get("akislar", {}), self._indirilme_isareti()
        for ad in sorted(meta["ogeler"], key=lambda a: a.count("/"), reverse=True):
            yol = self._guvenli_yol(sahne, ad)
            _akislari_yaz(yol, (isaret if os.path.isfile(yol) else {}) | akislar.get(ad, {}))
            win.bilgi_uygula(yol, meta["ogeler"][ad])
        _tamam_yaz(sahne, {"kasa": os.path.basename(self.kasa), "baslik": baslik.ham.hex(),
                           "tur": meta["tur"], "kok": meta.get("kok"),
                           "sakla": self.sakla and isinstance(self.anahtar, AnaAnahtar)})
        if not _tamam_oku(sahne):
            raise KilitHatasi("Kasa içeriği okunamadı.")

    def _indirilme_isareti(self):
        """İndirilen kasanın işareti içinden çıkan dosyalara da geçer; yoksa Windows'un uyarıları atlanmış olur."""
        try:
            return {INDIRILME_ISARETI: base64.b64encode(_oku(f"{self.kasa}:{INDIRILME_ISARETI}")).decode("ascii")}
        except OSError:
            return {}

    @staticmethod
    def _sayarak(parcalar, bildir):
        for parca in parcalar:
            bildir(len(parca))
            yield parca

    @staticmethod
    def _guvenli_yol(sahne, ad):
        parcalar = ad.split("/")
        if parcalar[0] != ICERIK.rstrip("/") or len(parcalar) < 2 or \
                any(p in ("", ".", "..") or any(c in p for c in '\\:\0') for p in parcalar):
            raise KilitHatasi("Kasa beklenmedik bir yol içeriyor; açılmadı.")
        return os.path.join(sahne, *parcalar)

    def _uye_yaz(self, t, uye, sahne):
        hedef = self._guvenli_yol(sahne, uye.name)
        if uye.isdir():
            os.mkdir(hedef)
        elif uye.islnk():
            # v1 kasaları aynı dosyaya giden sabit bağları bağlantı olarak saklıyordu
            shutil.copyfile(self._guvenli_yol(sahne, uye.linkname), hedef)
        elif uye.isreg() and not uye.issparse():
            with open(hedef, "xb") as f:
                shutil.copyfileobj(t.extractfile(uye), f, PARCA)
                _diske_indir(f)
        else:
            raise KilitHatasi("Kasa desteklenmeyen bir öğe içeriyor; açılmadı.")


def _tamam_yaz(sahne, kayit):
    gecici = os.path.join(sahne, TAMAM_ADI + ".yeni")
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(kayit, f)
        _diske_indir(f)
    os.replace(gecici, os.path.join(sahne, TAMAM_ADI))


def _tamam_oku(sahne):
    """Eksiksiz çıkarılmış içeriğin kaydı; yoksa, bozuksa ya da bu klasörün dışını gösteriyorsa None."""
    try:
        with open(os.path.join(sahne, TAMAM_ADI), encoding="utf-8") as f:
            kayit = json.load(f)
        kasa, kok, konan = kayit["kasa"], kayit["kok"], kayit.get("konan", "")
        uygun = kasa == os.path.basename(kasa) and kasa not in ("", ".", "..") \
            and konan == os.path.basename(konan) and konan not in (".", "..") and isinstance(kayit["baslik"], str) \
            and kayit["tur"] in ("klasor", "dosya") and os.path.isdir(os.path.join(sahne, ICERIK.rstrip("/"))) \
            and (kok is None or len(kok) == 4 and all(isinstance(deger, int) for deger in kok))
        return kayit if uygun else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _yerlestir(sahne):
    """Eksiksiz çıkarılmış içeriği yerine taşır, sonra kasayı siler. Yarıda kesilirse yinelenebilir."""
    dizin, kayit = os.path.dirname(sahne), _tamam_oku(sahne)
    icerik = os.path.join(sahne, ICERIK.rstrip("/"))
    if kayit["tur"] == "klasor":
        KlasorSimgesi(dizin).kaldir()
    for ad in sorted(os.listdir(icerik)):
        son = _bos_ad(dizin, ad)
        if kayit["tur"] == "dosya":
            kayit["konan"] = son
            _tamam_yaz(sahne, kayit)
        win.sabirla(os.rename, os.path.join(icerik, ad), os.path.join(dizin, son))
    konan = kayit.get("konan", "")
    kasa = os.path.join(dizin, kayit["kasa"])
    # Kesinti ile kurtarma arasında kullanıcı konan dosyayı silmiş olabilir; o zaman tek kopya kasadır.
    yerinde = kayit["tur"] == "klasor" or konan and os.path.exists(os.path.join(dizin, konan))
    if yerinde and os.path.exists(kasa) and baslik_oku(kasa).ham.hex() == kayit["baslik"]:
        os.chmod(kasa, stat.S_IWRITE)
        if kayit.get("sakla"):
            sakli = os.path.join(dizin, _gecici_ad("sakla", konan))
            win.sabirla(os.rename, kasa, sakli)
            win.gizle(sakli)
        else:
            win.sabirla(os.remove, kasa)
    win.sil(sahne)
    if kayit["tur"] != "klasor":
        return os.path.join(dizin, konan)
    if kayit["kok"]:
        win.bilgi_uygula(dizin, kayit["kok"])
    win.kabuga_bildir(dizin)
    return dizin


def kurtar(dizin):
    """Elektrik kesintisi gibi nedenlerle yarım kalmış işleri tamamlar ya da geri alır."""
    dizin = win.uzun_yol(dizin)
    with win.AdliKilit.dizin(dizin):
        _kurtar(dizin)


def _kurtar(dizin):
    try:
        adlar = os.listdir(dizin)
    except OSError:
        return
    eslesmeler = [(ad, e.groups()) for ad in adlar if (e := _GECICI.fullmatch(ad))]
    konmayanlar = {dosya_adi for _, (tur, dosya_adi) in eslesmeler if tur == "yaz"}
    for ad, (tur, dosya_adi) in eslesmeler:
        yol = os.path.join(dizin, ad)
        if tur == "yaz":
            win.sil(yol)
        elif tur == "ac":
            _acmayi_kurtar(dizin, yol)
        elif tur == "sakla":
            _saklanani_kurtar(dizin, yol, dosya_adi)
        else:
            _silmeyi_kurtar(dizin, yol, dosya_adi, kasa_kondu=dosya_adi not in konmayanlar)


def _acmayi_kurtar(dizin, sahne):
    if _tamam_oku(sahne):
        _yerlestir(sahne)
    elif any(ad.lower().endswith(UZANTI) for ad in os.listdir(dizin)):
        win.sil(sahne)
    else:
        hedef = os.path.join(dizin, _bos_ad(dizin, cevir("KilitKasa kurtarılan")))
        os.rename(sahne, hedef)
        win.ozellik_yaz(hedef, win.NORMAL)


def _saklanani_kurtar(dizin, sakli, dosya_adi):
    """Açık dosya silinmiş ya da taşınmışsa kenardaki şifreli kopyayı kasa olarak geri koyar.

    Klasörde yapılmaz: içini boşaltan kullanıcı eski içeriğin geri gelmesini beklemez.
    """
    yarim_is = any(e and e[1] != "sakla" for e in map(_GECICI.fullmatch, os.listdir(dizin)))
    kasa = os.path.join(dizin, dosya_adi + UZANTI) if dosya_adi else None
    if kasa and not yarim_is and not os.path.lexists(os.path.join(dizin, dosya_adi)) and not os.path.exists(kasa):
        os.rename(sakli, kasa)
        win.ozellik_yaz(kasa, win.NORMAL)


def _silmeyi_kurtar(dizin, kenar, dosya_adi, kasa_kondu):
    """Yazılan kasa yerine konmadan kesildiyse oradaki kasa başkasıdır (elle geri konan yedek gibi); orijinal silinmez."""
    kasa = os.path.join(dizin, dosya_adi + UZANTI if dosya_adi else KASA_ADI)
    if kasa_kondu and os.path.exists(kasa):
        win.sil(kenar)
    elif dosya_adi:
        os.rename(kenar, os.path.join(dizin, _bos_ad(dizin, dosya_adi)))
    else:
        for ad in os.listdir(kenar):
            os.rename(os.path.join(kenar, ad), os.path.join(dizin, _bos_ad(dizin, ad)))
        os.rmdir(kenar)


def kilitle(hedef, anahtar, ilerleme=None, saklanan=None):
    return Kilitleme(hedef, anahtar, ilerleme, saklanan).calistir()


def kilidi_ac(kasa, anahtar, ilerleme=None):
    return Acma(kasa, anahtar, ilerleme).calistir()


def gecici_ac(kasa, anahtar, ilerleme=None):
    """Kasayı açar ama şifreli kopyayı kenarda tutar. (hedef, Saklanan ya da None) döndürür."""
    acma = Acma(kasa, anahtar, ilerleme, sakla=True)
    return acma.calistir(), acma.saklanan


def saklananlari_sil(hedef):
    """Öğe kalıcı olarak şifresiz bırakılınca kenardaki kopyayı da kaldırır."""
    hedef = win.uzun_yol(hedef)
    klasor_mu = os.path.isdir(hedef)
    dizin = hedef if klasor_mu else os.path.dirname(hedef)
    with win.AdliKilit.dizin(dizin):
        for yol in _saklananlar(dizin, "" if klasor_mu else os.path.basename(hedef)):
            win.sil(yol)


def adini_degistir(kasa, ad):
    """Dosya kasasını yeniden adlandırır; özgün ad kasanın içindedir ve açılınca geri gelir."""
    kasa = win.uzun_yol(kasa)
    dizin = os.path.dirname(kasa)
    with win.AdliKilit.dizin(dizin):
        yeni = os.path.join(dizin, _bos_ad(dizin, ad))
        win.sabirla(os.rename, kasa, yeni)
    return win.kisa_yol(yeni)


def yuvalari_yenile(kasa, yuvalar):
    """Kasanın başındaki sarılı anahtarları günceller; içeriğe dokunmaz. Değişiklik yaptıysa True döner."""
    kasa = win.uzun_yol(kasa)
    with win.AdliKilit.dizin(os.path.dirname(kasa)):
        st = os.stat(kasa)
        baslik = baslik_oku(kasa)
        if isinstance(baslik, EskiBaslik) or baslik.kimlik != yuvalar.kimlik or baslik.yuvalar == yuvalar:
            return False
        win.ozellik_yaz(kasa, win.NORMAL)
        with open(kasa, "r+b") as f:
            baslik.yuvalari_yaz(f, yuvalar, _diske_indir)
        win.bilgi_uygula(kasa, win.bilgi_al(st))
        return True


def _diske_indir(f):
    f.flush()
    os.fsync(f.fileno())


def denetle(kasa, anahtar, ilerleme=None):
    """Kasanın tamamını okuyup doğrular; diske hiçbir şey yazmaz. Bozuksa KilitHatasi."""
    kasa = win.uzun_yol(kasa)
    with win.AdliKilit.dizin(os.path.dirname(kasa)), open(kasa, "rb") as f:
        bildir = _Sayac(ilerleme, os.path.getsize(kasa))
        baslik = Baslik.oku(f)
        _anahtari_dogrula(baslik, anahtar)
        for parca in parcalari_coz(f, anahtar, baslik):
            bildir(len(parca))


def yeniden_sifrele(kasa, eski, yeni, ilerleme=None):
    """Kasayı yeni ana anahtarla baştan şifreler; düz içerik diske hiç yazılmaz."""
    kasa = win.uzun_yol(kasa)
    dizin = os.path.dirname(kasa)
    with win.AdliKilit.dizin(dizin):
        st = os.stat(kasa)
        _yer_kontrol(dizin, st.st_size)
        bildir = _Sayac(ilerleme, 2 * st.st_size)
        gecici = os.path.join(dizin, _gecici_ad("yaz", os.path.basename(kasa)))
        try:
            with open(kasa, "rb") as kaynak, open(gecici, "wb") as f:
                win.gizle(gecici)
                eski_baslik = Baslik.oku(kaynak)
                _anahtari_dogrula(eski_baslik, eski)
                with SifreliYazici(f, yeni, Baslik.yeni(eski_baslik.tur, yeni)) as yazici:
                    for parca in parcalari_coz(kaynak, eski, eski_baslik):
                        yazici.write(parca)
                        bildir(len(parca))
                    ozet = yazici.bitir()
                _diske_indir(f)
            _yazilani_dogrula(gecici, yeni, ozet, bildir)
            win.sabirla(os.replace, gecici, kasa)
        except BaseException:
            win.sil(gecici)
            raise
        win.bilgi_uygula(kasa, win.bilgi_al(st))
