"""KilitAraci başlatıcısı (kaynaktan çalıştırma ve PyInstaller girişi)."""
import sys

from kilitaraci.uygulama import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
