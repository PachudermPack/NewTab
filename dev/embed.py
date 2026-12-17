import re
import base64
from pathlib import Path

# Папка, из которой запущен скрипт — она же папка с HTML
ROOT = Path.cwd()
HTML_FILE = ROOT / "index.html"
OUTPUT_FILE = ROOT / "index_embedded.html"

MIME_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".avif": "image/avif",
    ".svg": "image/svg+xml",
    ".gif": "image/gif",
    ".ico": "image/x-icon",
    ".otf": "font/otf",
    ".ttf": "font/ttf",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
}

# Проверяем, что мы в правильной папке
if not HTML_FILE.exists():
    raise SystemExit(f"index.html не найден в {ROOT}\nЗапусти скрипт из папки с index.html")


def file_to_data_uri(filepath: Path):
    ext = filepath.suffix.lower()
    mime = MIME_TYPES.get(ext)
    if not mime:
        return None
    data = base64.b64encode(filepath.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def resolve(path: str):
    # Убираем ./ и пробелы, отбрасываем query/fragment (#hash, ?v=1)
    clean = path.strip().strip("'\"").split("?")[0].split("#")[0]
    clean = clean.lstrip("./")
    if not clean:
        return None
    return (ROOT / clean).resolve()


def embed(path: str):
    """Возвращает data URI или None, если файл не найден / не поддерживается."""
    if path.startswith(("http://", "https://", "data:", "//")):
        return None

    filepath = resolve(path)
    if filepath is None or not filepath.is_file():
        print(f"SKIP (not found): {path}")
        return None

    # Защита от выхода за пределы папки проекта
    try:
        filepath.relative_to(ROOT)
    except ValueError:
        print(f"SKIP (outside root): {path}")
        return None

    data_uri = file_to_data_uri(filepath)
    if not data_uri:
        print(f"SKIP (unsupported): {path}")
        return None

    print(f"Embedded: {path}")
    return data_uri


html = HTML_FILE.read_text(encoding="utf-8")


# ---- src="..." и href="..." для локальных ассетов ----
def replace_attr(match):
    attr = match.group(1)
    quote = match.group(2)
    path = match.group(3)

    # href у <a> трогать не нужно — там ссылки на сайты
    if attr == "href" and not re.search(r"\.(webp|png|jpe?g|avif|svg|gif|ico|woff2?|otf|ttf)$", path, re.I):
        return match.group(0)

    data_uri = embed(path)
    if not data_uri:
        return match.group(0)
    return f"{attr}={quote}{data_uri}{quote}"


html = re.sub(
    r'\b(src|href)=(["\'])(.*?)\2',
    replace_attr,
    html,
    flags=re.IGNORECASE | re.DOTALL,
)


# ---- url(...) внутри CSS ----
def replace_url(match):
    raw = match.group(1)
    path = raw.strip().strip("'\"")

    data_uri = embed(path)
    if not data_uri:
        return match.group(0)
    return f'url("{data_uri}")'


html = re.sub(
    r'url\(\s*([^)]*?)\s*\)',
    replace_url,
    html,
    flags=re.IGNORECASE,
)


OUTPUT_FILE.write_text(html, encoding="utf-8")

size_kb = OUTPUT_FILE.stat().st_size / 1024
print()
print(f"DONE → {OUTPUT_FILE.name} ({size_kb:.1f} KB)")