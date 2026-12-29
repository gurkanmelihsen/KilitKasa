[Türkçe](README.md)

# KilitKasa

A small offline tool that encrypts files and folders from the Windows right-click menu.

![Main window](varlik/ekran-ana-en.png)

- **Folders stay where they are.** Everything inside, file names included, goes into one encrypted vault.
- **One master password.** Changing it moves your vaults to the new password without encrypting them again.
- **A recovery key in case you forget.** You can also set security questions that work only on this computer.
- **Nothing is left open by accident.** An item locks itself when you close it, or at the latest when the time you chose runs out.
- **The original is deleted last.** Nothing is deleted until the encrypted copy has been read back from disk and verified, and the files are known not to have changed meanwhile.
- **No administrator rights, no internet.** It goes online only to look for a new version, and only if you want it to. Dates and hidden/read-only attributes come back when you unlock.
- **English and Turkish.** Starts in the language of Windows; change it under Settings → **Language (Dil)**, and the right-click menu follows.

## Installation

### Ready-made program

1. Download `KilitKasa-Kur.exe` from the Releases page and double-click it. You do not need to download anything else.
2. Press **Install**. The app is added to the Start menu, the right-click menu and, if you want, the desktop. It installs for your account only and needs no administrator rights.
3. Press **Open KilitKasa**. First you accept the terms of use and the privacy notice, then the user guide opens; it also covers safe use, common mistakes and risks. Then you set your master password and recovery key. The setup file stays where it is; if you like, the switch on the last screen moves it to the Recycle Bin. You can open the guide again later with the **Guide** button at the top of the window.

The program is not digitally signed, so Windows SmartScreen may show "Windows protected your PC". If you downloaded the file from the Releases page of this repository, continue with **More info** → **Run anyway**.

**Settings → Updates** has two options: **Open page** opens the download page in your browser, and **Check for new versions automatically** asks GitHub for the latest version number at most once a day and tells you in the main window. Your password, files and vault names are not sent; GitHub only sees your IP address. The setup window asks for this choice too. When the switch is off, the program never connects to the internet.

To update, just run the new `KilitKasa-Kur.exe`; your password, settings and vaults are kept. To uninstall, use **Settings → Uninstall the app** in the program, **Uninstall KilitKasa** in the Start menu or the apps list in Windows; before deleting anything it searches your drives, lists your locked files and asks for confirmation. Vaults stay encrypted, so remove their locks first. If you delete the program folder by hand, this warning does not appear.

To use it without installing, extract `KilitKasa.zip` to a permanent folder and run `KilitKasa.exe`. If you move the folder, turn the right-click menu on again.

**To check the file you downloaded**, compare the hash from the command below with the SHA-256 value on the Releases page. If they match, the file is complete and was not changed on the way.

```powershell
Get-FileHash .\KilitKasa-Kur.exe
```

### From source

Requires Windows 10/11 and Python 3.12 or later.

```powershell
pip install -r requirements.txt
python kilit.pyw
```

## Usage

| Task | How |
|---|---|
| Lock a folder or file | Drag it onto the main window |
| Lock a folder | Right-click the folder → **Lock / Unlock** |
| Lock a file | Right-click the file → **Encrypt**; you can select more than one |
| Open temporarily | Double-click `KİLİTLİ.kilit` in the folder, or the `.kilit` file (“kilitli” means locked; the name is the same in both languages) |
| Lock again | Close the file or the folder window; it locks itself a few seconds later |
| Remove the lock for good | **Remove lock** next to the item in the main window, or right-click the `.kilit` file → **Remove lock**; the content goes back to its place and does not open by itself |
| Forgot the password | **I forgot my password** in the password window |

On Windows 11 the menu is under **Show more options** (Shift+F10). While an item is open, an icon stays next to the clock; open items are also locked when you lock the screen (Win+L) or shut down the computer. Settings also has a backup folder, hiding file names, and remembering the password for a short time. All three are off by default.

![Window for setting the password](varlik/ekran-sifre-en.png)

## Limits you should know

- **If you forget the password,** only your recovery key or the security questions you set on this computer will help. Without either, the content cannot be recovered; there is no back door.
- Someone who knows the answers to your security questions and gets into your Windows session can open your vaults.
- Closing cannot be detected in every program. In programs with tabs, such as a PDF open in a browser, locking is left to the timer.
- If you delete the vault file, the content is gone too. Keep a separate backup of important files.
- While an item is unlocked, its files are unencrypted on disk.
- On an SSD, there is no guarantee that every trace of the deleted originals is gone. Use BitLocker to protect the whole disk.
- Sync tools such as OneDrive may keep the old version of the original in their online recycle bin or version history.
- Windows may keep small previews of pictures, and programs such as Word may keep auto-recovery copies, in their own folders. KilitKasa does not delete these.
- If the same file has a hard link in another folder, the content stays unencrypted there; you get a warning when you lock it.
- Locking and unlocking need free disk space equal to the size of the content. While an item is open, its encrypted copy also stays next to it, hidden.
- Open items are locked while the computer shuts down, but large items can take a while. If you shut down without waiting on the Windows screen, the power goes out, or a program still holds the file open, the item stays unencrypted. If Windows is set to end programs without waiting (`AutoEndTasks`), there are only a few seconds; small items are locked first and Settings shows this limit. Unfinished work is rolled back the next time the program starts and no content is lost. The **Remind me of open items** setting shows what stayed unencrypted when you sign in.
- The code has not been through an independent security audit.

## How does it work?

The content is encrypted with **AES-256-GCM** in 1 MiB chunks, using a key derived for each vault from a random **master key**. The master key is stored wrapped in two separate slots at the start of every vault: one with the password (**scrypt**, N=2¹⁷, r=8, p=1), one with the recovery key. When the password changes, only the slots are rewritten. The fixed header and the "last chunk" flag are authenticated with every chunk, so damage, tampering and truncation are detected. The encryption itself comes from the [`cryptography`](https://cryptography.io) library.

```
fixed header (45 bytes)  magic 8 | type 1 | master key id 8 | salt 16 | nonce prefix 8 | chunk size 4
slots (2 x 256 bytes)    sequence 4 | password slot 79 | recovery slot 60 | digest 16 | padding
chunk                    length 4 | AES-GCM(tar stream) | associated data = fixed header + last chunk flag
```

Version 1 and 2.0.0 vaults can be opened and move to this format when they are locked again. Older versions cannot open this format.

The master password, the recovery key and the answers themselves are never saved. `%APPDATA%\KilitKasa` holds the wrapped master key, the settings and the paths of the vaults. The slot for the security questions is not written into vaults; it is stored only here, tied to the Windows account (DPAPI).

Locking steps: write to a temporary vault → read it back from disk and verify → move the originals aside → check that they have not changed → put the vault in place → delete the originals. If temporarily opened content has not changed at all, the encrypted copy kept aside is verified and put back instead of encrypting again. This needs a disk that stamps every change reliably; on FAT, exFAT and network drives the content is encrypted again every time. If the work is interrupted at any step, the next start finishes it or undoes it; the tests try an interruption at every move and delete.

Against vaults that come from someone else:

- The internet mark of a downloaded vault passes to the files inside it, so Windows warnings are not bypassed.
- Programs and scripts are not run automatically when unlocked; they are only shown in their folder.
- A vault that imitates your key id, asks for too much memory or tries to write outside its folder is not opened.

## Development

```powershell
python -X utf8 -m unittest discover -s testler -t . -v
```

```powershell
.\derle.ps1
```

The tests work only in temporary folders; the interface tests open windows on the screen for a short time. `derle.ps1` also needs `pip install pyinstaller`. When a tag that matches the program's version (for example `v2.15.0`) is pushed, GitHub Actions builds and publishes the package.

| File | Purpose |
|---|---|
| `kilitkasa/sifreleme.py` | Master key, slots, vault header, encrypted stream |
| `kilitkasa/hesap.py` | Master password, recovery key, security questions |
| `kilitkasa/kasa.py` | Locking, unlocking, verifying, recovering interrupted work |
| `kilitkasa/kullanim.py` | Detecting that a file was closed |
| `kilitkasa/kilitleme.py` | All steps of locking: vault, name hiding, list, backup |
| `kilitkasa/nobetci.py` | Watching open items and locking them |
| `kilitkasa/yedek.py` | Second encrypted copy of a vault |
| `kilitkasa/tek_kopya.py` | Running as a single process |
| `kilitkasa/depo.py` | Settings and vault list |
| `kilitkasa/kabuk.py` | Explorer menu |
| `kilitkasa/surum_denetimi.py` | Checking for a new version; the only part that goes online |
| `kilitkasa/kurulum.py`, `arayuz/kurucu.py` | Installing, updating and uninstalling |
| `kilitkasa/dil.py`, `ingilizce.py` | Language choice and the English texts |
| `kilitkasa/arayuz/merkez.py` | Hub that passes requests to windows |
| `kilitkasa/arayuz/kilavuz.py` | Guide shown on the first start |
| `kilitkasa/arayuz/kosullar.py`, `varlik/*.md` | Terms of use and privacy notice |
| `kilitkasa/arayuz/tepsi.py` | Icon next to the clock, screen lock and shutdown notifications |
| `kilitkasa/arayuz/` | Windows, settings, drag and drop |
| `testler/test_guvenlik.py` | Security holes and data-loss paths that were found and closed |

## Suggestions and problems

**Settings → About → Send a suggestion or report a problem** in the app opens the [form](https://github.com/gurkanmelihsen/KilitKasa/issues/new/choose) on GitHub in your browser. It needs a GitHub account and what you write is public.

## Reporting a vulnerability

Please do not post it publicly; [SECURITY.md](SECURITY.md) explains how to report it privately.

## License and terms

The source code is under the [MIT](LICENSE) license. On first start the app asks you to accept the [terms of use](varlik/kosullar.en.md) and the [privacy notice](varlik/gizlilik.en.md), each with its checkbox at the end of the text; later you can read them under Settings → **About**. In the packaged app the licenses of third-party components are there too.
