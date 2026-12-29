"""Anahtarlar, kasa başlığı ve parçalı AES-256-GCM akışı.

Kasa (sürüm 2): sabit başlık | anahtar yuvaları x2 | (4 bayt uzunluk | şifreli parça)...

İçerik, rastgele üretilen ana anahtardan türetilen kasaya özel bir anahtarla
şifrelenir. Yuvalar ana anahtarı şifreyle ve kurtarma anahtarıyla ayrı ayrı
sarar; şifre değişince içerik değil yalnızca yuvalar yenilenir. Sabit başlık ve
"son parça" işareti her parçanın doğrulanan ek verisidir; böylece değiştirme,
yer değiştirme ve kesilme fark edilir. Sürüm 1 kasaları yalnızca okunur.
"""
import hashlib
import io
import secrets
import struct
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .hatalar import KilitHatasi, YanlisSifre

MAGIC_ESKI = b"KILIT\x00\x01\x00"
MAGIC = b"KILIT\x00\x02\x00"
TUR_DOSYA, TUR_KLASOR = 0, 1
PARCA = 1024 * 1024
ETIKET = 16
SCRYPT = (17, 8, 1)
_SCRYPT_BELLEK = 1 << 30

_ESKI_BASLIK = struct.Struct(">8sBBBB16s8sI")
_BASLIK = struct.Struct(">8sB8s16s8sI")
_SIFRE_YUVASI = struct.Struct(">BBB16s12s48s")
_KURTARMA_YUVASI = struct.Struct(">12s48s")
_YUVA_BOY = _SIFRE_YUVASI.size + _KURTARMA_YUVASI.size
_KAYIT_BOY = 256
YUVA_ALANI = 2 * _KAYIT_BOY
BASLIK_BOY = _BASLIK.size + YUVA_ALANI

_KURTARMA_ALFABESI = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_KURTARMA_BAYT = 15
_BENZER_HARFLER = str.maketrans({"I": "1", "İ": "1", "L": "1", "O": "0"})


def scrypt_turet(sifre, tuz, params):
    n, r, p = params
    return Scrypt(salt=tuz, length=32, n=1 << n, r=r, p=p).derive(sifre.encode("utf-8"))


def _hkdf(gizli, tuz, amac):
    # Eski ad anahtar hesabına girer; değişirse var olan kasalar açılmaz.
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=tuz, info=b"KilitAraci " + amac).derive(gizli)


def _params_uygun_mu(n, r, p):
    """Hazırlanmış bir kasa bilgisayarı belleksiz ya da dakikalarca meşgul bırakamamalı."""
    return 10 <= n <= 22 and 1 <= r <= 32 and 1 <= p <= 4 and 128 * r * 2 ** n <= _SCRYPT_BELLEK


def kurtarma_metni(gizli):
    """15 rastgele baytı, son harfi yazım denetimi olan 5x5 harflik metne çevirir."""
    sayi = int.from_bytes(gizli, "big")
    harfler = [_KURTARMA_ALFABESI[(sayi >> kayma) & 31] for kayma in range(_KURTARMA_BAYT * 8 - 5, -1, -5)]
    harfler.append(_KURTARMA_ALFABESI[hashlib.sha256(gizli).digest()[0] & 31])
    return "-".join("".join(harfler[i:i + 5]) for i in range(0, 25, 5))


def kurtarma_coz(metin):
    """Kurtarma metnini bayta çevirir; boşluk, tire, küçük harf ve benzeyen harfler sorun olmaz."""
    sade = "".join(c for c in metin.upper().translate(_BENZER_HARFLER) if c.isalnum())
    if len(sade) != 25 or any(c not in _KURTARMA_ALFABESI for c in sade):
        raise YanlisSifre("Kurtarma anahtarı 5'li 5 gruptan oluşur. Eksik ya da fazla harf var.")
    sayi = 0
    for c in sade[:24]:
        sayi = sayi << 5 | _KURTARMA_ALFABESI.index(c)
    gizli = sayi.to_bytes(_KURTARMA_BAYT, "big")
    if kurtarma_metni(gizli).replace("-", "") != sade:
        raise YanlisSifre("Kurtarma anahtarında bir harf yanlış yazılmış.")
    return gizli


@dataclass(frozen=True)
class EskiAnahtar:
    """Sürüm 1 kasasının doğrudan şifreden türetilen anahtarı."""

    key: bytes = field(repr=False)
    tuz: bytes
    params: tuple

    @classmethod
    def turet(cls, sifre, baslik):
        return cls(scrypt_turet(sifre, baslik.tuz, baslik.params), baslik.tuz, baslik.params)

    def uyar_mi(self, baslik):
        return isinstance(baslik, EskiBaslik) and (baslik.tuz, baslik.params) == (self.tuz, self.params)

    def icerik_anahtari(self, _baslik):
        return self.key


@dataclass(frozen=True)
class Yuvalar:
    """Ana anahtarın sarılmış kopyaları. Gizli değildir; her kasanın başında ve hesap dosyasında durur."""

    kimlik: bytes
    sifre: bytes
    kurtarma: bytes = bytes(_KURTARMA_YUVASI.size)

    @classmethod
    def coz(cls, kimlik, ham):
        if len(ham) != _YUVA_BOY:
            raise KilitHatasi("Anahtar kaydı bozuk.")
        return cls(kimlik, ham[:_SIFRE_YUVASI.size], ham[_SIFRE_YUVASI.size:])

    @property
    def ham(self):
        return self.sifre + self.kurtarma

    @property
    def kurtarma_var_mi(self):
        return any(self.kurtarma)

    @property
    def sifre_tuzu(self):
        """(tuz, params): şifreden anahtar türetmek için gerekenler."""
        n, r, p, tuz, _, _ = _SIFRE_YUVASI.unpack(self.sifre)
        if not _params_uygun_mu(n, r, p):
            raise KilitHatasi("Anahtar kaydı bozuk.")
        return tuz, (n, r, p)

    def sifre_koy(self, ana, sifre_anahtari, tuz, params):
        nonce = secrets.token_bytes(12)
        kapali = AESGCM(sifre_anahtari).encrypt(nonce, ana, self._ek(b"sifre", tuz + bytes(params)))
        return replace(self, sifre=_SIFRE_YUVASI.pack(*params, tuz, nonce, kapali))

    def kurtarma_koy(self, ana, gizli):
        nonce = secrets.token_bytes(12)
        kapali = AESGCM(_hkdf(gizli, self.kimlik, b"kurtarma")).encrypt(nonce, ana, self._ek(b"kurtarma"))
        return replace(self, kurtarma=_KURTARMA_YUVASI.pack(nonce, kapali))

    def sifreyle_ac(self, sifre_anahtari):
        *params, tuz, nonce, kapali = _SIFRE_YUVASI.unpack(self.sifre)
        return self._ac(sifre_anahtari, nonce, kapali, self._ek(b"sifre", tuz + bytes(params)), "Şifre yanlış.")

    def kurtarmayla_ac(self, gizli):
        if not self.kurtarma_var_mi:
            raise YanlisSifre("Burada kurtarma anahtarı kurulmamış.")
        nonce, kapali = _KURTARMA_YUVASI.unpack(self.kurtarma)
        return self._ac(_hkdf(gizli, self.kimlik, b"kurtarma"), nonce, kapali, self._ek(b"kurtarma"),
                        "Bu kurtarma anahtarı uymuyor.")

    def _ek(self, tur, ek=b""):
        return b"KilitAraci yuva " + tur + self.kimlik + ek

    def _ac(self, anahtar, nonce, kapali, ek, hata):
        try:
            return AnaAnahtar(AESGCM(anahtar).decrypt(nonce, kapali, ek), self)
        except InvalidTag:
            raise YanlisSifre(hata) from None


@dataclass(frozen=True)
class AnaAnahtar:
    """Bütün kasaları açan rastgele anahtar; yalnızca bellekte açık durur."""

    ham: bytes = field(repr=False)
    yuvalar: Yuvalar

    @classmethod
    def uret(cls, sifre):
        bos = Yuvalar(secrets.token_bytes(8), bytes(_SIFRE_YUVASI.size))
        return cls(secrets.token_bytes(32), bos).sifre_degistir(sifre)

    @property
    def kimlik(self):
        return self.yuvalar.kimlik

    @property
    def damga(self):
        """Anahtarı ele vermeden tanıtan özet. Kimlik kasalarda açıkta durur ve taklit edilebilir, bu edilemez."""
        return _hkdf(self.ham, self.kimlik, b"damga").hex()

    def sifre_degistir(self, sifre):
        tuz, params = secrets.token_bytes(16), SCRYPT
        return replace(self, yuvalar=self.yuvalar.sifre_koy(self.ham, scrypt_turet(sifre, tuz, params), tuz, params))

    def kurtarma_uret(self):
        """(yeni kurtarma yuvalı anahtar, kullanıcının saklayacağı metin)"""
        gizli = secrets.token_bytes(_KURTARMA_BAYT)
        return replace(self, yuvalar=self.yuvalar.kurtarma_koy(self.ham, gizli)), kurtarma_metni(gizli)

    def gizli_ad(self, yol):
        """Aynı yol için hep aynı olan, anahtarsız tahmin edilemeyen kasa adı."""
        return "kilitli-" + _hkdf(self.ham, yol.encode("utf-8"), b"ad")[:4].hex()

    def uyar_mi(self, baslik):
        return isinstance(baslik, Baslik) and baslik.kimlik == self.kimlik

    def icerik_anahtari(self, baslik):
        return _hkdf(self.ham, baslik.tuz, b"icerik")


class _OrtakBaslik:
    def nonce(self, sayac):
        return self.onek + struct.pack(">I", sayac)

    def ek_veri(self, son):
        return self.ham + (b"\x01" if son else b"\x00")


@dataclass(frozen=True)
class EskiBaslik(_OrtakBaslik):
    tur: int
    params: tuple
    tuz: bytes
    onek: bytes
    parca: int

    @classmethod
    def coz(cls, ham):
        _, tur, n, r, p, tuz, onek, parca = _ESKI_BASLIK.unpack(ham)
        if not _params_uygun_mu(n, r, p):
            raise KilitHatasi("Kasa başlığı bozuk.")
        return cls(tur, (n, r, p), tuz, onek, parca)

    @property
    def ham(self):
        return _ESKI_BASLIK.pack(MAGIC_ESKI, self.tur, *self.params, self.tuz, self.onek, self.parca)


@dataclass(frozen=True)
class Baslik(_OrtakBaslik):
    tur: int
    tuz: bytes
    onek: bytes
    yuvalar: Yuvalar
    parca: int = PARCA

    @classmethod
    def yeni(cls, tur, ana):
        return cls(tur, secrets.token_bytes(16), secrets.token_bytes(8), ana.yuvalar)

    @classmethod
    def oku(cls, f):
        """Dosyanın başını okur; akışı ilk parçanın başında bırakır."""
        magic = f.read(8)
        bicim = {MAGIC: _BASLIK, MAGIC_ESKI: _ESKI_BASLIK}.get(magic)
        ham = magic + f.read(bicim.size - 8) if bicim else b""
        if not bicim or len(ham) != bicim.size:
            raise KilitHatasi("Bu bir KilitKasa kasası değil ya da bozulmuş.")
        baslik = EskiBaslik.coz(ham) if bicim is _ESKI_BASLIK else cls._coz(ham, f.read(YUVA_ALANI))
        if baslik.tur not in (TUR_DOSYA, TUR_KLASOR) or not 0 < baslik.parca <= 64 * PARCA:
            raise KilitHatasi("Kasa başlığı bozuk.")
        return baslik

    @classmethod
    def _coz(cls, ham, alan):
        _, tur, kimlik, tuz, onek, parca = _BASLIK.unpack(ham)
        kayitlar = [cls._kayit_coz(ham, alan[i:i + _KAYIT_BOY]) for i in (0, _KAYIT_BOY)]
        gecerli = [k for k in kayitlar if k]
        if not gecerli:
            raise KilitHatasi("Kasanın anahtar kaydı bozuk.")
        return cls(tur, tuz, onek, Yuvalar.coz(kimlik, max(gecerli)[1]), parca)

    @staticmethod
    def _kayit_coz(ham, kayit):
        """(sıra, yuvalar) ya da yarım yazılmış kayıt için None."""
        govde, ozet = kayit[:4 + _YUVA_BOY], kayit[4 + _YUVA_BOY:][:16]
        if len(kayit) != _KAYIT_BOY or hashlib.sha256(ham + govde).digest()[:16] != ozet:
            return None
        return struct.unpack(">I", govde[:4])[0], govde[4:]

    @property
    def kimlik(self):
        return self.yuvalar.kimlik

    @property
    def ham(self):
        return _BASLIK.pack(MAGIC, self.tur, self.kimlik, self.tuz, self.onek, self.parca)

    def yuva_kaydi(self, sira):
        govde = struct.pack(">I", sira) + self.yuvalar.ham
        return (govde + hashlib.sha256(self.ham + govde).digest()[:16]).ljust(_KAYIT_BOY, b"\x00")

    def yuvalari_yaz(self, f, yuvalar, esitle):
        """Yuvaları yerinde yeniler. İki kopya sırayla yazıldığı için yarıda kesilirse biri hep sağlam kalır."""
        f.seek(_BASLIK.size)
        alan = f.read(YUVA_ALANI)
        siralar = [k[0] if k else -1 for k in (self._kayit_coz(self.ham, alan[i:i + _KAYIT_BOY]) for i in (0, _KAYIT_BOY))]
        kayit = replace(self, yuvalar=yuvalar).yuva_kaydi(max(siralar) + 1)
        for sira in sorted((0, 1), key=siralar.__getitem__):
            f.seek(_BASLIK.size + sira * _KAYIT_BOY)
            f.write(kayit)
            esitle(f)


class ArkadaOzet:
    """SHA-256 özetini ayrı kolda hesaplar; çağıran bu sırada aynı veriyi şifreler ya da sıradakini çözer."""

    def __init__(self):
        self._ozet, self._kol, self._is = hashlib.sha256(), ThreadPoolExecutor(1), None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self._kol.shutdown()

    def ekle(self, veri):
        self.bekle()
        self._is = self._kol.submit(self._ozet.update, veri)

    def bekle(self):
        """Verilen son parça işlenene kadar bekler; ondan önce parçanın belleği değiştirilemez."""
        if self._is:
            self._is.result()
            self._is = None

    def sonuc(self):
        self.bekle()
        return self._ozet.digest()


class SifreliYazici:
    """tarfile'ın yazabildiği, veriyi parça parça şifreleyen akış. `with` ile kullanılır."""

    def __init__(self, f, ana, baslik):
        self._f, self._aes, self._baslik = f, AESGCM(ana.icerik_anahtari(baslik)), baslik
        self._sayac, self._yazilan, self._ozet = 0, 0, ArkadaOzet()
        self._tampon, self._dolu = memoryview(bytearray(PARCA)), 0
        f.write(baslik.ham + baslik.yuva_kaydi(1) * 2)

    def __enter__(self):
        return self

    def __exit__(self, *hata):
        self._ozet.__exit__(*hata)

    def tell(self):
        return self._yazilan

    def write(self, veri):
        veri = memoryview(veri)
        kalan = veri
        while kalan:
            # Dolu parça ancak arkasından veri gelince yazılır; sonuncusu "son" işaretini bitir'de alır.
            if self._dolu == PARCA:
                self._parca_yaz(son=False)
            n = min(PARCA - self._dolu, len(kalan))
            self._tampon[self._dolu:self._dolu + n] = kalan[:n]
            self._dolu, kalan = self._dolu + n, kalan[n:]
        self._yazilan += len(veri)
        return len(veri)

    def bitir(self):
        """Son parçayı yazar ve düz içeriğin özetini döndürür."""
        self._parca_yaz(son=True)
        return self._ozet.sonuc()

    def _parca_yaz(self, son):
        veri = self._tampon[:self._dolu]
        self._ozet.ekle(veri)
        sifreli = self._aes.encrypt(self._baslik.nonce(self._sayac), veri, self._baslik.ek_veri(son))
        self._f.write(struct.pack(">I", len(sifreli)))
        self._f.write(sifreli)
        self._sayac += 1
        self._ozet.bekle()
        self._dolu = 0


def parcalari_coz(f, anahtar, baslik):
    """Başlığı okunmuş dosyadan doğrulanmış düz parçalar üretir."""
    aes, sayac = AESGCM(anahtar.icerik_anahtari(baslik)), 0
    uzunluk = f.read(4)
    while True:
        if len(uzunluk) != 4:
            raise KilitHatasi("Kasa eksik: dosyanın sonu kesilmiş.")
        n = struct.unpack(">I", uzunluk)[0]
        if not ETIKET <= n <= baslik.parca + ETIKET:
            raise KilitHatasi("Kasa bozuk.")
        sifreli = f.read(n)
        if len(sifreli) != n:
            raise KilitHatasi("Kasa eksik: dosyanın sonu kesilmiş.")
        uzunluk = f.read(4)
        son = not uzunluk
        try:
            duz = aes.decrypt(baslik.nonce(sayac), sifreli, baslik.ek_veri(son))
        except InvalidTag:
            if sayac == 0 and isinstance(baslik, EskiBaslik):
                raise YanlisSifre("Şifre yanlış.") from None
            raise KilitHatasi("Kasa bozulmuş ya da değiştirilmiş; açılmadı.") from None
        yield duz
        if son:
            return
        sayac += 1


class CozenOkuyucu(io.RawIOBase):
    """Çözülen parçaları tarfile'a okunabilir akış olarak sunar."""

    def __init__(self, parcalar):
        self._parcalar, self._tampon, self._bitti = parcalar, bytearray(), False

    def readable(self):
        return True

    def read(self, n=-1):
        while not self._bitti and (n < 0 or len(self._tampon) < n):
            parca = next(self._parcalar, None)
            if parca is None:
                self._bitti = True
            else:
                self._tampon += parca
        n = len(self._tampon) if n < 0 else n
        veri = bytes(self._tampon[:n])
        del self._tampon[:n]
        return veri

    def tuket(self):
        """Son parça doğrulanana kadar okur; kesilmiş kasa ancak burada anlaşılır."""
        while not self._bitti:
            self.read(PARCA)
