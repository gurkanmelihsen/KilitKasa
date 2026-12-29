"""Windows dosya sistemi ve kabuk yardımcıları."""
import ctypes
import hashlib
import os
import shutil
import stat
import time
from ctypes import wintypes

SALT_OKUNUR, GIZLI, SISTEM, NORMAL, YENIDEN_AYRISTIRMA = 0x1, 0x2, 0x4, 0x80, 0x400
KORUNAN_OZELLIKLER = SALT_OKUNUR | GIZLI | SISTEM | 0x20 | 0x2000
MESGUL_HATALARI = (5, 32, 33)

_FILE_READ_DATA, _FILE_READ_ATTRIBUTES, _FILE_WRITE_ATTRIBUTES = 0x1, 0x80, 0x100
_TAM_PAYLASIM, _YAZMA_HARIC_PAYLASIM = 7, 5
_OPEN_EXISTING = 3
_BACKUP_SEMANTICS = 0x02000000
_SONSUZ = 0xFFFFFFFF
_SILME_ERISIMI = 0x10000
_PAYLASIM_IHLALI = 32
_YOL_BOYU = 32768
_AG_DISKI = 4
_GECERSIZ = ctypes.c_void_p(-1).value

_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
_k32.CreateFileW.restype = ctypes.c_void_p
_k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                             wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
_k32.GetFileInformationByHandleEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
_k32.SetFileTime.argtypes = [ctypes.c_void_p] * 4
_k32.CloseHandle.argtypes = [ctypes.c_void_p]
_k32.SetFileAttributesW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
_k32.CreateMutexW.restype = ctypes.c_void_p
_k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
_k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, wintypes.DWORD]
_k32.SetProcessShutdownParameters.argtypes = [wintypes.DWORD, wintypes.DWORD]
_k32.ReleaseMutex.argtypes = [ctypes.c_void_p]
_k32.LocalFree.argtypes = [ctypes.c_void_p]
_k32.FindFirstStreamW.restype = _k32.FindFirstFileNameW.restype = ctypes.c_void_p
_k32.FindFirstStreamW.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
_k32.FindNextStreamW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_k32.FindFirstFileNameW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR]
_k32.FindNextFileNameW.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD), wintypes.LPWSTR]
_k32.FindClose.argtypes = [ctypes.c_void_p]
_k32.GetVolumePathNameW.argtypes = [wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD]
_k32.GetDriveTypeW.argtypes = [wintypes.LPCWSTR]
_k32.GetVolumeInformationW.argtypes = [wintypes.LPCWSTR, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
                                       ctypes.c_void_p, wintypes.LPWSTR, wintypes.DWORD]


class _Blob(ctypes.Structure):
    _fields_ = [("boy", wintypes.DWORD), ("veri", ctypes.c_void_p)]


def _dpapi(ad, veri, ek):
    """Veriyi oturumdaki Windows hesabının anahtarıyla şifreler ya da çözer."""
    def blob(ham):
        tampon = ctypes.create_string_buffer(ham, len(ham))
        return _Blob(len(ham), ctypes.cast(tampon, ctypes.c_void_p)), tampon
    (girdi, _g), (ekli, _e), cikti = blob(veri), blob(ek), _Blob()
    islev = getattr(ctypes.WinDLL("crypt32", use_last_error=True), ad)
    arayuz_acma = 0x1
    if not islev(ctypes.byref(girdi), None, ctypes.byref(ekli), None, None, arayuz_acma, ctypes.byref(cikti)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(cikti.veri, cikti.boy)
    finally:
        _k32.LocalFree(cikti.veri)


def hesaba_kilitle(veri, ek):
    return _dpapi("CryptProtectData", veri, ek)


def hesaptan_coz(veri, ek):
    """Başka hesapta, başka bilgisayarda ya da değiştirilmiş veride OSError fırlatır."""
    return _dpapi("CryptUnprotectData", veri, ek)


def uzun_yol(yol):
    """260 karakter sınırına takılmayan mutlak yol."""
    yol = os.path.abspath(yol)
    if yol.startswith("\\\\?\\"):
        return yol
    if yol.startswith("\\\\"):
        return "\\\\?\\UNC\\" + yol[2:]
    return "\\\\?\\" + yol


def kisa_yol(yol):
    """uzun_yol önekini kaldırır; kabuk ve kullanıcı bu biçimi bekler."""
    if yol.startswith("\\\\?\\UNC\\"):
        return "\\\\" + yol[8:]
    return yol[4:] if yol.startswith("\\\\?\\") else yol


def ozellik_yaz(yol, ozellik):
    _k32.SetFileAttributesW(yol, (ozellik & KORUNAN_OZELLIKLER) or NORMAL)


def gizle(yol):
    _k32.SetFileAttributesW(yol, GIZLI)


def _filetime(ns):
    deger = ns // 100 + 116444736000000000
    return wintypes.FILETIME(deger & 0xFFFFFFFF, deger >> 32)


def zaman_yaz(yol, olusturma_ns, erisim_ns, degisim_ns):
    tutamac = _k32.CreateFileW(yol, _FILE_WRITE_ATTRIBUTES, _TAM_PAYLASIM, None,
                               _OPEN_EXISTING, _BACKUP_SEMANTICS, None)
    if tutamac in (None, _GECERSIZ):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        zamanlar = [ctypes.byref(_filetime(ns)) for ns in (olusturma_ns, erisim_ns, degisim_ns)]
        if not _k32.SetFileTime(tutamac, *zamanlar):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        _k32.CloseHandle(tutamac)


def yazan_yoksa_gec(yol):
    """Dosyayı yazmaya açık tutan bir program varsa paylaşım hatası (OSError) fırlatır."""
    tutamac = _k32.CreateFileW(yol, _FILE_READ_DATA, _YAZMA_HARIC_PAYLASIM, None, _OPEN_EXISTING, 0, None)
    if tutamac in (None, _GECERSIZ):
        raise ctypes.WinError(ctypes.get_last_error())
    _k32.CloseHandle(tutamac)


def tutan_yoksa_gec(yol):
    """Taşınmasını engelleyecek biçimde dosyayı açık tutan bir program varsa paylaşım hatası (OSError) fırlatır."""
    tutamac = _k32.CreateFileW(yol, _SILME_ERISIMI, _TAM_PAYLASIM, None, _OPEN_EXISTING, _BACKUP_SEMANTICS, None)
    if tutamac not in (None, _GECERSIZ):
        _k32.CloseHandle(tutamac)
    elif ctypes.get_last_error() == _PAYLASIM_IHLALI:
        raise ctypes.WinError(_PAYLASIM_IHLALI)


class _TemelBilgi(ctypes.Structure):
    _fields_ = [("olusturma", ctypes.c_longlong), ("erisim", ctypes.c_longlong), ("yazma", ctypes.c_longlong),
                ("degisim", ctypes.c_longlong), ("ozellik", wintypes.DWORD)]


def degisim_damgasi(yol):
    """NTFS'in içerik ya da bilgi her değiştiğinde güncellediği, programların geri almadığı damga."""
    tutamac = _k32.CreateFileW(yol, _FILE_READ_ATTRIBUTES, _TAM_PAYLASIM, None, _OPEN_EXISTING, _BACKUP_SEMANTICS, None)
    if tutamac in (None, _GECERSIZ):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        bilgi = _TemelBilgi()
        if not _k32.GetFileInformationByHandleEx(tutamac, 0, ctypes.byref(bilgi), ctypes.sizeof(bilgi)):
            raise ctypes.WinError(ctypes.get_last_error())
        return bilgi.degisim
    finally:
        _k32.CloseHandle(tutamac)


def degisimi_damgalar_mi(yol):
    """Her değişikliği kesin damgalayan yerel disk mi? FAT ve exFAT damga tutmaz, ağ diskininkine güvenilmez."""
    kok, tur = ctypes.create_unicode_buffer(_YOL_BOYU), ctypes.create_unicode_buffer(32)
    if not _k32.GetVolumePathNameW(yol, kok, _YOL_BOYU) or _k32.GetDriveTypeW(kok.value) == _AG_DISKI:
        return False
    return bool(_k32.GetVolumeInformationW(kok.value, None, 0, None, None, None, tur, 32)) and tur.value in ("NTFS", "ReFS")


class _AkisVerisi(ctypes.Structure):
    _fields_ = [("boy", ctypes.c_longlong), ("ad", ctypes.c_wchar * 296)]


def ek_akislar(yol):
    """Dosyaya bağlı ek NTFS veri akışları, {ad: boyut}. Windows internetten indirilme işaretini de burada tutar."""
    veri, sonuc = _AkisVerisi(), {}
    tutamac = _k32.FindFirstStreamW(yol, 0, ctypes.byref(veri), 0)
    if tutamac in (None, _GECERSIZ):
        if ctypes.get_last_error() in MESGUL_HATALARI:
            raise ctypes.WinError(ctypes.get_last_error())
        return sonuc
    try:
        while True:
            _, ad, tur = veri.ad.split(":")
            if ad and tur == "$DATA":
                sonuc[ad] = veri.boy
            if not _k32.FindNextStreamW(tutamac, ctypes.byref(veri)):
                return sonuc
    finally:
        _k32.FindClose(tutamac)


def sabit_baglar(yol):
    """Aynı dosyanın diskteki bütün adları (kendisi dahil); dosya sistemi listelemiyorsa boş liste."""
    boy, tampon, sonuc = wintypes.DWORD(_YOL_BOYU), ctypes.create_unicode_buffer(_YOL_BOYU), []
    tutamac = _k32.FindFirstFileNameW(yol, 0, ctypes.byref(boy), tampon)
    if tutamac in (None, _GECERSIZ):
        return sonuc
    try:
        while True:
            sonuc.append(os.path.splitdrive(kisa_yol(yol))[0] + tampon.value)
            boy.value = _YOL_BOYU
            if not _k32.FindNextFileNameW(tutamac, ctypes.byref(boy), tampon):
                return sonuc
    finally:
        _k32.FindClose(tutamac)


def bilgi_al(st):
    """Kasaya yazılan [oluşturma, erişim, değişim, özellik] kaydı."""
    return [st.st_birthtime_ns, st.st_atime_ns, st.st_mtime_ns, st.st_file_attributes]


def bilgi_uygula(yol, bilgi):
    """Tarihleri ve özellikleri geri yazar; başarısızlık içeriği etkilemediği için yutulur."""
    try:
        ozellik_yaz(yol, NORMAL)
        zaman_yaz(yol, *bilgi[:3])
        ozellik_yaz(yol, bilgi[3])
    except OSError:
        pass


def sil(yol):
    """Dosya ya da klasörü siler; silinemeyen yolları döndürür."""
    kalan = []
    if not os.path.lexists(yol):
        return kalan

    def yeniden_dene(islev, p, _hata):
        try:
            os.chmod(p, stat.S_IWRITE)
            islev(p)
        except OSError:
            kalan.append(p)

    if os.path.isdir(yol) and not os.path.islink(yol):
        shutil.rmtree(yol, onexc=yeniden_dene)
    else:
        try:
            os.chmod(yol, stat.S_IWRITE)
            os.remove(yol)
        except OSError:
            kalan.append(yol)
    return kalan


def sabirla(islev, *argumanlar, deneme=6):
    """Antivirüs ve eşitleme programlarının kısa süreli kilitlerini bekleyerek işlevi çağırır."""
    for sira in range(deneme):
        try:
            return islev(*argumanlar)
        except OSError as hata:
            if getattr(hata, "winerror", None) not in MESGUL_HATALARI or sira == deneme - 1:
                raise
            time.sleep(0.05 * 2 ** sira)


def kapanista_sona_kal():
    """Oturum kapanırken sırayı diğer programlardan sonraya alır; onlar kapanınca tuttukları dosyalar boşa çıkar."""
    uygulamalara_ayrilan_son_sira = 0x100
    _k32.SetProcessShutdownParameters(uygulamalara_ayrilan_son_sira, 0)


class AdliKilit:
    """Süreçler arası kilit (Windows mutex)."""

    def __init__(self, ad):
        self.ad = "Local\\KilitKasa-" + ad
        self._tutamac = None

    @classmethod
    def dizin(cls, yol):
        ozet = hashlib.sha256(os.path.normcase(kisa_yol(os.path.abspath(yol))).encode("utf-8"))
        return cls(ozet.hexdigest()[:32])

    def __enter__(self):
        self._tutamac = _k32.CreateMutexW(None, False, self.ad)
        if self._tutamac:
            _k32.WaitForSingleObject(self._tutamac, _SONSUZ)
        return self

    def __exit__(self, *_):
        if self._tutamac:
            _k32.ReleaseMutex(self._tutamac)
            _k32.CloseHandle(self._tutamac)
            self._tutamac = None


def kabuga_bildir(yol=None):
    """Explorer'a bir öğenin (ya da yol yoksa dosya türlerinin) değiştiğini haber verir."""
    bildir = ctypes.windll.shell32.SHChangeNotify
    if yol is None:
        bildir(0x08000000, 0, None, None)
        return
    yol = kisa_yol(yol)
    bildir(0x00002000, 0x0005, ctypes.c_wchar_p(yol), None)
    bildir(0x00001000, 0x0005, ctypes.c_wchar_p(os.path.dirname(yol)), None)
