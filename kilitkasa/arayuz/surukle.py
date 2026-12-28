"""Pencereye Explorer'dan dosya ve klasör bırakma."""
import ctypes
from ctypes import wintypes

_WM_BIRAKILDI, _WM_YOK_OLDU, _WNDPROC = 0x0233, 0x0082, -4
_HEPSI = 0xFFFFFFFF
_ISLEV = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t)

_u32, _s32 = ctypes.WinDLL("user32"), ctypes.WinDLL("shell32")
_u32.SetWindowLongPtrW.restype = ctypes.c_void_p
_u32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
_u32.CallWindowProcW.restype = ctypes.c_ssize_t
_u32.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
_s32.DragQueryFileW.argtypes = [ctypes.c_size_t, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
_s32.DragFinish.argtypes = [ctypes.c_size_t]

_yasayanlar = {}


def birakmayi_ac(pencere, kok, birakildi):
    """Bırakılan yolları `birakildi(yollar)` ile verir.

    Pencere yordamından Tk çağrılırsa Python 3.12+ çöküyor; yollar bu yüzden kökün iş sırasına konur.
    """
    tutamac = int(pencere.wm_frame(), 16)

    @_ISLEV
    def yordam(h, mesaj, w, l):
        if mesaj == _WM_BIRAKILDI:
            kok.arayuzde(birakildi, _yollar(w))
            return 0
        sonuc = _u32.CallWindowProcW(eski, h, mesaj, w, l)
        if mesaj == _WM_YOK_OLDU:
            kok.arayuzde(_yasayanlar.pop, h, None)
        return sonuc
    _s32.DragAcceptFiles(wintypes.HWND(tutamac), True)
    eski = _u32.SetWindowLongPtrW(tutamac, _WNDPROC, ctypes.cast(yordam, ctypes.c_void_p))
    _yasayanlar[tutamac] = yordam
    return tutamac


def _yollar(birakma):
    try:
        yollar = []
        for sira in range(_s32.DragQueryFileW(birakma, _HEPSI, None, 0)):
            boy = _s32.DragQueryFileW(birakma, sira, None, 0) + 1
            tampon = ctypes.create_unicode_buffer(boy)
            _s32.DragQueryFileW(birakma, sira, tampon, boy)
            yollar.append(tampon.value)
        return yollar
    finally:
        _s32.DragFinish(birakma)
