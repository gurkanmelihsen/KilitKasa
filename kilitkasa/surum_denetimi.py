"""Yeni sürüm denetimi. Programın internete çıkan tek yeri burasıdır; ayar kapalıyken hiç bağlanmaz."""
import json
import os
import re
import time

from . import SURUM

SAYFA = "https://github.com/gurkanmelihsen/KilitKasa/releases/latest"
BILDIRIM = "https://github.com/gurkanmelihsen/KilitKasa/issues/new/choose"
_ADRES = "https://api.github.com/repos/gurkanmelihsen/KilitKasa/releases/latest"
_GUN = 86400
_ZAMAN_ASIMI = 8
_EN_FAZLA_BAYT = 1 << 20


def _sayilar(surum):
    """"v2.9.0" → (2, 9, 0); sürüm numarası değilse None."""
    if not isinstance(surum, str) or not re.fullmatch(r"v?\d{1,6}(\.\d{1,6}){2}", surum, re.ASCII):
        return None
    return tuple(int(parca) for parca in surum.removeprefix("v").split("."))


def _yayindaki_surum():
    # Ağ modülleri ancak denetim gerçekten yapılınca yüklenir.
    import urllib.request
    istek = urllib.request.Request(_ADRES, headers={"User-Agent": "KilitKasa", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(istek, timeout=_ZAMAN_ASIMI) as yanit:
        veri = json.loads(yanit.read(_EN_FAZLA_BAYT))
    return veri.get("tag_name") if isinstance(veri, dict) else None


def sayfayi_ac():
    """İndirme sayfasını tarayıcıda açar; adres sabittir, GitHub'ın yanıtından alınmaz."""
    os.startfile(SAYFA)


def bildirimi_ac():
    """Öneri ve sorun formunu tarayıcıda açar; programdan hiçbir bilgi eklenmez."""
    os.startfile(BILDIRIM)


class SurumDenetimi:
    def __init__(self, ayarlar):
        self._ayarlar = ayarlar

    def acik_mi(self):
        return self._ayarlar.oku()["surum_denetle"]

    def ayarla(self, acik):
        self._ayarlar.guncelle(lambda veri: veri.update(surum_denetle=acik, surum_soruldu=True, son_denetim=0, yeni_surum=""))

    def onerilen(self):
        """Kurulum penceresindeki anahtarın ilk hali: daha önce seçildiyse o seçim, seçilmediyse açık."""
        ayar = self._ayarlar.oku()
        return ayar["surum_denetle"] or not ayar["surum_soruldu"]

    def yeni_surum(self):
        """Son denetimde bulunan, kurulu olandan yeni sürüm; yoksa boş."""
        ayar = self._ayarlar.oku()
        bulunan = _sayilar(ayar["yeni_surum"])
        return ayar["yeni_surum"].removeprefix("v") if ayar["surum_denetle"] and bulunan and bulunan > _sayilar(SURUM) else ""

    def zamani_mi(self):
        ayar = self._ayarlar.oku()
        return ayar["surum_denetle"] and abs(time.time() - ayar["son_denetim"]) >= _GUN

    def denetle(self):
        """Günde en çok bir kez sorar. Bağlantı yoksa sessizce geçer, sonraki açılışta yeniden dener."""
        if not self.zamani_mi():
            return
        try:
            surum = _yayindaki_surum()
        except (OSError, ValueError):
            return
        if _sayilar(surum):
            self._ayarlar.guncelle(lambda veri: veri["surum_denetle"] and veri.update(son_denetim=int(time.time()), yeni_surum=surum))
