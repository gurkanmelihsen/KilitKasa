"""Komut satırı girişi: hangi pencerenin açılacağına karar verir."""
import argparse
import ctypes
import importlib
import os
import queue
import sys

from . import SURUM, dil, windows as win
from .depo import Ayarlar, KasaKaydi, eski_veriyi_tasi
from .dil import cevir, isaret
from .gunluk import hata_kaydet
from .hesap import Hesap
from .kabuk import SagTikMenusu
from .kilitleme import Kilitleyici
from .kurulum import paket_klasoru
from .kuyruk import SecimKuyrugu
from .tek_kopya import TekKopya

YOL_KOMUTLARI = {"dosya": isaret("Dosyaları şifreler"), "klasor": isaret("Klasörleri kilitler ya da açar"),
                 "ac": isaret("Kasaları geçici olarak açar"), "kaldir": isaret("Kasaların şifresini kalıcı kaldırır"),
                 "denetle": isaret("Kasaları açmadan sağlam olduklarını doğrular")}


def _ayristirici():
    a = argparse.ArgumentParser(prog="KilitKasa", description=cevir("Dosya ve klasörleri şifreyle kilitler."))
    a.add_argument("--version", action="version", version=SURUM)
    komutlar = a.add_subparsers(dest="komut")
    for ad, yardim in YOL_KOMUTLARI.items():
        k = komutlar.add_parser(ad, help=cevir(yardim))
        k.add_argument("yollar", nargs="+")
        k.add_argument("--dogrudan", action="store_true", help=cevir("çoklu seçim kuyruğunu atla"))
    komutlar.add_parser("sifre-degistir", help=cevir("Ana şifreyi değiştirir"))
    komutlar.add_parser("hatirlat", help=cevir("Açık kalan öğe varsa pencereyi gösterir"))
    komutlar.add_parser("kur", help=cevir("Sağ tık menüsünü ekler"))
    komutlar.add_parser("kurulumu-kaldir", help=cevir("Sağ tık menüsünü kaldırır; kilitli öğeler şifreli kalır"))
    komutlar.add_parser("programi-kaldir", help=cevir("Kurulum programıyla kurulan KilitKasa'yı kaldırır"))
    return a


def _calistir(secenek):
    komut, paket = secenek.komut, paket_klasoru()
    if paket:
        from .arayuz.kurucu import kurulumu_calistir
        kurulumu_calistir(paket)
        return
    if komut in ("kur", "kurulumu-kaldir"):
        menu = SagTikMenusu()
        menu.kur() if komut == "kur" else menu.kaldir()
        if sys.stdout:
            print(cevir("Sağ tık menüsü eklendi.") if komut == "kur" else
                  cevir("Sağ tık menüsü kaldırıldı. Kilitli öğeler şifreli kaldı."))
        return
    if komut == "hatirlat" and not _acik_kalan_var_mi():
        return
    yollar = []
    if komut in YOL_KOMUTLARI:
        yollar = [os.path.abspath(yol.rstrip('"')) for yol in secenek.yollar]
        if len(yollar) == 1 and not secenek.dogrudan:
            yollar = SecimKuyrugu(komut).topla(yollar[0], beklerken=_arayuzu_yukle)
        if not yollar:
            return
    _arayuzu_calistir(komut, yollar)


def _arayuzu_yukle():
    importlib.import_module(".arayuz.merkez", __package__)


def _acik_kalan_var_mi():
    """Kapanış kilitlemeyi yarıda kestiyse dosya henüz gizli bir addadır; önce yerine konur."""
    kayit = KasaKaydi()
    Kilitleyici(Hesap(), kayit, Ayarlar()).yarim_kalanlari_topla()
    return bool(kayit.mevcut()[1])


def _arayuzu_calistir(komut, yollar):
    """Program zaten çalışıyorsa isteği ona iletir; değilse bu süreç üstlenir."""
    kopya, gelenler = TekKopya(), queue.Queue()
    if kopya.ilet_ya_da_ustlen({"komut": komut, "yollar": yollar}, lambda *istek: gelenler.put(istek)):
        from .arayuz.merkez import Merkez
        # Explorer programı dosyanın klasöründe başlatır; orada kalırsak klasör taşınamaz ve içindeki sahte bir program çalışabilir.
        os.chdir(os.path.expanduser("~"))
        win.kapanista_sona_kal()
        Merkez(kopya, gelenler).calis(komut, yollar)


def main(argv):
    # Kurulum yarıda bırakılabilir; o zaman eski program verisini yerinde bulmalıdır.
    if not paket_klasoru():
        eski_veriyi_tasi()
    dil.sec(Ayarlar().oku()["dil"])
    secenek = _ayristirici().parse_args(argv)
    try:
        _calistir(secenek)
        return 0
    except Exception as hata:
        hata_kaydet(hata)
        ctypes.windll.user32.MessageBoxW(None, cevir("KilitKasa beklenmedik bir hatayla durdu:\n{hata}", hata=hata),
                                         "KilitKasa", 0x10)
        return 1
