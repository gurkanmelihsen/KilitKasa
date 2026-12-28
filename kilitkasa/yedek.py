"""Kilitlenen kasaların şifreli kopyasını kullanıcının seçtiği ikinci klasöre koyar."""
import hashlib
import os
import shutil

from . import windows as win
from .dil import cevir
from .gunluk import hata_kaydet
from .hatalar import KilitHatasi
from .kasa import KASA_ADI, UZANTI, baslik_oku


def yedek_yolu(kasa, klasor):
    """Aynı adlı kasalar karışmasın diye ada özgün yolun kısa özeti eklenir."""
    yol = os.path.abspath(win.kisa_yol(kasa))
    ad = os.path.basename(os.path.dirname(yol)) if os.path.basename(yol) == KASA_ADI else \
        os.path.basename(yol).removesuffix(UZANTI)
    return os.path.join(klasor, f"{ad} [{hashlib.sha256(os.path.normcase(yol).encode()).hexdigest()[:8]}]{UZANTI}")


def _onceki(hedef):
    return hedef.removesuffix(UZANTI) + ".onceki" + UZANTI


def eskisini_birakma(kasa, ayarlar):
    """Baştan şifrelenen kasanın yedeğini yeniler ve eski anahtarla açılan önceki kopyayı siler."""
    sorun, klasor = yedekle(kasa, ayarlar), ayarlar.oku()["yedek_klasoru"]
    if klasor and not sorun:
        win.sil(win.uzun_yol(_onceki(yedek_yolu(kasa, klasor))))
    return sorun


def anahtari_tasiyanlar(kimlik, ayarlar):
    """Yedek klasöründe hâlâ verilen ana anahtarla açılan kopyaların adları."""
    klasor, sonuc = ayarlar.oku()["yedek_klasoru"], []
    for ad in sorted(os.listdir(klasor)) if klasor and os.path.isdir(klasor) else ():
        if not ad.lower().endswith(UZANTI):
            continue
        try:
            baslik = baslik_oku(os.path.join(klasor, ad))
        except (OSError, KilitHatasi):
            continue
        if getattr(baslik, "kimlik", None) == kimlik:
            sonuc.append(ad)
    return sonuc


def yedekle(kasa, ayarlar):
    """Kopyayı günceller, bir öncekini `.onceki` adıyla tutar. Sorun varsa açıklamasını döndürür."""
    klasor = ayarlar.oku()["yedek_klasoru"]
    if not klasor:
        return None
    hedef = win.uzun_yol(yedek_yolu(kasa, klasor))
    gecici = hedef + ".yeni"
    try:
        os.makedirs(win.uzun_yol(klasor), exist_ok=True)
        with win.AdliKilit.dizin(os.path.dirname(kasa)):
            shutil.copyfile(win.uzun_yol(kasa), gecici)
        if os.path.exists(hedef):
            win.sabirla(os.replace, hedef, _onceki(hedef))
        win.sabirla(os.replace, gecici, hedef)
        return None
    except OSError as hata:
        hata_kaydet(hata)
        win.sil(gecici)
        return cevir("Yedek klasörüne yazılamadı:\n{klasor}", klasor=klasor)
