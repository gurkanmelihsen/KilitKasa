"""Kullanıcı verileri: ayarlar ve kasa kaydı."""
import json
import os
import time

from . import ESKI_AD, windows as win


def _varsayilan_klasorler():
    return tuple(os.path.join(os.environ["APPDATA"], ad) for ad in ("KilitKasa", ESKI_AD))


def veri_klasoru():
    """Veriler henüz taşınmadıysa eski addaki klasör; yoksa şifre hiç kurulmamış gibi görünürdü."""
    ozel = os.environ.get("KILITKASA_VERI")
    if ozel:
        return ozel
    yeni, eski = _varsayilan_klasorler()
    return eski if os.path.isdir(eski) and not os.path.exists(yeni) else yeni


def eski_veriyi_tasi():
    """Programın eski adıyla açılmış veri klasörünü yeni ada geçirir. Olmazsa eski klasör kullanılmaya devam eder."""
    if os.environ.get("KILITKASA_VERI"):
        return
    yeni, eski = _varsayilan_klasorler()
    with win.AdliKilit("tasima"):
        if veri_klasoru() == eski:
            try:
                win.sabirla(os.rename, eski, yeni)
            except OSError:
                pass


def atomik_yaz(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    gecici = yol + ".yeni"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    win.sabirla(os.replace, gecici, yol)


class _JsonDeposu:
    dosya_adi = ""
    varsayilan = {}

    def __init__(self):
        self.yol = os.path.join(veri_klasoru(), self.dosya_adi)

    def oku(self):
        veri = {ad: type(deger)(deger) for ad, deger in self.varsayilan.items()}
        try:
            with open(self.yol, encoding="utf-8") as f:
                kayit = json.load(f)
        except (OSError, ValueError):
            return veri
        if isinstance(kayit, dict):
            veri.update({ad: kayit[ad] for ad in veri if isinstance(kayit.get(ad), type(veri[ad]))})
        return veri

    def guncelle(self, islev):
        with win.AdliKilit(self.dosya_adi):
            veri = self.oku()
            islev(veri)
            atomik_yaz(self.yol, veri)


class Ayarlar(_JsonDeposu):
    dosya_adi = "ayarlar.json"
    varsayilan = {"tema": "system", "otomatik_dk": 30, "kapaninca_kilitle": True, "ekran_kilidinde_kilitle": True,
                  "kapanista_kilitle": True, "hatirla_dk": 0, "yedek_klasoru": "", "ad_gizle": False, "karsilandi": False,
                  "kosul_surumu": 0, "kilavuz_surumu": 0, "dil": "", "surum_denetle": False, "surum_soruldu": False, "son_denetim": 0,
                  "yeni_surum": ""}

    def yaz(self, ad, deger):
        self.guncelle(lambda veri: veri.update({ad: deger}))


class KasaKaydi(_JsonDeposu):
    """Kilitli kasaların ve açık öğelerin yolları; adı gizlenen kasaların gerçek adları, kasaların kilitlenme zamanları."""

    dosya_adi = "kasalar.json"
    varsayilan = {"kilitli": [], "acik": [], "adlar": {}, "zamanlar": {}}

    @staticmethod
    def _cikar(liste, yol):
        aranan = os.path.normcase(yol)
        liste[:] = [y for y in liste if os.path.normcase(y) != aranan]

    @staticmethod
    def _bilgisini_sil(veri, kasa):
        for alan in ("adlar", "zamanlar"):
            veri[alan].pop(os.path.normcase(kasa), None)

    def kilitlendi(self, hedef, kasa, zamani_belli=True):
        """`zamani_belli` değilse (yarım kalan iş sonradan tamamlandıysa) kilitlenme zamanı boş kalır."""
        def islev(veri):
            self._cikar(veri["acik"], hedef)
            self._cikar(veri["kilitli"], kasa)
            veri["kilitli"].append(kasa)
            self._bilgisini_sil(veri, kasa)
            if zamani_belli:
                veri["zamanlar"][os.path.normcase(kasa)] = int(time.time())
            if not kasa.startswith(hedef):
                veri["adlar"][os.path.normcase(kasa)] = os.path.basename(hedef)
        self.guncelle(islev)

    def gercek_ad(self, kasa):
        """Adı gizlenmiş kasanın gerçek adı; gizlenmemişse None."""
        ad = self.oku()["adlar"].get(os.path.normcase(kasa))
        return ad if isinstance(ad, str) else None

    def kilitlenme_zamanlari(self):
        """{normcase edilmiş kasa yolu: saniye}; zamanı bilinmeyen kasa yer almaz."""
        return {kasa: zaman for kasa, zaman in self.oku()["zamanlar"].items() if type(zaman) is int and 0 < zaman < 2 ** 32}

    def acildi(self, kasa, hedef, kalici):
        def islev(veri):
            self._cikar(veri["kilitli"], kasa)
            self._bilgisini_sil(veri, kasa)
            self._cikar(veri["acik"], hedef)
            if not kalici:
                veri["acik"].append(hedef)
        self.guncelle(islev)

    def acigi_unut(self, hedef):
        self.guncelle(lambda veri: self._cikar(veri["acik"], hedef))

    def ekle(self, kasalar):
        def islev(veri):
            for kasa in kasalar:
                self._cikar(veri["kilitli"], kasa)
                veri["kilitli"].append(kasa)
        self.guncelle(islev)

    def unut(self, kasa):
        def islev(veri):
            self._cikar(veri["kilitli"], kasa)
            self._bilgisini_sil(veri, kasa)
        self.guncelle(islev)

    def mevcut(self):
        """Diskte hâlâ duran (kilitli kasalar, açık öğeler)."""
        veri = self.oku()
        return tuple([y for y in veri[ad] if isinstance(y, str) and os.path.exists(win.uzun_yol(y))]
                     for ad in ("kilitli", "acik"))

    def ulasilamayan(self):
        """Sürücüsü şu an takılı olmayan kasalar. Silinmiş kasalardan böyle ayrılır."""
        return [y for y in self.oku()["kilitli"] if isinstance(y, str) and os.path.splitdrive(y)[0]
                and not os.path.exists(os.path.splitdrive(y)[0] + os.sep)]
