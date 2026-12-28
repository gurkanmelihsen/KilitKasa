"""Hata günlüğü."""
import os
import time
import traceback

from . import SURUM
from .depo import veri_klasoru

LOG_SINIRI = 256 * 1024


def hata_kaydet(hata):
    """Dosya adları sızmasın diye hata mesajı değil, yalnızca türü ve kod konumu yazılır."""
    try:
        yol = os.path.join(veri_klasoru(), "hata.log")
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        kip = "w" if os.path.exists(yol) and os.path.getsize(yol) > LOG_SINIRI else "a"
        with open(yol, kip, encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} v{SURUM} {type(hata).__name__} "
                    f"winerror={getattr(hata, 'winerror', None)}\n")
            f.writelines(traceback.format_tb(hata.__traceback__))
    except OSError:
        pass
