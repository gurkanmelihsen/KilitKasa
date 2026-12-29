"""Pakete giren üçüncü taraf bileşenlerin lisanslarını, kurulu sürümlerinden LISANSLAR.txt dosyasında toplar."""
import importlib.metadata
import os
import sys

KLASOR = os.path.dirname(os.path.abspath(__file__))
PAKETLER = ("cryptography", "cffi", "customtkinter", "darkdetect", "packaging", "Pillow", "pyinstaller")
ACIKLAMA = """KilitKasa third-party licenses / üçüncü taraf lisansları

The packaged app contains the components below. OpenSSL 3 and later, which comes with Python and cryptography, and the
Roboto font, which comes with CustomTkinter, are under the Apache License 2.0 printed in the cryptography section.
The PyInstaller section covers its bootloader, which its exception allows to be distributed with any app.
"""


def _paket(ad):
    dagitim = importlib.metadata.distribution(ad)
    dosyalar = [d for d in dagitim.files if ".dist-info" in str(d) and
                os.path.basename(str(d)).upper().startswith(("LICEN", "COPYING", "NOTICE"))]
    return f"{ad} {dagitim.version}", [str(dagitim.locate_file(d)) for d in dosyalar]


def _bilesenler():
    yield f"Python {sys.version.split()[0]}", [os.path.join(sys.base_prefix, "LICENSE.txt")]
    # Python'ın her kurulumunda bulunmadığı için depoda durur.
    yield "Tcl/Tk", [os.path.join(KLASOR, "tcltk_lisans.txt")]
    yield from map(_paket, PAKETLER)


def uret(hedef):
    parcalar = [ACIKLAMA]
    for baslik, dosyalar in _bilesenler():
        if not dosyalar:
            raise SystemExit(f"Lisans dosyası bulunamadı: {baslik}")
        parcalar.append(f"{'=' * 80}\n{baslik}\n{'=' * 80}\n")
        for yol in dosyalar:
            with open(yol, encoding="utf-8", errors="replace") as f:
                parcalar.append(f.read().strip() + "\n")
    with open(hedef, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(parcalar))


if __name__ == "__main__":
    uret(os.path.join(KLASOR, "LISANSLAR.txt"))
