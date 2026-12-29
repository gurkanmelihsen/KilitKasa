"""Kullanım koşulları ve gizlilik metni: ilk kullanımda onaylatır, sonra Ayarlar'dan okunur."""
import customtkinter as ctk

from ..dil import cevir, isaret, secili
from . import tema as t

# Metinlerde önemli bir değişiklik olunca artırılır; herkesten yeniden onay istenir.
KOSUL_SURUMU = 1
METINLER = {isaret("Kullanım koşulları"): "kosullar", isaret("Gizlilik"): "gizlilik"}
_GENISLIK = 630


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
    def __init__(self, pencere):
        super().__init__(pencere, fg_color="transparent")
        self.p, self.yazi = pencere, pencere.yazi
        self._alan, self.onaylar = None, []
        onay_gerekli = pencere.merkez.onay_gerekli_mi()
        if onay_gerekli:
            ctk.CTkLabel(self, text=cevir("KilitKasa'yı kullanmadan önce iki kısa metni oku."), font=self.yazi.govde,
                         text_color=t.SOLUK).pack(anchor="w", pady=(0, 10))
        t.secici(self, METINLER, "kosullar", self.goster, self.yazi.govde).pack(anchor="w", pady=(0, 10))
        if onay_gerekli:
            self._onay_bolumu()
        self._kutu = t.kart(self)
        self._kutu.pack(fill="both", expand=True)
        self.goster("kosullar")

    def _onay_bolumu(self):
        alt = t.saydam(self, side="bottom", pady=(14, 0))
        dugmeler = t.saydam(alt, side="bottom", pady=(12, 0))
        for metin in (cevir("Kullanım koşullarını okudum ve kabul ediyorum."), cevir("Gizlilik ve aydınlatma metnini okudum.")):
            deger = ctk.BooleanVar(value=False)
            self.onaylar.append(deger)
            t.onay_kutusu(alt, metin, deger, self.yazi.govde, self._onay_degisti).pack(anchor="w", pady=3)
        self._kabul = t.dugme(dugmeler, cevir("Kabul et ve devam et"), self.p.kosullar_kabul, "birincil", self.yazi.kalin,
                              text_color_disabled=t.SOLUK)
        self._kabul.pack(side="right")
        t.dugme(dugmeler, cevir("Kabul etmiyorum, çık"), self.p.destroy, "ikincil", self.yazi.govde).pack(side="right", padx=(0, 8))
        self._onay_degisti()

    def _onay_degisti(self):
        tamam = all(deger.get() for deger in self.onaylar)
        self._kabul.configure(state="normal" if tamam else "disabled", fg_color=t.KILITLI if tamam else t.CIZGI)

    def goster(self, ad):
        if self._alan:
            self._alan.destroy()
        self._alan = t.Kayan(self._kutu, t.YUZEY)
        self._alan.pack(fill="both", expand=True, padx=(18, 6), pady=12)
        for tur, yazi in metni_oku(ad):
            font, renk, bosluk = {"ust": (self.yazi.baslik, t.METIN, (0, 4)), "baslik": (self.yazi.kalin, t.METIN, (10, 0)),
                                  "govde": (self.yazi.govde, t.SOLUK, (0, 2))}[tur]
            ctk.CTkLabel(self._alan.ic, text=yazi, font=font, text_color=renk, wraplength=_GENISLIK, justify="left",
                         height=20).pack(anchor="w", pady=bosluk)
