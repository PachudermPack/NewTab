import base64
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
SHIP = ROOT / "ship"
TMP = ROOT / "build"
ASSET = re.compile(r"(?<![\w/.])\./((?:[\w-]+/)*[\w.-]+\.(?:webp|woff2))")
MIME = {".webp": "image/webp", ".woff2": "font/woff2"}


def read(name):
    return (SRC / name).read_text(encoding="utf-8")


def inline(text):
    def rep(m):
        p = SRC / "assets" / m.group(1)
        return f"data:{MIME[p.suffix]};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"
    return ASSET.sub(rep, text)


def main():
    defaults = inline(read("defaults.js"))
    index = read("index.html").replace("{{css}}", inline(read("index.css"))).replace("{{defaults}}", defaults).replace("{{js}}", read("index.js"))
    config = read("config.html").replace("{{defaults}}", defaults)
    (SHIP / "data").mkdir(parents=True, exist_ok=True)
    (SHIP / "index.html").write_text(index, encoding="utf-8")
    (SHIP / "data" / "config.html").write_text(config, encoding="utf-8")
    subprocess.run(
        [
            sys.executable, "-m", "PyInstaller", "--onefile", "--windowed", "--clean", "--noconfirm",
            "--exclude-module", "unittest",
            "--name", "config", "--distpath", str(SHIP), "--workpath", str(TMP), "--specpath", str(TMP),
            str(ROOT / "server" / "server.py"),
        ],
        check=True,
    )
    shutil.rmtree(TMP, ignore_errors=True)
    print(f"Готово: {SHIP}")


if __name__ == "__main__":
    main()
