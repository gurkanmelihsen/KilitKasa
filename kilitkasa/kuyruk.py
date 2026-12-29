"""Çoklu seçimi tek pencerede toplama.

Explorer seçilen her öğe için ayrı süreç başlatır. Süreçler yollarını kuyruğa
bırakır; kilidi ilk alan, kuyruk durulana kadar bekleyip hepsini üstlenir.
"""
import os
import threading
import time
import uuid

from . import windows as win
from .depo import veri_klasoru

# Tek öğe seçilince boşuna beklenmesin; ikinci yol gelince seçimin çoklu olduğu bellidir, daha uzun beklenir.
SESSIZLIK_TEK, SESSIZLIK_COKLU = 0.35, 0.6
BAYAT = 60


class SecimKuyrugu:
    def __init__(self, eylem):
        self._eylem = eylem
        self._klasor = os.path.join(veri_klasoru(), "kuyruk", eylem)

    def topla(self, yol, beklerken=None):
        """Bu sürecin üstlendiği yolları döndürür; başka süreç üstlendiyse liste boştur.

        `beklerken`, seçimi bu süreç üstlenirse kuyruğun durulması beklenirken ayrı kolda çalıştırılır.
        """
        os.makedirs(self._klasor, exist_ok=True)
        benim = os.path.join(self._klasor, f"{time.time_ns()}-{uuid.uuid4().hex}.txt")
        with open(benim + ".yeni", "w", encoding="utf-8") as f:
            f.write(yol)
        os.rename(benim + ".yeni", benim)
        with win.AdliKilit("kuyruk-" + self._eylem):
            if not os.path.exists(benim):
                return []
            if beklerken:
                threading.Thread(target=beklerken, daemon=True).start()
            self._durulmasini_bekle()
            return self._bosalt()

    def _kayitlar(self):
        return sorted(ad for ad in os.listdir(self._klasor) if ad.endswith(".txt"))

    def _durulmasini_bekle(self):
        onceki, son_degisim = [], time.monotonic()
        while time.monotonic() - son_degisim < (SESSIZLIK_COKLU if len(onceki) > 1 else SESSIZLIK_TEK):
            simdiki = self._kayitlar()
            if simdiki != onceki:
                onceki, son_degisim = simdiki, time.monotonic()
            time.sleep(0.05)

    def _bosalt(self):
        yollar = []
        for ad in self._kayitlar():
            kayit = os.path.join(self._klasor, ad)
            with open(kayit, encoding="utf-8") as f:
                yol = f.read()
            if time.time() - os.path.getmtime(kayit) < BAYAT and yol not in yollar:
                yollar.append(yol)
            os.remove(kayit)
        return yollar
