"""Build the pond chapter with Pandoc and a local Chrome or Chromium browser."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def standalone_chapter():
    chapter = (ROOT / "chapters/pond.md").read_text(encoding="utf-8")
    catalog = (ROOT / "chapters/sources.md").read_text(encoding="utf-8")
    # An empty anchor before a heading would be printed on the preceding sheet.
    chapter = re.sub(
        r'^<a id="(v19-p\d+)"></a>\n+(#{1,6} [^\n]+)$',
        r'\2 {#\1}', chapter, flags=re.MULTILINE,
    )

    def primary_source(match):
        code = match.group(2)
        marker = f'<a id="src-{code}"></a>'
        if marker not in catalog:
            raise ValueError(f"В указателе нет источника {code}.")
        entry = catalog.split(marker, 1)[1].lstrip().split("\n\n", 1)[0]
        url = re.search(r'\]\((https?://[^\s]+?)\)(?:\.|$)', entry)
        if not url:
            raise ValueError(f"Для источника {code} не найдена ссылка.")
        label = match.group(1).removesuffix(" в указателе источников")
        return f"[{label} · {code}]({url.group(1)})"

    return re.sub(r'\[([^\]]+)\]\(sources\.md#src-([A-Z]\d+)\)', primary_source, chapter)


def main():
    pandoc = shutil.which("pandoc")
    browsers = [
        os.environ.get("CHROME_BIN"),
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    chrome = next((path for path in browsers if path and os.access(path, os.X_OK)), None)
    if not pandoc or not chrome:
        raise SystemExit("Для сборки нужны Pandoc и Chrome или Chromium. Путь к браузеру можно задать через CHROME_BIN.")
    output_dir = ROOT / "build"
    output_dir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir) as scratch:
        work = Path(scratch)
        html = work / "chapter.html"
        pdf = work / "chapter.pdf"
        subprocess.run([
            pandoc, "--from=gfm+attributes", "--to=html5", "--standalone",
            "--section-divs", "--embed-resources", "--metadata", "lang=ru",
            "--metadata", "pagetitle=Пруд у Вавилова, 86",
            "--metadata", "author=Даша", "--template", str(ROOT / "print/chapter.html"),
            "--css", str(ROOT / "print/chapter.css"),
            "--lua-filter", str(ROOT / "print/figures.lua"), "-o", str(html),
        ], cwd=ROOT / "chapters", input=standalone_chapter(), text=True, check=True)
        printed = subprocess.run([
            chrome, "--headless", "--no-first-run", "--disable-extensions", "--disable-gpu",
            "--disable-background-networking", "--no-pdf-header-footer",
            f"--user-data-dir={work / 'profile'}", f"--print-to-pdf={pdf}",
            html.as_uri(),
        ], capture_output=True, text=True, timeout=120)
        if printed.returncode:
            raise SystemExit(printed.stderr or "Не удалось напечатать главу в PDF.")
        if not pdf.is_file() or pdf.stat().st_size < 1000:
            raise SystemExit("Браузер не создал PDF.")
        target = output_dir / "vavilova-86-pond.pdf"
        pdf.replace(target)
        print(target)


if __name__ == "__main__":
    main()
