# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.25,<3"]
# ///
"""Print the ordered Markdown sources, then verify navigation and save the book."""
from pathlib import Path
from html import escape
import json
import os
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
ANCHOR = re.compile(r'^<a id="v19-p(\d+)"></a>\s*$', re.M)
IMAGE = re.compile(r'(!\[[^\]]*\]\()([^ )]+)(\))')


def read_pages(book):
    pages = {}
    for name in book['files']:
        file = ROOT / name
        bits = ANCHOR.split(file.read_text())
        if bits[0].strip():
            raise ValueError(f'Нет якоря в начале {name}.')
        for key, text in zip(bits[1::2], bits[2::2]):
            key = int(key)
            if key in pages:
                raise ValueError(f'Повтор якоря {key} в {name}.')
            def asset(match):
                path = (file.parent / unquote(match[2])).resolve()
                if not path.is_file() or not path.is_relative_to(ROOT / 'assets'):
                    raise ValueError(f'Не найдена иллюстрация {match[2]} в {name}.')
                return match[1] + path.as_uri() + match[3]
            text = IMAGE.sub(asset, text)
            text = re.sub(r'(\]\()(?:[^)(\s]+\.md)?#(v19-p\d+|src-[SF]\d+)(\))', r'\1#\2\3', text)
            pages[key] = text.strip()
    return pages


def make_html(book, pages):
    # Comments mark boundaries for Pandoc without interfering with tables, emphasis
    # or the figure-pair filter used for the independently printable pond chapter.
    data = '\n\n'.join(f'<!--bookpage={key}-->\n\n{body}' for key,body in pages.items())
    html = subprocess.run([
        'pandoc', '--from=gfm', '--to=html5', '--wrap=none',
        '--lua-filter', str(ROOT/'print/figures.lua'),
    ], input=data, text=True, capture_output=True, check=True).stdout
    chunks = re.split(r'<!--bookpage=(\d+)-->', html)
    if list(map(int, chunks[1::2])) != list(pages):
        raise ValueError('Pandoc изменил порядок разделов.')
    sheets=[]
    for number,(key,body) in enumerate(zip(chunks[1::2],chunks[2::2]),1):
        wide = int(key) in book['landscape']
        head = '' if number==1 else '<header><span>ВАВИЛОВА, 86</span><a href="#v19-p3">Содержание</a></header>'
        footer=f'<footer><span>Семёновское · Гарибальди · Вавилова</span><a href="#v19-p{key}">{number}</a></footer>'
        sheets.append(f'<article class="sheet {"wide" if wide else "portrait"}" id="v19-p{key}">{head}<div class="area"><div class="content">{body}</div></div>{footer}</article>')
    css=(ROOT/'print/book.css').read_text()
    fit=(ROOT/'print/fit.js').read_text()
    return f'<!doctype html><html lang="ru"><meta charset="utf-8"><title>{escape(book["title"])}</title><style>{css}</style><body>{"".join(sheets)}<script>{fit}</script></body></html>'


def finalize(raw, target, book, pages):
    numbers={key:idx for idx,key in enumerate(pages,1)}
    with pdf.open(raw) as doc:
        if doc.is_repaired:
            raise ValueError('Браузер записал повреждённый PDF.')
        if len(doc) != len(pages):
            raise ValueError(f'В печати {len(doc)} листов, в исходнике {len(pages)}. Проверь вёрстку.')
        destinations=doc.resolve_names()
        for key,num in numbers.items():
            anchor=f'v19-p{key}'
            if destinations.get(anchor,{}).get('page')!=num-1:
                raise ValueError(f'Неверная ссылка на раздел {key}.')
            if 'LAYOUT_OVERFLOW' in doc[num-1].get_text():
                raise ValueError(f'Материал раздела {key} не помещается. Сократи верстку или раздели лист.')
        outline=[[level,title,numbers[key]] for level,title,key in book['bookmarks']]
        doc.set_toc(outline,collapse=1)
        md=doc.metadata
        md.update(title=book['title'],author=book['author'],subject='Полная краеведческая статья · '+book['version'],keywords='Москва, Семёновское, Вавилова, Гарибальди')
        doc.set_metadata(md)
        doc.save(target,garbage=3,deflate=True)


def main():
    browsers=[os.getenv('CHROME_BIN'),shutil.which('google-chrome'),shutil.which('chromium'),shutil.which('chromium-browser'),'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/Applications/Chromium.app/Contents/MacOS/Chromium']
    chrome=next((x for x in browsers if x and os.access(x,os.X_OK)),None)
    if not chrome or not shutil.which('pandoc'):
        raise SystemExit('Для полной сборки нужны Pandoc и Chrome / Chromium. Путь к браузеру можно задать через CHROME_BIN.')
    book=json.loads((ROOT/'book.json').read_text())
    pages=read_pages(book)
    output=ROOT/'build'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work=Path(tmp)
        html=work/'book.html'
        html.write_text(make_html(book,pages))
        raw=work/'printed.pdf'
        run=subprocess.run([chrome,'--headless','--no-first-run','--disable-extensions','--disable-gpu','--disable-background-networking','--no-pdf-header-footer',
            f'--user-data-dir={work/"profile"}',f'--print-to-pdf={raw}',html.as_uri()],capture_output=True,text=True,timeout=240)
        # On macOS Chrome can hit its shutdown watchdog after finishing the PDF.
        # Accept this specific late exit only if the PDF passes finalize().
        late_exit = 'Teardown watchdog expired' in run.stderr and f'bytes written to file {raw}' in run.stderr
        if not raw.is_file() or (run.returncode and not late_exit):
            raise RuntimeError(run.stderr)
        compiled=work/'finished.pdf'
        finalize(raw,compiled,book,pages)
        dest=output/'vavilova-86.pdf'
        compiled.replace(dest)
        print(dest)


if __name__=='__main__':
    main()
