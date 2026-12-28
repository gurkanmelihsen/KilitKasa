"""Yeni şifre için kaba güç tahmini."""
import math
import re

from ..dil import cevir
from ..hesap import EN_AZ_SIFRE

_YAYGIN = ("123456", "password", "parola", "sifre", "şifre", "qwerty", "asdf", "admin", "111111", "abc123")
_SINIFLAR = ((r"[a-zçğıöşü]", 29), (r"[A-ZÇĞİÖŞÜ]", 29), (r"\d", 10), (r"[^\w\s]", 32), (r"\s", 1))


def _tahmini_bit(sifre):
    alfabe = sum(boy for desen, boy in _SINIFLAR if re.search(desen, sifre)) or 1
    etkin = sum(1 for i, c in enumerate(sifre)
                if i == 0 or abs(ord(c) - ord(sifre[i - 1])) > 1)
    for kalip in _YAYGIN:
        if kalip in sifre.lower():
            etkin -= len(kalip) - 1
    cesit = min(1.0, len(set(sifre)) / max(len(sifre) * 0.5, 1))
    return max(etkin, 1) * math.log2(alfabe + 1) * cesit


def sifre_gucu(sifre):
    """(0-3 arası düzey, açıklama) döndürür."""
    if len(sifre) < EN_AZ_SIFRE:
        return 0, cevir("En az {en_az} karakter ({uzunluk}/{en_az})", en_az=EN_AZ_SIFRE, uzunluk=len(sifre))
    bit = _tahmini_bit(sifre)
    if bit < 45:
        return 1, cevir("Zayıf: kolay tahmin edilir")
    if bit < 70:
        return 2, cevir("İyi")
    return 3, cevir("Güçlü")
