"""Renkler, yazı tipleri, asma kilit çizimi ve ortak pencere davranışı.

Renk durumu anlatır: çam yeşili kilitli, kehribar açık demektir.
"""
import ctypes
import functools
import gc
import os
import queue
import sys
import threading
import time
import tkinter
from tkinter import font as tkfont, messagebox

import customtkinter as ctk
from PIL import Image, ImageDraw

from ..depo import Ayarlar
from ..dil import cevir
from ..gunluk import hata_kaydet

ZEMIN = ("#E9EFED", "#101918")
YUZEY = ("#FFFFFF", "#192523")
CIZGI = ("#D2DDDA", "#2A3A37")
METIN = ("#13231F", "#E4EEEB")
SOLUK = ("#52655F", "#93A8A2")
KILITLI = ("#14695A", "#3FB59C")
KILITLI_UZERI = ("#0E5346", "#5CC9B2")
KILITLI_METIN = ("#FFFFFF", "#0B1715")
KILITLI_ZEMIN = ("#DCEDE8", "#1B3933")
ACIK = ("#935400", "#EBA940")
ACIK_ZEMIN = ("#FBEBD0", "#3A2C14")
HATA = ("#A9261C", "#F58A80")
HATA_ZEMIN = ("#F9E3E0", "#3B1F1C")
SECIM_UZERI = ("#DDE7E4", "#233330")
ANAHTAR_KAPALI = ("#7F918B", "#5A6E69")

KOSE = 10
_COP_ARASI = 1.0


class Simge:
    """Windows'un kendi simge yazı tipindeki karakterler."""

    KLASOR, BELGE, RESIM, VIDEO, SES, PDF = "\uE8B7", "\uE8A5", "\uEB9F", "\uE714", "\uE8D6", "\uEA90"
    USB, AYAR, DAHA, GERI, TAMAM, ANAHTAR, YUKLE = "\uE88E", "\uE713", "\uE712", "\uE72B", "\uE73E", "\uE8D7", "\uE898"
    ILERI, CARPI, UYARI, YENILE = "\uE72A", "\uE711", "\uE7BA", "\uE72C"

    _TURLER = {RESIM: "png jpg jpeg gif bmp webp heic svg tif tiff", VIDEO: "mp4 mkv avi mov webm wmv",
               SES: "mp3 wav flac m4a ogg", PDF: "pdf"}
    _UZANTILAR = {uzanti: simge for simge, uzantilar in _TURLER.items() for uzanti in uzantilar.split()}

    @classmethod
    def dosya(cls, ad):
        return cls._UZANTILAR.get(os.path.splitext(ad)[1].lower().lstrip("."), cls.BELGE)


def kilit_ciz(boyut, renk, acik=False):
    """Asma kilidi 8 kat büyük çizip küçültür; her boyutta keskin kalır."""
    k = 8
    b = boyut * k
    resim = Image.new("RGBA", (b, b), (0, 0, 0, 0))
    c = ImageDraw.Draw(resim)
    kalin = round(b * 0.1)
    sol, sag = b * 0.29, b * 0.71
    ust = b * (0.02 if acik else 0.1)
    orta = ust + (sag - sol) / 2
    c.arc((sol, ust, sag, ust + sag - sol), 180, 360, fill=renk, width=kalin)
    c.rectangle((sol, orta, sol + kalin, b * 0.5), fill=renk)
    c.rectangle((sag - kalin, orta, sag, b * (0.33 if acik else 0.5)), fill=renk)
    c.rounded_rectangle((b * 0.16, b * 0.44, b * 0.84, b * 0.94), radius=b * 0.1, fill=renk)
    c.ellipse((b * 0.43, b * 0.58, b * 0.57, b * 0.72), fill=(0, 0, 0, 0))
    c.rectangle((b * 0.47, b * 0.68, b * 0.53, b * 0.81), fill=(0, 0, 0, 0))
    return resim.resize((boyut, boyut), Image.LANCZOS)


def kilit_simgesi(boyut, acik=False, renk=None):
    acik_renk, koyu_renk = renk or (ACIK if acik else KILITLI)
    return ctk.CTkImage(kilit_ciz(boyut * 2, acik_renk, acik), kilit_ciz(boyut * 2, koyu_renk, acik),
                        size=(boyut, boyut))


def _anahtar_ciz(renk, dugme_rengi, acik, k=8):
    resim = Image.new("RGBA", (40 * k, 22 * k), (0, 0, 0, 0))
    c = ImageDraw.Draw(resim)
    c.rounded_rectangle((0, 0, 40 * k - 1, 22 * k - 1), radius=11 * k, fill=renk)
    sol = (21 if acik else 3) * k
    c.ellipse((sol, 3 * k, sol + 16 * k, 19 * k), fill=dugme_rengi)
    return resim.resize((80, 44), Image.LANCZOS)


@functools.cache
def _anahtar_resmi(acik):
    renkler = zip(KILITLI if acik else ANAHTAR_KAPALI, KILITLI_METIN if acik else (YUZEY[0], METIN[1]))
    return ctk.CTkImage(*(_anahtar_ciz(renk, ic, acik) for renk, ic in renkler), size=(40, 22))


def varlik(ad):
    kok = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(kok, "varlik", ad)


class Yazi:
    """Windows 11 yazı tipi yoksa Segoe UI'ye düşer."""

    def __init__(self):
        aileler = set(tkfont.families())
        baslik = next((a for a in ("Segoe UI Variable Display", "Segoe UI") if a in aileler), None)
        metin = next((a for a in ("Segoe UI Variable Text", "Segoe UI") if a in aileler), None)
        self.buyuk = ctk.CTkFont(baslik, 24, "bold")
        self.baslik = ctk.CTkFont(baslik, 18, "bold")
        self.govde = ctk.CTkFont(metin, 14)
        self.kalin = ctk.CTkFont(metin, 14, "bold")
        self.kucuk = ctk.CTkFont(metin, 12)
        self.kod = ctk.CTkFont("Consolas", 17, "bold")
        self.simge = ctk.CTkFont(next((a for a in ("Segoe Fluent Icons", "Segoe MDL2 Assets") if a in aileler), None), 18)


@functools.cache
def _simge_yukle(boy):
    yukle = ctypes.WinDLL("user32").LoadImageW
    yukle.restype = ctypes.c_void_p
    return yukle(None, ctypes.c_wchar_p(varlik("kilit.ico")), 1, boy, boy, 0x10)


def gorev_cubugu_simgesi(pencere):
    """Tk büyük boy simge verir, Windows onu görev çubuğuna küçültürken bulandırır; tam gereken boy verilir."""
    u32, tutamac = ctypes.WinDLL("user32"), ctypes.c_void_p(int(pencere.wm_frame(), 16))
    simge = _simge_yukle(round(24 * (u32.GetDpiForWindow(tutamac) or 96) / 96))
    if simge:
        u32.SendMessageW(tutamac, 0x80, ctypes.c_size_t(1), ctypes.c_void_p(simge))
    return simge


def klavyeye_ac(parca, calistir):
    """CustomTkinter düğmeleri Tab ile seçilemez; bu, odak, Boşluk ve Enter desteği ekler."""
    tuval, onceki = parca._canvas, {}

    def odaklandi(_):
        onceki.update(border_width=parca.cget("border_width"), border_color=parca.cget("border_color"))
        parca.configure(border_width=2, border_color=METIN)

    def basildi(_):
        calistir()
        return "break"
    tuval.configure(takefocus=1)
    tuval.bind("<FocusIn>", odaklandi, add="+")
    tuval.bind("<FocusOut>", lambda _: onceki and parca.configure(**onceki), add="+")
    tuval.bind("<space>", basildi)
    return tuval, basildi


def dugme(ust, metin, komut, tur="ikincil", yazi=None, **secenek):
    gorunum = {
        "birincil": {"fg_color": KILITLI, "hover_color": KILITLI_UZERI, "text_color": KILITLI_METIN},
        "ikincil": {"fg_color": "transparent", "hover_color": SECIM_UZERI, "text_color": METIN,
                    "border_width": 1, "border_color": CIZGI},
        "yalin": {"fg_color": "transparent", "hover_color": SECIM_UZERI, "text_color": SOLUK},
    }[tur]
    ayar = {"height": 36, "width": 96, "corner_radius": 8, "font": yazi, **gorunum, **secenek}
    parca = ctk.CTkButton(ust, text=metin, command=komut, **ayar)
    tuval, basildi = klavyeye_ac(parca, parca.invoke)
    tuval.bind("<Return>", basildi)
    return parca


def anahtar(ust, acik, degisince):
    """Açma kapama anahtarı; yeni durumu `degisince` işlevine verir."""
    durum = [bool(acik)]

    def degisti():
        durum[0] = not durum[0]
        parca.configure(image=_anahtar_resmi(durum[0]))
        degisince(durum[0])
    parca = dugme(ust, "", degisti, "yalin", image=_anahtar_resmi(durum[0]), width=52, height=32, hover=False)
    parca.acik_mi = lambda: durum[0]
    return parca


class Kayan(ctk.CTkFrame):
    """Dikey kaydırılan alan; içerik `ic` çerçevesine konur.

    CTkScrollableFrame yerine kullanılır: o, silinince dış çerçevesini ekranda bırakır ve her fare hareketinde baştan çizer.
    """

    _TEKERLEK_ADIMI, _KARE_MS, _EN_KISA = 72, 12, 36

    def __init__(self, ust, zemin=ZEMIN, **secenek):
        super().__init__(ust, **{"fg_color": zemin, "corner_radius": 0, **secenek})
        self._zemin, self._konum, self._hedef = zemin, 0.0, 0.0
        self._tut, self._istenen, self._uzerinde, self._isler = 0, None, False, {}
        self._tuval = tkinter.Canvas(self, width=1, height=1, highlightthickness=0, borderwidth=0, yscrollincrement=1)
        self._cubuk = tkinter.Canvas(self, width=self._olcekle(12), height=1, highlightthickness=0, borderwidth=0)
        self._tutamak = self._cubuk.create_line(0, 0, 0, 0, capstyle="round", state="hidden")
        kenar = self._olcekle(self.cget("corner_radius") / 2 + self.cget("border_width"))
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._tuval.grid(row=0, column=0, sticky="nsew", padx=(kenar, 0), pady=kenar)
        self._cubuk.grid(row=0, column=1, sticky="ns", padx=(0, kenar), pady=kenar)
        self.ic = ctk.CTkFrame(self._tuval, fg_color=zemin, bg_color=zemin, corner_radius=0)
        self._oge = self._tuval.create_window(0, 0, window=self.ic, anchor="nw")
        self._tuval.bind("<Configure>", lambda e: (self._tuval.itemconfigure(self._oge, width=e.width), self._olculdu()))
        self.ic.bind("<Configure>", lambda _: self._olculdu())
        for olay, islev in (("<Button-1>", self._tutuldu), ("<B1-Motion>", self._suruklendi),
                            ("<Enter>", lambda _: self._vurgula(True)), ("<Leave>", lambda _: self._vurgula(False)),
                            ("<ButtonRelease-1>", lambda _: self._vurgula(self._uzerinde))):
            self._cubuk.bind(olay, islev)
        self._boya()

    @classmethod
    def bul(cls, parca):
        """Parçayı içeren kaydırma alanı; yoksa None. Tk bazı olaylarda parça yerine adını verir."""
        while parca is not None and not isinstance(parca, (cls, str)):
            parca = parca.master
        return parca if isinstance(parca, cls) else None

    def destroy(self):
        for is_ in self._isler.values():
            self.after_cancel(is_)
        self._isler.clear()
        super().destroy()

    def _olcekle(self, deger):
        return round(self._apply_widget_scaling(deger))

    def _set_appearance_mode(self, mode_string):
        super()._set_appearance_mode(mode_string)
        self._boya()

    def _boya(self):
        zemin = self._apply_appearance_mode(self._zemin)
        self._tuval.configure(bg=zemin)
        self._cubuk.configure(bg=zemin)
        self._cubuk.itemconfigure(self._tutamak, fill=self._apply_appearance_mode(SOLUK if self._uzerinde else ANAHTAR_KAPALI),
                                  width=self._olcekle(8 if self._uzerinde else 4))

    def _vurgula(self, uzerinde):
        self._uzerinde = uzerinde
        self._boya()

    def _boylar(self):
        """(içeriğin boyu, görünen boy, kaydırılabilecek en büyük konum)"""
        icerik, gorunen = self.ic.winfo_reqheight(), self._tuval.winfo_height()
        return icerik, gorunen, max(icerik - gorunen, 0)

    def _olculdu(self):
        icerik, gorunen, _ = self._boylar()
        self._tuval.configure(scrollregion=(0, 0, self._tuval.winfo_width(), max(icerik, gorunen)))
        self.git(self._hedef)

    def git(self, konum, yumusak=False):
        """İçeriği verilen piksele kaydırır."""
        self._hedef = min(max(konum, 0.0), self._boylar()[2])
        if yumusak:
            self._sonra("akis", self._KARE_MS, self._ilerle)
        else:
            self._konum = self._hedef
            self._ciz()

    def _sonra(self, ad, ms, islev):
        """Aynı işten bir tane bekletir; üst üste gelen fare olayları tek çizime iner."""
        if ad not in self._isler:
            def calis():
                self._isler.pop(ad, None)
                islev()
            self._isler[ad] = self.after(ms, calis) if ms else self.after_idle(calis)

    def _ilerle(self):
        fark = self._hedef - self._konum
        self._konum = self._hedef if abs(fark) < 2 else self._konum + fark * 0.35
        self._ciz()
        if self._konum != self._hedef:
            self._sonra("akis", self._KARE_MS, self._ilerle)

    def _tutamak_yeri(self):
        """(tutamağın üstü, boyu, gidebileceği yol)"""
        icerik, gorunen, son = self._boylar()
        boy = max(gorunen * gorunen / max(icerik, 1), self._olcekle(self._EN_KISA))
        yol = max(gorunen - boy, 1)
        return (self._konum / son * yol if son else 0), boy, yol

    def _ciz(self):
        icerik, gorunen, son = self._boylar()
        self._tuval.yview_moveto(round(self._konum) / max(icerik, gorunen, 1))
        if not son:
            self._cubuk.itemconfigure(self._tutamak, state="hidden")
            return
        (ust, boy, _), x, pay = self._tutamak_yeri(), self._cubuk.winfo_width() / 2, self._olcekle(4)
        self._cubuk.coords(self._tutamak, x, ust + pay, x, ust + boy - pay)
        self._cubuk.itemconfigure(self._tutamak, state="normal")

    def _tutuldu(self, olay):
        ust, boy, _ = self._tutamak_yeri()
        self._tut = olay.y - ust if ust <= olay.y <= ust + boy else boy / 2
        self._suruklendi(olay)

    def _suruklendi(self, olay):
        self._istenen = olay.y - self._tut
        self._sonra("surukle", 0, lambda: self.git(self._istenen / self._tutamak_yeri()[2] * self._boylar()[2]))

    def tekerlek(self, delta):
        self.git(self._hedef - delta / 120 * self._olcekle(self._TEKERLEK_ADIMI), yumusak=True)

    def goster(self, parca):
        """Klavyeyle gelinen parça görünen alanın dışındaysa oraya kaydırır."""
        ust, pay = parca.winfo_rooty() - self.ic.winfo_rooty(), self._olcekle(24)
        alt, gorunen = ust + parca.winfo_height(), self._tuval.winfo_height()
        if ust < self._hedef:
            self.git(ust - pay)
        elif alt > self._hedef + gorunen:
            self.git(alt + pay - gorunen)


def _tekerlek_dondu(olay):
    alan = Kayan.bul(olay.widget)
    if alan:
        alan.tekerlek(olay.delta)


def _odak_geldi(olay):
    alan = Kayan.bul(olay.widget)
    if alan and olay.widget is not alan:
        alan.goster(olay.widget)


class Kok(ctk.CTk):
    """Hiç görünmeyen Tk kökü; pencereler ve arka plan işleri bunun üzerinden yürür."""

    def __init__(self):
        ctk.set_appearance_mode(Ayarlar().oku()["tema"])
        super().__init__(fg_color=ZEMIN)
        self.withdraw()
        self.update()  # yoksa CustomTkinter mainloop başlarken pencereyi gösterir
        self.yazi = Yazi()
        self.bind_all("<MouseWheel>", _tekerlek_dondu)
        self.bind_all("<FocusIn>", _odak_geldi, add="+")
        self._isler = queue.Queue()
        # Python çöpü o an hangi iş parçacığı çalışıyorsa orada toplar. Tk nesnesi arka planda silinirse arayüzü bekler;
        # arayüz de o iş parçacığının tuttuğu kilidi bekliyorsa program donar.
        gc.disable()
        self._son_toplama = 0
        self.after(30, self._isleri_isle)

    def report_callback_exception(self, _tur, hata, _iz):
        # CustomTkinter odak ve başlık rengi için gecikmeli çağrı bırakır; pencere bu arada kapanmış olabilir.
        if not (isinstance(hata, tkinter.TclError) and "bad window path name" in str(hata)):
            self.hata_goster(hata)

    @staticmethod
    def hata_goster(hata):
        hata_kaydet(hata)
        messagebox.showerror("KilitKasa", cevir("Beklenmedik hata:\n{hata}", hata=hata))

    def focus(self):
        """CustomTkinter odağı gecikmeli olarak buraya geri verir; görünmeyen kök odak almamalı."""

    def pencereler(self):
        return [p for p in self.winfo_children() if isinstance(p, Pencere)]

    def arayuzde(self, islev, *argumanlar):
        """Başka iş parçacığından arayüz çağrısı sıraya koyar; Tk yalnızca kendi iş parçacığından çağrılabilir."""
        self._isler.put((islev, argumanlar))

    def bekleyen_is_var_mi(self):
        return not self._isler.empty()

    def _coplari_topla(self):
        if gc.get_count()[0] > gc.get_threshold()[0] and time.monotonic() - self._son_toplama > _COP_ARASI:
            gc.collect()
            self._son_toplama = time.monotonic()

    def _isleri_isle(self):
        self.after(30, self._isleri_isle)
        self._coplari_topla()
        while not self._isler.empty():
            islev, argumanlar = self._isler.get_nowait()
            islev(*argumanlar)


_kok = None


def kok():
    global _kok
    if _kok is None:
        _kok = Kok()
    return _kok


class Pencere(ctk.CTkToplevel):
    _odak = None

    def __init__(self, baslik, ust=None):
        super().__init__(kok(), fg_color=ZEMIN)
        self.withdraw()
        self.ust, self.yazi = ust, kok().yazi
        self.title(baslik)
        self.iconbitmap(varlik("kilit.ico"))
        if ust:
            self.transient(ust)

    def iconbitmap(self, bitmap=None, default=None):
        # CTkToplevel açıldıktan 200 ms sonra kendi simgesini zorla koyar.
        if bitmap and "CustomTkinter" in os.path.basename(bitmap):
            return None
        return super().iconbitmap(bitmap, default)

    def destroy(self):
        # CustomTkinter'ın gecikmeli işleri pencere kapanınca da bekler; aynı kimliği alan yeni bir işlevi yanlışlıkla çağırabilirler.
        for is_ in self.tk.splitlist(self.tk.call("after", "info")):
            betik = self.tk.splitlist(self.tk.call("after", "info", is_))[0]
            if self.tk.splitlist(betik)[0] in (self._tclCommands or ()):
                self.tk.call("after", "cancel", is_)
        super().destroy()

    def odakla(self, parca):
        """İmleci bir yazı kutusuna koyar ve pencere öne gelirken orada tutar."""
        self._odak = parca
        parca.focus_set()

    def focus(self):
        # CustomTkinter başlık rengini ayarladıktan sonra odağı pencereye geri verir ve yazı kutusundan çalar.
        if self._odak is not None and self._odak.winfo_exists():
            self._odak.focus_set()
        else:
            self.focus_set()

    def yasiyor_mu(self):
        return bool(self.winfo_exists())

    def ortala(self, genislik, yukseklik):
        olcek = self._get_window_scaling()
        g, y = genislik * olcek, yukseklik * olcek
        if self.ust and self.ust.winfo_viewable():
            sol = self.ust.winfo_rootx() + (self.ust.winfo_width() - g) / 2
            tepe = self.ust.winfo_rooty() + max((self.ust.winfo_height() - y) / 3, 0)
        else:
            sol, tepe = (self.winfo_screenwidth() - g) / 2, (self.winfo_screenheight() - y) / 2.6
        self.geometry(f"{genislik}x{yukseklik}+{max(int(sol), 0)}+{max(int(tepe), 0)}")

    def goster(self):
        self.deiconify()
        self.update_idletasks()
        gorev_cubugu_simgesi(self)
        self.lift()
        self.focus_force()

    def arkada(self, islev, tamam, hata):
        """İşlevi ayrı iş parçacığında çalıştırır; pencere bu arada kapandıysa sonucu yok sayar."""
        def ilet(geri, deger):
            if self.yasiyor_mu():
                geri(deger)

        def calis():
            try:
                sonuc = islev()
            except Exception as e:
                kok().arayuzde(ilet, hata, e)
            else:
                kok().arayuzde(ilet, tamam, sonuc)
        threading.Thread(target=calis, daemon=True).start()


def kart(ust, **secenek):
    return ctk.CTkFrame(ust, **{"fg_color": YUZEY, "corner_radius": KOSE, "border_width": 1, "border_color": CIZGI, **secenek})


def saydam(ust, **pack):
    cerceve = ctk.CTkFrame(ust, fg_color="transparent")
    cerceve.pack(**{"fill": "x", **pack})
    return cerceve


def onay_kutusu(ust, metin, degisken, yazi, komut=None):
    kutu = ctk.CTkCheckBox(ust, text=metin, variable=degisken, font=yazi, text_color=SOLUK, checkbox_width=18, checkbox_height=18,
                           border_width=1, corner_radius=4, fg_color=KILITLI, hover_color=KILITLI_UZERI,
                           checkmark_color=KILITLI_METIN, command=komut)
    klavyeye_ac(kutu, kutu.toggle)
    return kutu


def ayirici(ust, **pack):
    ctk.CTkFrame(ust, height=1, corner_radius=0, fg_color=CIZGI, bg_color=CIZGI).pack(**{"fill": "x", **pack})


def simge_kutusu(ust, boy=36, simge=None, yazi=None, zemin=KILITLI_ZEMIN, renk=KILITLI, resim=None):
    """Yuvarlak köşeli renkli zemin üstünde tek simge ya da resim."""
    kutu = ctk.CTkFrame(ust, width=boy, height=boy, corner_radius=boy // 4, fg_color=zemin)
    kutu.pack_propagate(False)
    ctk.CTkLabel(kutu, text=simge or "", image=resim, font=yazi, text_color=renk, height=16).pack(expand=True)
    return kutu


def secici(ust, secenekler, secili, degisince, yazi):
    """{ad: değer} sözlüğünden bölmeli seçici; değişince değeri verir. Adlar seçili dile çevrilir."""
    secenekler = {cevir(ad): deger for ad, deger in secenekler.items()}
    s = ctk.CTkSegmentedButton(ust, values=list(secenekler), font=yazi, height=32, corner_radius=8, fg_color=CIZGI, text_color=METIN,
                               unselected_color=CIZGI, unselected_hover_color=SECIM_UZERI, selected_color=YUZEY,
                               selected_hover_color=YUZEY, command=lambda ad: degisince(secenekler[ad]))
    s.set(next((ad for ad, deger in secenekler.items() if deger == secili), next(iter(secenekler))))
    return s


def acilir_menu(pencere, dugme_, *ogeler):
    """Düğmenin altında (metin, komut) listesinden yerel menü açar; None ayırıcıdır."""
    koyu = ctk.get_appearance_mode() == "Dark"
    menu = tkinter.Menu(pencere, tearoff=False, font=(pencere.yazi.govde.cget("family"), 10), borderwidth=0,
                        background=YUZEY[koyu], foreground=METIN[koyu], activebackground=SECIM_UZERI[koyu],
                        activeforeground=METIN[koyu])
    for oge in ogeler:
        menu.add_command(label=oge[0], command=oge[1]) if oge else menu.add_separator()
    menu.tk_popup(dugme_.winfo_rootx(), dugme_.winfo_rooty() + dugme_.winfo_height())
    return menu
