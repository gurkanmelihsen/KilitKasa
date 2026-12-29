"""Kullanım koşulları ve gizlilik metni: ilk kullanımda onaylatır, sonra Ayarlar'dan okunur."""
import customtkinter as ctk

from ..dil import cevir, isaret, secili
from . import tema as t

# Metinlerde önemli bir değişiklik olunca artırılır; herkesten yeniden onay istenir.
KOSUL_SURUMU = 3
METINLER = {isaret("Kullanım koşulları"): "kosullar", isaret("Gizlilik"): "gizlilik"}
ONAYLAR = {"kosullar": isaret("Kullanım koşullarını okudum, anladım; kabul ve taahhüt ediyorum."),
           "gizlilik": isaret("Gizlilik ve aydınlatma metnini okudum.")}
_GENISLIK = 570


def metni_oku(ad):
    """`varlik` klasöründeki metnin (tür, yazı) parçaları; tür "ust", "baslik" ya da "govde"."""
    with open(t.varlik(f"{ad}.{secili()}.md"), encoding="utf-8") as f:
        paragraflar = [p.strip() for p in f.read().split("\n\n")]
    parcalar = []
    for paragraf in filter(None, paragraflar):
        ilk, _, kalan = paragraf.partition("\n")
        if ilk.startswith("## "):
            parcalar += [("baslik", ilk[3:]), ("govde", kalan)]
        else:
            parcalar.append(("ust", ilk[2:]) if ilk.startswith("# ") else ("govde", paragraf))
    return parcalar


class KosullarSayfasi(ctk.CTkFrame):
    """Onay gerekirken her metnin kutusu kendi sonundadır; metnin dibine inmeden işaretlenemez."""

    def __init__(self, pencere):
        super().__init__(pencere, fg_color="transparent")
        self.p, self.yazi = pencere, pencere.yazi
        self._alan, self._ad, self.onaylar = None, None, {}
        self._tuslar = {"<Down>": 1, "<Up>": -1, "<Next>": 4, "<Prior>": -4}
        for tus, adim in self._tuslar.items():
            pencere.bind(tus, lambda _, a=adim: self._alan.tekerlek(-120 * a))
        if pencere.merkez.onay_gerekli_mi():
            self.onaylar = {ad: ctk.BooleanVar(value=False) for ad in ONAYLAR}
            ctk.CTkLabel(self, text=cevir("KilitKasa'yı kullanmadan önce iki kısa metni sonuna kadar oku."), font=self.yazi.govde,
                         text_color=t.SOLUK).pack(anchor="w", pady=(0, 10))
        self._secici = t.secici(self, METINLER, "kosullar", self.goster, self.yazi.govde)
        self._secici.pack(anchor="w", pady=(0, 10))
        if self.onaylar:
            self._alt_bolum()
        self._kutu = t.kart(self)
        self._kutu.pack(fill="both", expand=True)
        self.goster("kosullar")

    def destroy(self):
        for tus in self._tuslar:
            self.p.unbind(tus)
        super().destroy()

    def _alt_bolum(self):
        alt = t.saydam(self, side="bottom", pady=(14, 0))
        self._devam = t.dugme(alt, "", self._devam_et, "birincil", self.yazi.kalin, text_color_disabled=t.SOLUK)
        self._devam.pack(side="right")
        t.dugme(alt, cevir("Kabul etmiyorum, çık"), self.p.destroy, "ikincil", self.yazi.govde).pack(side="right", padx=(0, 8))
        self._ipucu = ctk.CTkLabel(alt, text="", font=self.yazi.kucuk, text_color=t.SOLUK, wraplength=290, justify="left")
        self._ipucu.pack(side="left")

    def _okunmayan(self):
        return next((ad for ad, onay in self.onaylar.items() if not onay.get()), None)

    def _onay_degisti(self):
        okundu, kalan = self.onaylar[self._ad].get(), self._okunmayan()
        self._devam.configure(text=cevir("Sıradaki metne geç") if okundu and kalan else cevir("Kabul et ve devam et"),
                              state="normal" if okundu else "disabled", fg_color=t.KILITLI if okundu else t.CIZGI)
        self._ipucu.configure(text=cevir("Metnin sonuna in ve oradaki kutuyu işaretle.") if not okundu else
                              "" if kalan else cevir("Devam ederek kullanım koşullarına uymayı kabul ve taahhüt edersin."))

    def _devam_et(self):
        kalan = self._okunmayan()
        if not kalan:
            self.p.kosullar_kabul()
            return
        self._secici.set(next(cevir(metin) for metin, ad in METINLER.items() if ad == kalan))
        self.goster(kalan)

    def goster(self, ad):
        if self._alan:
            self._alan.destroy()
        self._ad = ad
        self._alan = t.Kayan(self._kutu, t.YUZEY)
        self._alan.pack(fill="both", expand=True, padx=(18, 6), pady=12)
        for tur, yazi in metni_oku(ad):
            font, renk, bosluk = {"ust": (self.yazi.baslik, t.METIN, (0, 4)), "baslik": (self.yazi.kalin, t.METIN, (10, 0)),
                                  "govde": (self.yazi.govde, t.SOLUK, (0, 2))}[tur]
            ctk.CTkLabel(self._alan.ic, text=yazi, font=font, text_color=renk, wraplength=_GENISLIK, justify="left",
                         height=20).pack(anchor="w", pady=bosluk)
        if self.onaylar:
            t.ayirici(self._alan.ic, pady=(14, 12), padx=(0, 12))
            t.onay_kutusu(self._alan.ic, cevir(ONAYLAR[ad]), self.onaylar[ad], self.yazi.kalin, self._onay_degisti
                          ).pack(anchor="w", pady=(0, 10), padx=2)
            self._onay_degisti()
