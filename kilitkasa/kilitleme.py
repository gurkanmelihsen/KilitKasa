"""Bir öğeyi ayarlara göre kilitlemenin bütün adımları: kasa, ad gizleme, kayıt ve yedek."""
import os

from . import kasa as ks, yedek
from .gunluk import hata_kaydet
from .hatalar import KilitHatasi


class Kilitleyici:
    def __init__(self, hesap, kayit, ayarlar):
        self._hesap, self._kayit, self._ayarlar = hesap, kayit, ayarlar

    def kilitle(self, hedef, ana, ilerleme=None, saklanan=None):
        """(silinemeyen şifresiz dosyalar, yedekleme sorunu ya da None) döndürür."""
        # Öğe açıkken ana şifre değişmiş olabilir; kasa her zaman güncel şifreyle kapanmalı.
        ana = self._hesap.guncel(ana)
        kasa = ks.kasa_yolu(hedef)
        kalan = ks.kilitle(hedef, ana, ilerleme, saklanan)
        if self._ayarlar.oku()["ad_gizle"] and os.path.basename(kasa) != ks.KASA_ADI:
            kasa = self._adini_gizle(kasa, ana)
        self._kayit.kilitlendi(hedef, kasa)
        return kalan, yedek.yedekle(kasa, self._ayarlar)

    def yarim_kalanlari_topla(self):
        """Bilgisayar işlem ortasında kapandıysa işi tamamlar ve listeyi diskteki gerçek duruma uydurur."""
        veri = self._kayit.oku()
        for kasa in veri["kilitli"]:
            if os.path.exists(kasa) and self._kurtar(os.path.dirname(kasa)) and not os.path.exists(kasa):
                ad = self._kayit.gercek_ad(kasa) or os.path.basename(kasa).removesuffix(ks.UZANTI)
                klasor = os.path.dirname(kasa)
                self._kayit.acildi(kasa, klasor if os.path.basename(kasa) == ks.KASA_ADI else os.path.join(klasor, ad), False)
        for hedef in veri["acik"]:
            self._kurtar(hedef if os.path.isdir(hedef) else os.path.dirname(hedef))
            acik_mi = ks.durum(hedef) == "acik" if os.path.isdir(hedef) else os.path.exists(hedef)
            if not acik_mi and os.path.exists(ks.kasa_yolu(hedef)):
                self._kayit.kilitlendi(hedef, ks.kasa_yolu(hedef), zamani_belli=False)

    @staticmethod
    def _kurtar(dizin):
        try:
            ks.kurtar(dizin)
            return True
        except (OSError, KilitHatasi) as hata:
            hata_kaydet(hata)
            return False

    @staticmethod
    def _adini_gizle(kasa, ana):
        """Kasa zaten kilitli; ad değiştirilemezse gerçek adıyla kalması zarar vermez."""
        try:
            return ks.adini_degistir(kasa, ana.gizli_ad(os.path.normcase(kasa)) + ks.UZANTI)
        except OSError as hata:
            hata_kaydet(hata)
            return kasa
