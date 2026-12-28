"""KilitKasa: Windows için sağ tıkla dosya ve klasör şifreleme."""

ESKI_AD = "KilitAraci"


def uygun_surum(surum):
    """Programın sürümü hiçbir şekilde 61 sayısını içeremez (örnek: 2.8.61, 2.6.1); içeriyorsa sonraki uygun numara."""
    parcalar = [int(parca) for parca in surum.split(".")]
    while True:
        sahipler = [sira for sira, parca in enumerate(parcalar) for _ in str(parca)]
        yer = "".join(map(str, parcalar)).find("61")
        if yer < 0:
            return ".".join(map(str, parcalar))
        artan = sahipler[yer + 1]
        parcalar[artan:] = [parcalar[artan] + 1] + [0] * (len(parcalar) - artan - 1)


SURUM = uygun_surum("2.10.0")
