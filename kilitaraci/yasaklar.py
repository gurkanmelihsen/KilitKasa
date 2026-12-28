"""Kilitlenmesi sistemi ya da kullanıcı profilini bozacak yerler."""
import ctypes
import os
import sys

from .dil import cevir

_CSIDL = (0x10, 0x05, 0x27, 0x0D, 0x0E, 0x1A, 0x1C)
_SISTEM = ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData")


def uygulama_klasoru():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _duz(yol):
    return os.path.normcase(os.path.abspath(yol))


def _icinde(yol, ust):
    return yol == ust or yol.startswith(ust.rstrip(os.sep) + os.sep)


def _bilinen_klasorler():
    sonuc = [os.environ.get(ad) for ad in ("USERPROFILE", "OneDrive", "OneDriveConsumer", "PUBLIC")]
    tampon = ctypes.create_unicode_buffer(260)
    for csidl in _CSIDL:
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, tampon) == 0:
            sonuc.append(tampon.value)
    return {_duz(p) for p in sonuc if p}


def yasak_mi(yol):
    """Kilitlenmemesi gereken yerse açıklama, değilse None döndürür."""
    p = _duz(yol)
    profil = os.environ.get("USERPROFILE")
    if os.path.dirname(p) == p:
        return cevir("Bir sürücünün tamamı kilitlenemez.")
    sistem = [os.environ.get(ad) for ad in _SISTEM]
    if profil:
        sistem.append(os.path.join(profil, "AppData"))
    if any(_icinde(p, _duz(k)) for k in sistem if k):
        return cevir("Sistem ve program klasörleri kilitlenemez.")
    uygulama = _duz(uygulama_klasoru())
    if _icinde(p, uygulama) or _icinde(uygulama, p):
        return cevir("KilitAraci'nın bulunduğu klasör kilitlenemez.")
    if p in _bilinen_klasorler() or (profil and os.path.isdir(p) and os.path.dirname(p) == _duz(profil)):
        return cevir("Masaüstü ve Belgeler gibi ana klasörlerin tamamı kilitlenemez. İçindeki bir alt klasörü seç.")
    return None
