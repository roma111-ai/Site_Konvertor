"""Text-only document conversion without external relationships or markup evaluation."""
import os
import zipfile
from pathlib import Path
from xml.parsers import expat


def read_docx(source):
    namespaces = {"http://schemas.openxmlformats.org/wordprocessingml/2006/main",
                  "http://purl.oclc.org/ooxml/wordprocessingml/main"}
    parts = []
    in_text = False

    def reject(*args):
        raise ValueError("Недопустимая структура DOCX")

    def start(tag, attrs):
        nonlocal in_text
        namespace, _, name = tag.rpartition("|")
        if namespace in namespaces:
            in_text = name == "t"
            if name in ("br", "cr", "tab"):
                parts.append("\t" if name == "tab" else "\n")

    def end(tag):
        nonlocal in_text
        in_text = False
        namespace, _, name = tag.rpartition("|")
        if namespace in namespaces and name == "p":
            parts.append("\n")

    parser = expat.ParserCreate(namespace_separator="|")
    parser.StartDoctypeDeclHandler = reject
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = lambda text: parts.append(text) if in_text else None
    with zipfile.ZipFile(source) as archive:
        info = archive.getinfo("word/document.xml")
        if info.file_size > 16 * 1024**2 or info.compress_type not in (0, 8):
            reject()
        with archive.open(info) as stream:
            parser.ParseFile(stream)
    return "".join(parts).removesuffix("\n")


def write_pdf(text, target):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen.canvas import Canvas

    fonts = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts/arial.ttf",
             Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
             Path("/usr/share/fonts/dejavu/DejaVuSans.ttf")]
    font = next((f for f in fonts if f.is_file()), None)
    if font is None:
        raise ValueError("Установите Arial или DejaVu Sans")
    pdfmetrics.registerFont(TTFont("Body", str(font)))
    pdf = Canvas(str(target), pagesize=A4)
    width, height = A4
    y = height - 48
    pdf.setFont("Body", 11)
    widths = {}
    for paragraph in text.split("\n"):
        line, length = [], 0
        for ch in paragraph.expandtabs(4) + "\n":
            if ch not in widths:
                widths[ch] = pdfmetrics.stringWidth(ch, "Body", 11)
            if ch == "\n" or length + widths[ch] > width - 96:
                if y < 48:
                    if pdf.getPageNumber() >= 500:
                        raise ValueError("В документе больше 500 страниц")
                    pdf.showPage()
                    pdf.setFont("Body", 11)
                    y = height - 48
                pdf.drawString(48, y, "".join(line))
                y -= 15
                line, length = [], 0
            if ch != "\n":
                line.append(ch)
                length += widths[ch]
    pdf.save()


def document_job(source, target):
    if source.suffix == ".docx":
        target.write_text(read_docx(source), encoding="utf-8", newline="\n")
    else:
        if source.stat().st_size > 4 * 1024**2:
            raise ValueError("Размер текста превышает 4 МиБ")
        text = source.read_text(encoding="utf-8-sig")
        if "\x00" in text:
            raise ValueError("Ожидается текст UTF-8")
        write_pdf(text, target)
