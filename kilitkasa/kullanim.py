"""Açık öğenin hâlâ kullanılıp kullanılmadığını anlar.

Üç işarete bakılır: dosyayı açık tutan programlar, başlığında dosya adı geçen
pencereler ve klasörü gösteren Explorer sekmeleri. Her program her işareti
vermez; Not Defteri gibi sekmeli programlarda kapanış anlaşılamazsa sonuç
BELIRSIZ olur ve kilitleme süreye kalır.
"""
import ctypes
import enum
import os
import uuid
from ctypes import wintypes
from dataclasses import dataclass

from . import windows as win

DOSYA_SINIRI = 500
_EXPLORER = {"CabinetWClass", "ExploreWClass", "Progman", "WorkerW", "Shell_TrayWnd"}
_DEGISTI_IMLERI = "*●• "
_RM_SERVIS, _RM_KRITIK = 3, 1000
_SUREC_SORGU = 0x1000


class Kullanim(enum.Enum):
    BEKLIYOR = "henüz hiçbir programda görülmedi"
    KULLANIMDA = "bir programda açık"
    KAPANDI = "kapatıldı"
    BELIRSIZ = "kapanıp kapanmadığı anlaşılamıyor"


@dataclass(frozen=True)
class PencereBilgisi:
    tutamac: int
    surec: int
    sinif: str
    baslik: str


class _RmSurec(ctypes.Structure):
    _fields_ = [("surec", wintypes.DWORD), ("baslangic", wintypes.FILETIME), ("ad", wintypes.WCHAR * 256),
                ("servis", wintypes.WCHAR * 64), ("tur", ctypes.c_int), ("durum", wintypes.ULONG),
                ("oturum", wintypes.DWORD), ("yeniden", wintypes.BOOL)]


_u32 = ctypes.WinDLL("user32")
_rm = ctypes.WinDLL("rstrtmgr")
_k32 = ctypes.WinDLL("kernel32")
_k32.OpenProcess.restype = ctypes.c_void_p
_k32.CloseHandle.argtypes = [ctypes.c_void_p]
_k32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.LPWSTR, ctypes.c_void_p]
_PENCERE_ISLEVI = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def pencereler():
    """Bu programınkiler dışında, başlığı olan görünür üst düzey pencereler."""
    bulunan, metin, benim = [], ctypes.create_unicode_buffer(512), os.getpid()

    @_PENCERE_ISLEVI
    def ekle(tutamac, _):
        if _u32.IsWindowVisible(tutamac) and _u32.GetWindowTextW(tutamac, metin, 512):
            baslik, surec = metin.value, wintypes.DWORD()
            _u32.GetWindowThreadProcessId(tutamac, ctypes.byref(surec))
            if surec.value != benim:
                _u32.GetClassNameW(tutamac, metin, 512)
                bulunan.append(PencereBilgisi(tutamac, surec.value, metin.value, baslik))
        return True
    _u32.EnumWindows(ekle, 0)
    return bulunan


def _program(surec):
    tutamac = _k32.OpenProcess(_SUREC_SORGU, False, surec)
    if not tutamac:
        return None
    try:
        yol, boy = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        return yol.value.casefold() if _k32.QueryFullProcessImageNameW(tutamac, 0, yol, ctypes.byref(boy)) else None
    finally:
        _k32.CloseHandle(tutamac)


def tutan_surecler(yollar):
    """Dosyaları açık tutan süreçler; virüs tarayıcı ve dizin oluşturucu gibi servisler sayılmaz."""
    oturum, anahtar = wintypes.DWORD(), ctypes.create_unicode_buffer(33)
    if not yollar or _rm.RmStartSession(ctypes.byref(oturum), 0, anahtar):
        return set()
    try:
        dizi = (wintypes.LPCWSTR * len(yollar))(*yollar)
        if _rm.RmRegisterResources(oturum, len(yollar), dizi, 0, None, 0, None):
            return set()
        gereken, adet, neden = wintypes.UINT(), wintypes.UINT(32), wintypes.DWORD()
        liste = (_RmSurec * 32)()
        _rm.RmGetList(oturum, ctypes.byref(gereken), ctypes.byref(adet), liste, ctypes.byref(neden))
        return {s.surec for s in liste[:adet.value]
                if s.tur not in (_RM_SERVIS, _RM_KRITIK) and s.surec not in (0, os.getpid())}
    finally:
        _rm.RmEndSession(oturum)


class _Com:
    """Bağımlılık eklemeden birkaç COM çağrısı yapmaya yeten sarmalayıcı."""

    SHELL_WINDOWS = "9BA05972-F6A8-11CF-A442-00A0C90A8F39"
    I_SHELL_WINDOWS = "85CB6900-4D95-11CF-960C-0080C7F4EE85"
    I_WEB_BROWSER2 = "D30C1661-CDAF-11D0-8A3E-00C04FC9E26E"
    _SORGULA, _BIRAK, _ADET, _OGE, _KONUM = 0, 2, 7, 8, 30

    @staticmethod
    def kimlik(metin):
        return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(metin).bytes_le)

    @staticmethod
    def cagir(nesne, sira, *argumanlar):
        tablo = ctypes.cast(nesne, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        islev = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *(type(a) for a in argumanlar))(tablo[sira])
        return islev(nesne, *argumanlar)

    @classmethod
    def birak(cls, nesne):
        if nesne:
            cls.cagir(nesne, cls._BIRAK)


class _Variant(ctypes.Structure):
    _fields_ = [("tur", ctypes.c_ushort), ("bos", ctypes.c_ushort * 3), ("deger", ctypes.c_longlong),
                ("ek", ctypes.c_longlong)]


def explorer_yollari():
    """Açık Explorer pencere ve sekmelerinin gösterdiği klasörler."""
    ole, oleaut = ctypes.WinDLL("ole32"), ctypes.WinDLL("oleaut32")
    oleaut.SysFreeString.argtypes = [ctypes.c_void_p]
    baslatildi = ole.CoInitializeEx(None, 0x2) in (0, 1)
    liste, yollar = ctypes.c_void_p(), []
    try:
        yerel_sunucu = 0x4
        if ole.CoCreateInstance(_Com.kimlik(_Com.SHELL_WINDOWS), None, yerel_sunucu,
                                _Com.kimlik(_Com.I_SHELL_WINDOWS), ctypes.byref(liste)):
            return yollar
        adet = ctypes.c_long()
        _Com.cagir(liste, _Com._ADET, ctypes.pointer(adet))
        for sira in range(adet.value):
            konum = _explorer_konumu(liste, sira, oleaut)
            if konum and konum.lower().startswith("file:"):
                yollar.append(_adres_yola(konum))
        return yollar
    finally:
        _Com.birak(liste)
        if baslatildi:
            ole.CoUninitialize()


def _explorer_konumu(liste, sira, oleaut):
    oge, tarayici, metin = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    try:
        if _Com.cagir(liste, _Com._OGE, _Variant(tur=3, deger=sira), ctypes.pointer(oge)) or not oge:
            return None
        if _Com.cagir(oge, _Com._SORGULA, ctypes.pointer(_Com.kimlik(_Com.I_WEB_BROWSER2)), ctypes.pointer(tarayici)):
            return None
        _Com.cagir(tarayici, _Com._KONUM, ctypes.pointer(metin))
        return ctypes.wstring_at(metin) if metin else None
    finally:
        if metin:
            oleaut.SysFreeString(metin)
        _Com.birak(tarayici)
        _Com.birak(oge)


def _adres_yola(adres):
    # Explorer Türkçe harfleri ANSI kod sayfasıyla kaçırır; urllib bunu çözemez.
    yol, boy = ctypes.create_unicode_buffer(2084), wintypes.DWORD(2084)
    return "" if ctypes.WinDLL("shlwapi").PathCreateFromUrlW(adres, yol, ctypes.byref(boy), 0) else yol.value


def baslikta_mi(ad, baslik):
    """Pencere başlığı bu dosyayı mı gösteriyor? Uzantısı gizlenmiş ad yalnızca başlığın başında aranır."""
    baslik, tam = baslik.casefold(), ad.casefold()
    yer = baslik.find(tam)
    if yer >= 0 and not baslik[yer - 1:yer].isalnum() and not baslik[yer + len(tam):][:1].isalnum():
        return True
    kok, sade = os.path.splitext(tam)[0], baslik.lstrip(_DEGISTI_IMLERI)
    return len(kok) > 1 and sade.startswith(kok) and not sade[len(kok):][:1].isalnum()


class KullanimIzleyici:
    """Öğeye her `bak` çağrısında yeniden bakar ve önceki gözlemlerle birlikte yorumlar."""

    def __init__(self, hedef):
        self.hedef = os.path.abspath(hedef)
        self._goruldu, self._dokunus, self._pencereler, self._tutuluyordu = False, 0, set(), False

    def bak(self):
        klasor_mu = os.path.isdir(self.hedef)
        dosyalar = self._dosyalar() if klasor_mu else [self.hedef]
        gorunen = pencereler()
        gosteren = self._gosterenler(dosyalar, gorunen)
        tutuluyor = self._pencereli_tutan_var_mi(dosyalar, gorunen)
        ekranda = bool(gosteren) or (klasor_mu and self._explorerda_mi())
        if ekranda or tutuluyor:
            # Pencere görmek yeter; yalnızca dosyaya dokunan program ise küçük resim üretiyor olabilir.
            self._dokunus += 1
            self._goruldu = self._goruldu or ekranda or self._dokunus > 1
            self._pencereler |= gosteren
            self._tutuluyordu = tutuluyor
            return Kullanim.KULLANIMDA
        self._dokunus = 0
        if not self._goruldu:
            return Kullanim.BEKLIYOR
        if not self._tutuluyordu and any(_u32.IsWindowVisible(t) for t in self._pencereler):
            return Kullanim.BELIRSIZ
        return Kullanim.KAPANDI

    def _dosyalar(self):
        bulunan = []
        for dizin, _, adlar in os.walk(self.hedef):
            bulunan += [os.path.join(dizin, ad) for ad in adlar if ad.lower() != "desktop.ini"]
            if len(bulunan) >= DOSYA_SINIRI:
                break
        return bulunan[:DOSYA_SINIRI]

    @staticmethod
    def _gosterenler(dosyalar, gorunen):
        adlar = {os.path.basename(yol) for yol in dosyalar}
        return {p.tutamac for p in gorunen
                if p.sinif not in _EXPLORER and any(baslikta_mi(ad, p.baslik) for ad in adlar)}

    @staticmethod
    def _pencereli_tutan_var_mi(dosyalar, gorunen):
        """Penceresi olmayan arka plan programları (eşitleme, dizin oluşturma) kullanıcı sayılmaz."""
        tutanlar = tutan_surecler([win.kisa_yol(yol) for yol in dosyalar])
        if not tutanlar:
            return False
        pencereli = {p.surec for p in gorunen if p.sinif not in _EXPLORER}
        if tutanlar & pencereli:
            return True
        programlar = {_program(s) for s in pencereli} - {None}
        return any(_program(s) in programlar for s in tutanlar)

    def _explorerda_mi(self):
        # realpath, kısa (PROGRA~1) ve bağlantılı yolları Explorer'ın gösterdiği biçime çevirir.
        kok = os.path.normcase(os.path.realpath(self.hedef))
        yollar = [os.path.normcase(os.path.realpath(y)) for y in explorer_yollari() if y]
        return any(y == kok or y.startswith(kok + os.sep) for y in yollar)
