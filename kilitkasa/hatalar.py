"""Kullanıcıya gösterilebilir hata türleri."""
from .dil import cevir


class KilitHatasi(Exception):
    """Mesajı doğrudan kullanıcıya gösterilebilen temel hata; gösterildiği anda seçili dile çevrilir."""

    def __init__(self, metin="", /, **degerler):
        super().__init__(metin)
        self.metin, self.degerler = metin, degerler

    def __str__(self):
        return cevir(self.metin, **self.degerler)


class YanlisSifre(KilitHatasi):
    """Şifre ya da anahtar kasaya uymuyor."""


class Kullanimda(KilitHatasi):
    """Öğe başka bir program tarafından açık tutuluyor."""


class Degisti(KilitHatasi):
    """Öğe kilitlenirken değişti; işlem geri alındı."""


class Iptal(KilitHatasi):
    """Kullanıcı işlemi durdurdu."""
