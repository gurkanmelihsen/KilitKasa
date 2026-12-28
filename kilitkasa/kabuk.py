"""Explorer sağ tık menüsü, dosya türü ve oturum açılışı kayıtları (yalnızca HKCU)."""
import os
import subprocess
import sys
import winreg

from . import ESKI_AD, windows as win
from .dil import cevir
from .kasa import SIMGE
from .yasaklar import uygulama_klasoru

PROGID = "KilitKasa.Kasa"
SINIFLAR = r"Software\Classes"
CALISTIR = r"Software\Microsoft\Windows\CurrentVersion\Run"
MASAUSTU = r"Control Panel\Desktop"


def baslatma_komutu(*argumanlar, exe=None):
    if exe:
        return [exe, *argumanlar]
    if getattr(sys, "frozen", False):
        return [sys.executable, *argumanlar]
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    yorumlayici = pythonw if os.path.exists(pythonw) else sys.executable
    return [yorumlayici, os.path.join(uygulama_klasoru(), "kilit.pyw"), *argumanlar]


def _oku(yol, ad=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol) as k:
            return winreg.QueryValueEx(k, ad)[0]
    except OSError:
        return None


def _yaz(yol, degerler):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_WRITE) as k:
        for ad, deger in degerler.items():
            winreg.SetValueEx(k, ad, 0, winreg.REG_SZ, deger)


def anahtar_sil(yol):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, yol, 0, winreg.KEY_ALL_ACCESS) as k:
            while True:
                try:
                    alt = winreg.EnumKey(k, 0)
                except OSError:
                    break
                anahtar_sil(f"{yol}\\{alt}")
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, yol)
    except FileNotFoundError:
        pass


def kapanis_siniri():
    """Windows kapanırken programları beklemeden sonlandırmaya ayarlıysa tanıdığı saniye, değilse None."""
    if _oku(MASAUSTU, "AutoEndTasks") != "1":
        return None
    sure = _oku(MASAUSTU, "HungAppTimeout")
    return max(1, int(sure) // 1000) if isinstance(sure, str) and sure.isdecimal() else 5


class SagTikMenusu:
    def __init__(self, kok=SINIFLAR, exe=None):
        self._exe = exe
        self._eskiler = [kok + yol for yol in (rf"\*\shell\{ESKI_AD}", rf"\Directory\shell\{ESKI_AD}", rf"\{ESKI_AD}.Kasa")]
        self._dosya = kok + r"\*\shell\KilitKasa"
        self._klasor = kok + r"\Directory\shell\KilitKasa"
        self._tur = f"{kok}\\{PROGID}"
        self._uzanti = kok + r"\.kilit"

    def _komut(self, eylem):
        return subprocess.list2cmdline(baslatma_komutu(eylem, exe=self._exe)) + ' "%1"'

    def kurulu_mu(self):
        """Menü yalnızca bu kopyayı gösteriyorsa kurulu sayılır; taşınan ya da eski sürüm yenilenmelidir."""
        return _oku(self._dosya + r"\command") == self._komut("dosya")

    def _oge(self, yol, etiket, eylem):
        _yaz(yol, {"MUIVerb": etiket, "Icon": SIMGE, "MultiSelectModel": "Player"})
        _yaz(yol + r"\command", {"": self._komut(eylem)})

    def kur(self):
        self._oge(self._dosya, cevir("Şifrele"), "dosya")
        self._oge(self._klasor, cevir("Kilitle / Kilidi aç"), "klasor")
        _yaz(self._uzanti, {"": PROGID})
        _yaz(self._tur, {"": cevir("Kilitli öğe (KilitKasa)"), "FriendlyTypeName": cevir("Kilitli öğe")})
        _yaz(self._tur + r"\DefaultIcon", {"": SIMGE})
        _yaz(self._tur + r"\shell", {"": "open"})
        self._oge(self._tur + r"\shell\open", cevir("Aç"), "ac")
        self._oge(self._tur + r"\shell\KilitKasaKaldir", cevir("Kilidi kaldır"), "kaldir")
        for yol in self._eskiler:
            anahtar_sil(yol)
        win.kabuga_bildir()

    def kaldir(self):
        for yol in (self._dosya, self._klasor, self._tur):
            anahtar_sil(yol)
        if _oku(self._uzanti) == PROGID:
            anahtar_sil(self._uzanti)
        win.kabuga_bildir()


class AcilisHatirlatmasi:
    """Oturum açılınca açık kalmış öğeleri hatırlatan isteğe bağlı kayıt."""

    def __init__(self, yol=CALISTIR, exe=None):
        self._yol, self._exe = yol, exe

    def acik_mi(self):
        return _oku(self._yol, "KilitKasa") is not None

    def ayarla(self, acik):
        self._sil(ESKI_AD)
        if acik:
            _yaz(self._yol, {"KilitKasa": subprocess.list2cmdline(baslatma_komutu("hatirlat", exe=self._exe))})
        else:
            self._sil("KilitKasa")

    def _sil(self, ad):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, self._yol, 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, ad)
        except FileNotFoundError:
            pass
