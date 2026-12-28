"""kilit.ico dosyasını üretir: python -m varlik.simge_uret

Her boyut ayrı çizilir ve kenarları tam piksele oturur; Windows küçültmek zorunda kalmadığı için simge keskin görünür.
"""
from pathlib import Path

from PIL import Image, ImageDraw

BOYLAR = (16, 20, 24, 28, 30, 32, 36, 40, 42, 48, 56, 60, 64, 72, 80, 96, 128, 256)
YESIL, BEYAZ = "#14695A", "#FFFFFF"
_KAT = 16


def _ayni_teklikte(deger, boy):
    """Ortalanınca yarım piksele düşmeyen en yakın genişlik."""
    sayi = round(deger)
    return sayi if (boy - sayi) % 2 == 0 else sayi + 1


def ciz(b):
    resim = Image.new("RGBA", (b * _KAT, b * _KAT), (0, 0, 0, 0))
    c = ImageDraw.Draw(resim)

    def kutu(x0, y0, x1, y1, kose, renk):
        c.rounded_rectangle((x0 * _KAT, y0 * _KAT, x1 * _KAT - 1, y1 * _KAT - 1), radius=kose * _KAT, fill=renk)
    kutu(0, 0, b, b, b * 0.22, YESIL)
    govde_en, govde_boy, kalin = _ayni_teklikte(b * 0.54, b), round(b * 0.38), max(round(b * 0.085), 2)
    halka_en, halka_boy = _ayni_teklikte(b * 0.38, b), round(b * 0.27)
    ust = round((b - govde_boy - halka_boy) / 2)
    sol, halka_sol, govde_ust = (b - govde_en) // 2, (b - halka_en) // 2, ust + halka_boy
    kutu(halka_sol, ust, halka_sol + halka_en, govde_ust + govde_boy // 2, halka_en / 2, BEYAZ)
    ic = halka_en - 2 * kalin
    kutu(halka_sol + kalin, ust + kalin, halka_sol + kalin + ic, govde_ust + govde_boy // 2, ic / 2, YESIL)
    c.rectangle((halka_sol * _KAT, govde_ust * _KAT, (halka_sol + halka_en) * _KAT, (govde_ust + govde_boy) * _KAT), fill=YESIL)
    kutu(sol, govde_ust, sol + govde_en, govde_ust + govde_boy, max(b * 0.07, 1), BEYAZ)
    delik = _ayni_teklikte(b * 0.11, b)
    delik_sol, delik_ust = (b - delik) // 2, govde_ust + round((govde_boy - delik * 1.8) / 2)
    kutu(delik_sol, delik_ust, delik_sol + delik, delik_ust + round(delik * 1.8), delik / 2, YESIL)
    return resim.resize((b, b), Image.BOX)


def main():
    resimler = [ciz(b) for b in BOYLAR]
    resimler[-1].save(Path(__file__).with_name("kilit.ico"), sizes=[(b, b) for b in BOYLAR], append_images=resimler[:-1])


if __name__ == "__main__":
    main()
