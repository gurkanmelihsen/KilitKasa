"""Saat yanındaki simge, ekran kilidi ve kapanış bildirimleri. Kendi iş parçacığında, Tk'dan bağımsız çalışır."""
import ctypes
import threading
from ctypes import wintypes

from ..gunluk import hata_kaydet

_WM_YOK_ET, _WM_KAPAT, _WM_KOMUT, _WM_OTURUM = 0x0002, 0x0010, 0x0111, 0x02B1
_WM_KAPANIS_SORUSU, _WM_KAPANIS = 0x0011, 0x0016
_KUCUK_SIMGE = (49, 50)
_WM_SIMGE, _WM_YENILE, _WM_BILDIR = 0x8001, 0x8002, 0x8003
_SOL_BIRAKILDI, _SAG_BIRAKILDI = 0x0202, 0x0205
_OTURUM_KILITLENDI = 7
_EKLE, _DEGISTIR, _SIL = 0, 1, 2
_MESAJ, _SIMGE, _IPUCU, _BALON = 0x1, 0x2, 0x4, 0x10
_AYIRICI = 0x800

_LRESULT = ctypes.c_ssize_t
_YORDAM = ctypes.WINFUNCTYPE(_LRESULT, wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t)


class _Sinif(ctypes.Structure):
    _fields_ = [("bicim", wintypes.UINT), ("yordam", _YORDAM), ("ek1", ctypes.c_int), ("ek2", ctypes.c_int),
                ("ornek", ctypes.c_void_p), ("simge", ctypes.c_void_p), ("imlec", ctypes.c_void_p),
                ("firca", ctypes.c_void_p), ("menu", wintypes.LPCWSTR), ("ad", wintypes.LPCWSTR)]


class _SimgeVerisi(ctypes.Structure):
    _fields_ = [("boy", wintypes.DWORD), ("pencere", wintypes.HWND), ("kimlik", wintypes.UINT), ("bayrak", wintypes.UINT),
                ("mesaj", wintypes.UINT), ("simge", ctypes.c_void_p), ("ipucu", wintypes.WCHAR * 128),
                ("durum", wintypes.DWORD), ("durum_maskesi", wintypes.DWORD), ("metin", wintypes.WCHAR * 256),
                ("surum", wintypes.UINT), ("baslik", wintypes.WCHAR * 64), ("bilgi", wintypes.DWORD),
                ("guid", ctypes.c_byte * 16), ("balon_simgesi", ctypes.c_void_p)]


_u32, _s32 = ctypes.WinDLL("user32"), ctypes.WinDLL("shell32")
_k32, _wts = ctypes.WinDLL("kernel32"), ctypes.WinDLL("wtsapi32")
_k32.GetModuleHandleW.restype = ctypes.c_void_p
_u32.DefWindowProcW.restype = _LRESULT
_u32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
_u32.CreateWindowExW.restype = ctypes.c_void_p
_u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, *[ctypes.c_int] * 4,
                                 ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
_u32.LoadImageW.restype = ctypes.c_void_p
_u32.LoadImageW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
_u32.CreatePopupMenu.restype = ctypes.c_void_p
_u32.AppendMenuW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
_u32.TrackPopupMenu.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                ctypes.c_void_p]
_u32.DestroyMenu.argtypes = [ctypes.c_void_p]
_u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
_u32.ShutdownBlockReasonCreate.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
_u32.ShutdownBlockReasonDestroy.argtypes = [wintypes.HWND]
_s32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(_SimgeVerisi)]
_wts.WTSRegisterSessionNotification.argtypes = [wintypes.HWND, wintypes.DWORD]
_wts.WTSUnRegisterSessionNotification.argtypes = [wintypes.HWND]


class Tepsi:
    """Olayları `bildir(ad)` ile verir: "tikla", "ekran_kilitlendi" ya da menüdeki komutun adı.

    Oturum kapanırken `kapanis_nedeni()` metin döndürürse Windows programı hemen sonlandırmaz ve bu metni gösterir;
    ardından çağrılan `kapaniyor()` dönene kadar bekler. İkisi de simgenin iş parçacığında çalışır.
    """

    def __init__(self, simge_yolu, bildir, kapanis_nedeni=lambda: "", kapaniyor=lambda: None):
        self._simge_yolu, self._bildir = simge_yolu, bildir
        self._kapanis_nedeni, self._kapaniyor = kapanis_nedeni, kapaniyor
        self._ipucu, self._menu, self._balonlar = "KilitAraci", [], []
        self._gorunur, self._kilit, self._hazir = False, threading.Lock(), threading.Event()
        self.tutamac = None
        threading.Thread(target=self._calis, daemon=True).start()
        self._hazir.wait(5)

    def goster(self, ipucu, menu):
        """Simgeyi gösterir ya da günceller; menü (ad, metin) listesidir, None ayırıcıdır."""
        with self._kilit:
            if self._gorunur and (ipucu, menu) == (self._ipucu, self._menu):
                return
            self._ipucu, self._menu, self._gorunur = ipucu, list(menu), True
        self._gonder(_WM_YENILE)

    def gizle(self):
        with self._kilit:
            if not self._gorunur:
                return
            self._gorunur = False
        self._gonder(_WM_YENILE)

    def bildirim(self, baslik, metin):
        with self._kilit:
            self._balonlar.append((baslik[:63], metin[:255]))
        self._gonder(_WM_BILDIR)

    def kapat(self):
        self._gonder(_WM_KAPAT)

    def _gonder(self, mesaj):
        if self.tutamac:
            _u32.PostMessageW(self.tutamac, mesaj, 0, 0)

    def _calis(self):
        ornek = _k32.GetModuleHandleW(None)
        self._yordam_ref = _YORDAM(self._yordam)
        ad = f"KilitAraciTepsi{id(self)}"
        sinif = _Sinif(yordam=self._yordam_ref, ornek=ornek, ad=ad)
        _u32.RegisterClassW(ctypes.byref(sinif))
        # Yalnızca ileti alan pencere değil gizli pencere: Explorer yeniden başlayınca gelen yayın ona ulaşmaz.
        self.tutamac = _u32.CreateWindowExW(0, ad, "KilitAraci", 0, 0, 0, 0, 0, None, None, ornek, None)
        self._simge = _u32.LoadImageW(None, self._simge_yolu, 1, *map(_u32.GetSystemMetrics, _KUCUK_SIMGE), 0x10)
        self._gorev_cubugu = _u32.RegisterWindowMessageW("TaskbarCreated")
        _wts.WTSRegisterSessionNotification(self.tutamac, 0)
        self._eklendi = False
        self._hazir.set()
        mesaj = wintypes.MSG()
        while _u32.GetMessageW(ctypes.byref(mesaj), None, 0, 0) > 0:
            _u32.TranslateMessage(ctypes.byref(mesaj))
            _u32.DispatchMessageW(ctypes.byref(mesaj))

    def _veri(self, bayrak=0, **alanlar):
        return _SimgeVerisi(boy=ctypes.sizeof(_SimgeVerisi), pencere=self.tutamac, kimlik=1, bayrak=bayrak, **alanlar)

    def _yenile(self):
        with self._kilit:
            gorunur, ipucu = self._gorunur, self._ipucu[:127]
        if gorunur:
            veri = self._veri(_MESAJ | _SIMGE | _IPUCU, mesaj=_WM_SIMGE, simge=self._simge, ipucu=ipucu)
            if not (self._eklendi and _s32.Shell_NotifyIconW(_DEGISTIR, ctypes.byref(veri))):
                self._eklendi = bool(_s32.Shell_NotifyIconW(_EKLE, ctypes.byref(veri)))
        elif self._eklendi:
            _s32.Shell_NotifyIconW(_SIL, ctypes.byref(self._veri()))
            self._eklendi = False

    def _balon_goster(self):
        with self._kilit:
            balonlar, self._balonlar = self._balonlar, []
        for baslik, metin in balonlar:
            if self._eklendi:
                _s32.Shell_NotifyIconW(_DEGISTIR, ctypes.byref(self._veri(_BALON, baslik=baslik, metin=metin)))

    def _menu_ac(self):
        with self._kilit:
            ogeler = list(self._menu)
        menu, konum = _u32.CreatePopupMenu(), wintypes.POINT()
        for sira, oge in enumerate(ogeler, 1):
            _u32.AppendMenuW(menu, 0 if oge else _AYIRICI, sira if oge else 0, oge[1].replace("&", "&&") if oge else None)
        _u32.GetCursorPos(ctypes.byref(konum))
        _u32.SetForegroundWindow(self.tutamac)  # yoksa menü dışarı tıklanınca kapanmaz
        donus_degeri = 0x100
        secilen = _u32.TrackPopupMenu(menu, donus_degeri, konum.x, konum.y, 0, self.tutamac, None)
        _u32.DestroyMenu(menu)
        if secilen:
            self._bildir(ogeler[secilen - 1][0])

    def _kapanis_soruldu(self, h):
        """Windows cevabı hemen bekler; asıl iş oturumun kapanacağı kesinleşince yapılır."""
        try:
            neden = self._kapanis_nedeni()
            if neden:
                _u32.ShutdownBlockReasonCreate(h, neden)
        except Exception as hata:
            hata_kaydet(hata)

    def _oturum_kapaniyor(self, h, kesin):
        try:
            if kesin:
                self._kapaniyor()
        except Exception as hata:
            hata_kaydet(hata)
        finally:
            _u32.ShutdownBlockReasonDestroy(h)

    def _yordam(self, h, mesaj, w, l):
        if mesaj == _WM_SIMGE:
            if l == _SOL_BIRAKILDI:
                self._bildir("tikla")
            elif l == _SAG_BIRAKILDI:
                self._menu_ac()
        elif mesaj == _WM_YENILE:
            self._yenile()
        elif mesaj == _WM_BILDIR:
            self._balon_goster()
        elif mesaj == _WM_OTURUM:
            if w == _OTURUM_KILITLENDI:
                self._bildir("ekran_kilitlendi")
        elif mesaj == _WM_KAPANIS_SORUSU:
            self._kapanis_soruldu(h)
            return 1
        elif mesaj == _WM_KAPANIS:
            self._oturum_kapaniyor(h, bool(w))
        elif mesaj == self.__dict__.get("_gorev_cubugu"):
            self._eklendi = False
            self._yenile()
        elif mesaj == _WM_KAPAT:
            _s32.Shell_NotifyIconW(_SIL, ctypes.byref(self._veri()))
            _wts.WTSUnRegisterSessionNotification(h)
            _u32.DestroyWindow(h)
        elif mesaj == _WM_YOK_ET:
            _u32.PostQuitMessage(0)
        else:
            return _u32.DefWindowProcW(h, mesaj, w, l)
        return 0
