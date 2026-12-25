import argparse
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HEADERS = {'PREÁMBULO', 'DECLARACIÓN'}


def page_lines(page, fonts):
    rows = {}
    for node in page.findall('text'):
        size = fonts.get(node.get('font'), 0)
        content = ''.join(node.itertext()).strip()
        if size <= 8 or not content or re.fullmatch(r'\d{1,3}', content):
            continue
        if content.startswith(('CONSTITUCIÓN POLÍTICA DEL PERÚ', 'MINISTERIO DE JUSTICIA Y DERECHOS HUMANOS')):
            continue
        top = int(node.get('top', '0'))
        left = int(node.get('left', '0'))
        rows.setdefault(top, []).append((left, content))

    return [(top, ' '.join(content for _, content in sorted(row))) for top, row in sorted(rows.items())]


def heading(line):
    if line in HEADERS:
        return f'## {line.title()}'
    if re.fullmatch(r'TÍTULO [IVX]+', line):
        return f'## {line}'
    if re.fullmatch(r'CAPÍTULO [IVX]+', line):
        return f'### {line}'
    if re.fullmatch(r'DISPOSICIONES FINALES Y TRANSITORIAS', line):
        return f'## {line}'
    if re.fullmatch(r'DISPOSICIONES TRANSITORIAS ESPECIALES', line):
        return f'## {line}'
    return None


def extract_lines(root):
    fonts = {font.get('id'): int(font.get('size', '0')) for font in root.iter('fontspec')}
    lines = []
    started = False
    for page in root.findall('page'):
        for top, line in page_lines(page, fonts):
            if not started:
                if line == 'PREÁMBULO':
                    started = True
                    lines.append((page.get('number'), 0, line))
                continue
            if line.startswith('CUADRO DE MODIFICACIONES'):
                return lines
            lines.append((page.get('number'), top, line))
            if 'protección y conservación del ecosistema de dicho Continente.' in line:
                return lines
    return lines


def render(lines):
    blocks = []
    paragraph = []
    previous_page = None
    previous_top = None

    for index, (page_number, top, line) in enumerate(lines):
        clean = re.sub(r'\s+', ' ', line).strip()
        if paragraph and page_number == previous_page and top - previous_top > 17:
            blocks.append(' '.join(paragraph))
            paragraph = []

        next_line = lines[index + 1][2] if index + 1 < len(lines) and lines[index + 1][0] == page_number else ''
        if re.match(r'^Artículo \d+(?:-[A-Z])?\.-', next_line) and paragraph:
            blocks.append(' '.join(paragraph))
            paragraph = []

        mark = heading(clean)
        if mark:
            if paragraph:
                blocks.append(' '.join(paragraph))
                paragraph = []
            blocks.append(mark)
            previous_page = page_number
            previous_top = top
            continue

        article = re.match(r'^(Artículo \d+(?:-[A-Z])?)(?:\.-|\.)\s*(.*)$', clean)
        if article:
            if paragraph:
                blocks.append(' '.join(paragraph))
                paragraph = []
            blocks.append(f'## {article.group(1)}')
            if article.group(2):
                paragraph.append(article.group(2))
            previous_page = page_number
            previous_top = top
            continue

        if clean.isupper() and len(re.sub('[^A-ZÁÉÍÓÚÑÜ]', '', clean)) >= 5 and clean != 'EL CONGRESO CONSTITUYENTE DEMOCRÁTICO':
            if paragraph:
                blocks.append(' '.join(paragraph))
                paragraph = []
            if blocks and blocks[-1].startswith('#### ') and page_number == previous_page and top - previous_top <= 14:
                blocks[-1] += ' ' + clean
                previous_page = page_number
                previous_top = top
                continue
            level = '###' if clean.startswith(('DE LA PERSONA Y DE LA SOCIEDAD', 'DE LA ESTRUCTURA DEL ESTADO', 'DE LAS GARANTÍAS CONSTITUCIONALES', 'DE LAS GARANTIAS CONSTITUCIONALES', 'DE LA REFORMA DE LA CONSTITUCIÓN', 'DEL ESTADO Y LA NACIÓN', 'DEL RÉGIMEN ECONÓMICO')) else '####'
            blocks.append(f'{level} {clean}')
            previous_page = page_number
            previous_top = top
            continue

        if paragraph and (re.match(r'^(?:\d+\.|[a-h]\.)\s', clean) or re.match(r'^(Artículo \d+(?:-[A-Z])?(?:\.-|\.)|TÍTULO [IVX]+|CAPÍTULO [IVX]+)', clean)):
            blocks.append(' '.join(paragraph))
            paragraph = []
        paragraph.append(clean)
        previous_page = page_number
        previous_top = top

    if paragraph:
        blocks.append(' '.join(paragraph))
    seen = set()
    unique = []
    for block in blocks:
        if block.startswith(('## TÍTULO ', '### DE LA PERSONA Y DE LA SOCIEDAD', '### DEL ESTADO Y LA NACIÓN', '### DEL RÉGIMEN ECONÓMICO', '### DE LA ESTRUCTURA DEL ESTADO', '### DE LAS GARANTÍAS CONSTITUCIONALES', '### DE LAS GARANTIAS CONSTITUCIONALES', '### DE LA REFORMA DE LA CONSTITUCIÓN')) and block in seen:
            continue
        seen.add(block)
        unique.append(block)
    return re.sub(r' +([,.;:])', r'\1', '\n\n'.join(unique)) + '\n'


def main():
    parser = argparse.ArgumentParser(description="Transcribir la edición constitucional de diciembre de 2023.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("destino", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temporary:
        xml_path = Path(temporary) / 'constitucion.xml'
        subprocess.run(
            ["pdftohtml", "-xml", "-i", "-hidden", str(args.pdf), str(xml_path)],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        root = ET.parse(xml_path).getroot()

    args.destino.write_text(render(extract_lines(root)), encoding="utf-8")


if __name__ == '__main__':
    main()
