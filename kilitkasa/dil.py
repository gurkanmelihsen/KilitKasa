"""Arayüz dili. Metinler kodda Türkçe durur, İngilizce karşılıkları ingilizce.py içindedir."""
import ctypes

from .ingilizce import METINLER

DILLER = ("tr", "en")
_ANA_DIL_MASKESI, _TURKCE = 0x3FF, 0x1F
_secili = None


def sistem_dili():
    """Windows'un görüntü dili Türkçe değilse İngilizce."""
    return "tr" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & _ANA_DIL_MASKESI == _TURKCE else "en"


def sec(kod):
    """'tr' ya da 'en'; başka her değer Windows'un dili demektir."""
    global _secili
    _secili = kod if kod in DILLER else sistem_dili()


def secili():
    if _secili is None:
        sec("")
    return _secili


def isaret(metin):
    """Dil seçilmeden önce tanımlanan sabitleri işaretler; metin gösterilirken `cevir` ile çevrilir."""
    return metin


def cevir(metin, /, **degerler):
    """Metnin seçili dildeki hali. Karşılığı ikiliyse `adet` değerine göre tekil ya da çoğul olanı alınır."""
    karsilik = METINLER.get(metin, metin) if secili() == "en" else metin
    if isinstance(karsilik, tuple):
        karsilik = karsilik[degerler["adet"] != 1]
    return karsilik.format(**degerler) if degerler else karsilik
