"""Programı kullanıcının kendi klasörüne kurar ve kaldırır; yönetici izni istemez."""
import ctypes
import os
import shutil
import subprocess
import sys

from . import SURUM, windows as win
from .dil import cevir, isaret
from .ingilizce import METINLER
from .hatalar import KilitHatasi
from .kasa import UZANTI
from .kabuk import CALISTIR, SINIFLAR, AcilisHatirlatmasi, SagTikMenusu, _yaz, anahtar_sil
from .yasaklar import uygulama_klasoru

EXE = "KilitAraci.exe"
_IC = "_internal"
_BELGELER = ("LICENSE", "README.md", "README.en.md")
_PARCALAR = (_IC, EXE, *_BELGELER)
_PAKET = "kurulum"
_KALDIRMA = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\KilitAraci"
_MASAUSTU = 0x10
_KALDIR_ADI = isaret("KilitAraci'yı kaldır")
_PENCERESIZ = 0x08000000
_KISAYOL = ("$k = (New-Object -ComObject WScript.Shell).CreateShortcut($env:KA_KISAYOL); $k.TargetPath = $env:KA_HEDEF; $k.Arguments = $env:KA_KOMUT; "
            "$k.WorkingDirectory = $env:USERPROFILE; $k.Save()")


def paket_klasoru():
    """Tek dosyalık kurulum programının içindeki paket; normal programda None."""
    yol = os.path.join(getattr(sys, "_MEIPASS", ""), _PAKET)
    return yol if getattr(sys, "frozen", False) and os.path.isdir(yol) else None


def _masaustu():
    tampon = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, _MASAUSTU, None, 0, tampon)
    return tampon.value


class Kurulum:
    """`KILITARACI_KURULUM` verilirse her şey, kayıt defteri dahil, denemeye ayrılmış yerlere yazılır."""

    def __init__(self):
        deneme = os.environ.get("KILITARACI_KURULUM")
        if deneme:
            self.hedef, masaustu, menu = (os.path.join(deneme, ad) for ad in ("Program", "Masaustu", "Baslat"))
            os.makedirs(masaustu, exist_ok=True)
            os.makedirs(menu, exist_ok=True)
        else:
            self.hedef = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KilitAraci")
            masaustu = _masaustu()
            menu = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs")
        self.kok = r"Software\KilitAraciDeneme" + "\\" if deneme else ""
        self.exe = os.path.join(self.hedef, EXE)
        self.masaustu_kisayolu, self.menu_kisayolu = (os.path.join(k, "KilitAraci.lnk") for k in (masaustu, menu))
        # Dil sonradan değişmiş olabilir; iki dildeki ad da bilinir ki geride kısayol kalmasın.
        self.kaldirma_kisayollari = [os.path.join(menu, ad + ".lnk") for ad in (_KALDIR_ADI, METINLER[_KALDIR_ADI])]
        self.menu = SagTikMenusu(self.kok + SINIFLAR, self.exe)
        self.hatirlatma = AcilisHatirlatmasi(self.kok + CALISTIR, self.exe)

    def kurulu_mu(self):
        return os.path.isfile(self.exe)

    def bu_kopya_mi(self):
        """Çalışan program, kurulum programının kurduğu kopya mı? Aynı klasörün kısa ve uzun adı eş sayılır."""
        try:
            return os.path.samefile(uygulama_klasoru(), self.hedef)
        except OSError:
            return False

    def kur(self, paket, masaustu, hatirlat):
        self._dosyalari_koy(paket)
        self.menu.kur()
        self.hatirlatma.ayarla(hatirlat)
        self._kisayol(self.menu_kisayolu)
        for yol in self.kaldirma_kisayollari:
            win.sil(yol)
        self._kisayol(self.kaldirma_kisayollari[_KALDIR_ADI != cevir(_KALDIR_ADI)], "programi-kaldir")
        if masaustu:
            self._kisayol(self.masaustu_kisayolu)
        else:
            win.sil(self.masaustu_kisayolu)
        _yaz(self.kok + _KALDIRMA, {
            "DisplayName": "KilitAraci", "DisplayVersion": SURUM, "Publisher": "gurkanmelihsen", "DisplayIcon": self.exe,
            "InstallLocation": self.hedef, "UninstallString": subprocess.list2cmdline([self.exe, "programi-kaldir"])})

    def _dosyalari_koy(self, paket):
        """Yeni dosyalar önce yana yazılır; eski sürüm ancak hepsi hazır olunca yerini bırakır."""
        yeni, eski = os.path.join(self.hedef, ".yeni"), os.path.join(self.hedef, ".eski")
        for yol in (yeni, eski):
            if win.sil(yol):
                raise KilitHatasi("Kurulum klasörüne yazılamadı:\n{yol}", yol=self.hedef)
        # Tek dosyalık program kendini açtığında yanında duran her şey, kurulacak programın _internal klasörünün aynısıdır.
        shutil.copytree(os.path.dirname(paket), os.path.join(yeni, _IC), ignore=self._paketi_atla(paket))
        for ad in (EXE, *_BELGELER):
            shutil.copy2(os.path.join(paket, ad), yeni)
        os.makedirs(eski)
        tasinan = []
        try:
            for ad in _PARCALAR:
                if os.path.lexists(os.path.join(self.hedef, ad)):
                    win.sabirla(os.rename, os.path.join(self.hedef, ad), os.path.join(eski, ad))
                    tasinan.append(ad)
            for ad in _PARCALAR:
                win.sabirla(os.rename, os.path.join(yeni, ad), os.path.join(self.hedef, ad))
        except OSError as e:
            for ad in tasinan:
                win.sil(os.path.join(self.hedef, ad))
                os.rename(os.path.join(eski, ad), os.path.join(self.hedef, ad))
            win.sil(yeni)
            win.sil(eski)
            raise KilitHatasi("KilitAraci şu an açık. Açık öğelerini kilitle, penceresini kapat ve yeniden dene.") from e
        win.sil(yeni)
        win.sil(eski)

    @staticmethod
    def _paketi_atla(paket):
        return lambda dizin, adlar: {_PAKET} if os.path.normcase(dizin) == os.path.normcase(os.path.dirname(paket)) else set()

    def _kisayol(self, yol, komut=""):
        sonuc = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", _KISAYOL],
                               env={**os.environ, "KA_KISAYOL": yol, "KA_HEDEF": self.exe, "KA_KOMUT": komut}, creationflags=_PENCERESIZ,
                               stdin=subprocess.DEVNULL, capture_output=True)
        if sonuc.returncode or not os.path.exists(yol):
            raise KilitHatasi("Kısayol oluşturulamadı:\n{yol}", yol=yol)

    def calistir(self):
        """Kurulan programı başlatır; kurulum programının geçici klasörüne bağlı kalmaz."""
        subprocess.Popen([self.exe], cwd=os.path.expanduser("~"), env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})

    def kaldir(self):
        """Kayıtları ve kısayolları siler. Kasalar, şifre bilgisi ve ayarlar kalır; dosyalar program kapanınca silinir."""
        self.menu.kaldir()
        self.hatirlatma.ayarla(False)
        for yol in (self.menu_kisayolu, self.masaustu_kisayolu, *self.kaldirma_kisayollari):
            win.sil(yol)
        anahtar_sil(self.kok + _KALDIRMA)
        if self.bu_kopya_mi():
            self._kapaninca_sil()

    def _kapaninca_sil(self):
        """Çalışan program kendini silemez; bunu kapanmasını bekleyen bir komut yapar. Yalnızca kurulan dosyalara dokunur."""
        komut = ("Wait-Process -Id $env:KA_SUREC -ErrorAction SilentlyContinue; Start-Sleep 1; "
                 "foreach ($ad in $env:KA_PARCALAR -split '\\|') { "
                 "Remove-Item -LiteralPath (Join-Path $env:KA_KLASOR $ad) -Recurse -Force -ErrorAction SilentlyContinue }; "
                 "if (-not (Get-ChildItem -LiteralPath $env:KA_KLASOR -Force)) { Remove-Item -LiteralPath $env:KA_KLASOR }")
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", komut],
                         env={**os.environ, "KA_SUREC": str(os.getpid()), "KA_PARCALAR": "|".join(_PARCALAR), "KA_KLASOR": self.hedef},
                         cwd=os.environ["SystemRoot"], creationflags=_PENCERESIZ, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class KasaTaramasi:
    """Takılı disklerdeki bütün .kilit dosyalarını bulur; programın listesinde olmayanlar da çıkar."""

    _ATLANAN = {"windows", "program files", "program files (x86)", "programdata", "appdata", "$recycle.bin",
                "system volume information"}
    _TAKILAN, _SABIT = 2, 3

    def __init__(self):
        self.klasor_sayisi, self.iptal = 0, False

    @classmethod
    def kokler(cls):
        deneme = os.environ.get("KILITARACI_KURULUM")
        if deneme:
            return [os.path.dirname(deneme)]
        harfler = ctypes.windll.kernel32.GetLogicalDrives()
        diskler = [f"{chr(65 + n)}:\\" for n in range(26) if harfler >> n & 1]
        return [d for d in diskler if ctypes.windll.kernel32.GetDriveTypeW(d) in (cls._TAKILAN, cls._SABIT)]

    def tara(self):
        bulunan = []
        for kok in self.kokler():
            for dizin, altlar, adlar in os.walk(kok):
                if self.iptal:
                    return bulunan
                self.klasor_sayisi += 1
                altlar[:] = [ad for ad in altlar if ad.lower() not in self._ATLANAN]
                bulunan += [os.path.join(dizin, ad) for ad in adlar if ad.lower().endswith(UZANTI)]
        return bulunan


def acik_oge_uyarisi(adet):
    """Açık öğe varken kaldırmak onları şifresiz ve izlenmeden bırakırdı."""
    return cevir("{adet} öğe şu an açık ve şifresiz. Önce onları kilitle.", adet=adet) if adet else ""
