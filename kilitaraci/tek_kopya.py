"""Programın tek süreçte çalışması: sonraki başlatmalar isteğini çalışan kopyaya iletir."""
import ctypes
import hashlib
import json
import os
import threading
from multiprocessing.connection import Client, Listener

from . import windows as win
from .depo import veri_klasoru

_TAMAM = b"tamam"
_HERKES = 0xFFFFFFFF


class TekKopya:
    def __init__(self):
        kim = f"{os.environ.get('USERDOMAIN')}\\{os.environ.get('USERNAME')}|{os.path.normcase(veri_klasoru())}"
        self._ad = "kopya-" + hashlib.sha256(kim.encode("utf-8")).hexdigest()[:24]
        self._adres = r"\\.\pipe\KilitAraci-" + self._ad
        self._dinleyici = None

    def ilet_ya_da_ustlen(self, istek, isle):
        """İsteği çalışan kopya aldıysa False; bu süreç ana kopya olduysa True döner."""
        with win.AdliKilit(self._ad):
            if self._ilet(istek):
                return False
            self._dinleyici = Listener(self._adres, family="AF_PIPE")
            threading.Thread(target=self._dinle, args=(isle,), daemon=True).start()
            return True

    def birak(self, bos_mu):
        """Bekleyen istek yoksa dinlemeyi kapatır ve True döner; tam o anda gelen istek kaybolmaz."""
        with win.AdliKilit(self._ad):
            if not bos_mu():
                return False
            if self._dinleyici:
                self._dinleyici.close()
                self._dinleyici = None
            return True

    def _ilet(self, istek):
        try:
            with Client(self._adres, family="AF_PIPE") as baglanti:
                # Pencereyi öne getirme hakkı kullanıcının tıkladığı bu süreçtedir; ana kopyaya devredilir.
                ctypes.windll.user32.AllowSetForegroundWindow(_HERKES)
                baglanti.send_bytes(json.dumps(istek).encode("utf-8"))
                return baglanti.poll(5) and baglanti.recv_bytes(len(_TAMAM)) == _TAMAM
        except (OSError, EOFError):
            return False

    def _dinle(self, isle):
        dinleyici = self._dinleyici
        while self._dinleyici is dinleyici:
            try:
                with dinleyici.accept() as baglanti:
                    istek = json.loads(baglanti.recv_bytes(8 * 1024 * 1024))
                    isle(istek["komut"], istek["yollar"])
                    baglanti.send_bytes(_TAMAM)
            except (OSError, EOFError, ValueError, KeyError, TypeError):
                continue
