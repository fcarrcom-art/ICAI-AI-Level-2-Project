import os, sys, json, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT / "smart_translator" / "app.py"
CONFIG = Path.home() / "SmartDocumentTranslator" / "config.json"
LOG = ROOT / "ocr_repair_log.txt"

def log(message):
    print(message, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(str(message) + "\n")

def find_tesseract():
    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe",
    ]
    found = shutil.which("tesseract")
    if found:
        candidates.append(Path(found))
    if os.name == "nt":
        try:
            import winreg
            registry_keys = [
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            ]
            for hive, key_path in registry_keys:
                try:
                    parent = winreg.OpenKey(hive, key_path)
                    for i in range(winreg.QueryInfoKey(parent)[0]):
                        try:
                            sub = winreg.OpenKey(parent, winreg.EnumKey(parent, i))
                            display = ""
                            install = ""
                            for name in ("DisplayName", "InstallLocation"):
                                try:
                                    val, _ = winreg.QueryValueEx(sub, name)
                                    if name == "DisplayName":
                                        display = str(val)
                                    else:
                                        install = str(val)
                                except OSError:
                                    pass
                            if "tesseract" in display.lower() and install:
                                candidates.append(Path(install) / "tesseract.exe")
                            sub.Close()
                        except OSError:
                            pass
                    parent.Close()
                except OSError:
                    pass
        except Exception:
            pass
    checked = set()
    for item in candidates:
        try:
            p = str(item.resolve())
            if p.lower() not in checked and Path(p).is_file():
                checked.add(p.lower())
                return p
        except Exception:
            pass
    return None

def main():
    LOG.write_text("Smart Document Translator OCR diagnostic log\n", encoding="utf-8")
    log("Application folder: " + str(ROOT))
    log("Python interpreter: " + sys.executable)
    if not APP.exists():
        log("ERROR: smart_translator\\app.py was not found. Put this repair file beside install_and_run.bat.")
        return 2

    try:
        import PIL
        import pytesseract
        log("Pillow: " + getattr(PIL, "__version__", "available"))
        log("pytesseract: " + getattr(pytesseract, "__version__", "available"))
    except Exception as e:
        log("ERROR: Python OCR package import failed: " + repr(e))
        return 3

    exe = find_tesseract()
    if not exe:
        log("ERROR: The separate Tesseract OCR Windows program was NOT found.")
        log(r"Expected default path: C:\Program Files\Tesseract-OCR\tesseract.exe")
        log("Install from https://github.com/UB-Mannheim/tesseract/wiki")
        log("During installation select English language data, then run this repair again.")
        return 4

    log("Tesseract executable: " + exe)
    ver = subprocess.run([exe, "--version"], capture_output=True, text=True)
    if ver.returncode != 0:
        log("ERROR: Tesseract was found but did not run: " + (ver.stderr or ver.stdout))
        return 5
    log((ver.stdout or ver.stderr).splitlines()[0])

    langs = subprocess.run([exe, "--list-langs"], capture_output=True, text=True)
    lang_text = (langs.stdout or "") + "\n" + (langs.stderr or "")
    log("Tesseract languages:")
    for line in lang_text.splitlines():
        if line.strip():
            log("  " + line.strip())
    if langs.returncode != 0 or "eng" not in lang_text.split():
        log("ERROR: English language data eng.traineddata is not installed.")
        log("Re-run the Tesseract installer and add English language data.")
        return 6

    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else {}
    except Exception:
        cfg = {}
    cfg["tesseract_path"] = exe
    CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    log("Saved Tesseract executable path to: " + str(CONFIG))

    pytesseract.pytesseract.tesseract_cmd = exe
    try:
        pytesseract.get_tesseract_version()
        installed = pytesseract.get_languages(config="")
        if "eng" not in installed:
            log("ERROR: pytesseract does not see the English language model.")
            return 7
        # Test the complete OCR call using a generated sample image.
        from PIL import Image, ImageDraw, ImageFont
        image = Image.new("RGB", (900, 180), "white")
        draw = ImageDraw.Draw(image)
        font_path = r"C:\Windows\Fonts\arial.ttf"
        try:
            font = ImageFont.truetype(font_path, 48)
        except Exception:
            font = ImageFont.load_default()
        draw.text((25, 45), "INVOICE OCR TEST 12345", fill="black", font=font)
        sample = pytesseract.image_to_string(image, lang="eng", config="--psm 6")
        log("Test OCR output: " + repr(sample.strip()))
        if "12345" not in sample.replace(" ", ""):
            log("WARNING: Tesseract started, but sample OCR result was not exact.")
        else:
            log("SUCCESS: Tesseract OCR test passed.")
    except Exception as e:
        log("ERROR: pytesseract could not communicate with Tesseract: " + repr(e))
        return 8

    log("Launching Smart AI Document Translator...")
    subprocess.Popen([sys.executable, str(APP)], cwd=str(ROOT))
    return 0

if __name__ == "__main__":
    try:
        result = main()
    except Exception as e:
        log("UNEXPECTED ERROR: " + repr(e))
        result = 99
    if result:
        log("Repair stopped with error code " + str(result))
        input("Press Enter to close this window...")
    sys.exit(result)
