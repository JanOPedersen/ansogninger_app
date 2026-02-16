import os
import shutil
import subprocess
import tempfile
import zipfile
from lxml import etree
from docxtpl import DocxTemplate

TEMPLATE_PATH = r"C:\Users\janop\OneDrive\Documents\Job\cover_letter_template.docx"
TEXT_PATH = r"C:\Users\janop\OneDrive\Documents\Job\cover_letter.txt"
OUTPUT_ROOT = r"C:\Users\janop\OneDrive\Documents\Job\ansøgninger"
SOFFICE = r"C:\Program Files\LibreOffice\program\soffice.exe"

TARGET_XPATH = ".//text:p[contains(normalize-space(string(.)), 'Jeg ser frem')]"


def _ascii_to_odt_nodes(text):
    ns = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
    loext = "urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0"

    lines = [line.rstrip() for line in text.strip().split("\n")]

    nodes = []
    current_list = None
    inserted_separator = False

    def make_p(style, marker=None, text_value=None):
        p = etree.Element(f"{{{ns}}}p")
        p.set(f"{{{ns}}}style-name", style)
        if marker:
            p.set(f"{{{loext}}}marker-style-name", marker)
        if text_value:
            p.text = text_value
        return p

    def start_list():
        nonlocal current_list, inserted_separator
        if nodes and not inserted_separator:
            nodes.append(make_p("P6", "T5"))
            inserted_separator = True
        current_list = etree.Element(f"{{{ns}}}list")
        current_list.set(f"{{{ns}}}style-name", "L1")
        nodes.append(current_list)
        return current_list

    def add_list_item(lst, line_text):
        item = etree.SubElement(lst, f"{{{ns}}}list-item")
        p = etree.SubElement(item, f"{{{ns}}}p")
        p.set(f"{{{ns}}}style-name", "P7")
        p.set(f"{{{loext}}}marker-style-name", "T5")
        span = etree.SubElement(p, f"{{{ns}}}span")
        span.set(f"{{{ns}}}style-name", "T2")
        span.text = line_text

    for line in lines:
        if line.startswith("- "):
            if current_list is None:
                current_list = start_list()
            add_list_item(current_list, line[2:])
        else:
            current_list = None
            if line.strip():
                nodes.append(make_p("P5", "T5", line))

    if nodes:
        nodes.append(make_p("P9", "T5"))

    return nodes


def _insert_text_into_odt(odt_path, ascii_text):
    if not os.path.exists(odt_path):
        raise FileNotFoundError(f"ODT file not found: {odt_path}")

    if not ascii_text.strip():
        return

    workdir = tempfile.mkdtemp(prefix="odt_work_")
    try:
        with zipfile.ZipFile(odt_path, "r") as z:
            z.extractall(workdir)

        content_path = os.path.join(workdir, "content.xml")

        parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False)
        tree = etree.parse(content_path, parser)
        root = tree.getroot()

        ns = {
            "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
            "loext": "urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0",
            "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
        }

        target_nodes = root.xpath(TARGET_XPATH, namespaces=ns)

        if target_nodes:
            target_node = target_nodes[0]
            parent = target_node.getparent()
            insert_index = parent.index(target_node)
        else:
            parent = root.find(".//office:body/office:text", namespaces=ns)
            if parent is None:
                parent = root.find(".//office:text", namespaces=ns)
            if parent is None:
                raise ValueError("Target paragraph not found in ODT.")
            insert_index = len(parent)

        new_nodes = _ascii_to_odt_nodes(ascii_text)

        for i, node in enumerate(new_nodes):
            parent.insert(insert_index + i, node)

        tree.write(content_path, encoding="UTF-8", xml_declaration=True, pretty_print=True)

        with zipfile.ZipFile(odt_path, "w", zipfile.ZIP_DEFLATED) as z:
            for folder, _, files in os.walk(workdir):
                for f in files:
                    full_path = os.path.join(folder, f)
                    rel_path = os.path.relpath(full_path, workdir)
                    z.write(full_path, rel_path)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _read_cover_letter_text():
    if not os.path.exists(TEXT_PATH):
        raise FileNotFoundError(f"cover_letter.txt not found: {TEXT_PATH}")

    with open(TEXT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def generate_application(firma, addresse, postnummer, stilling):
    """
    Creates a folder named after the company and generates:
    - cover_letter.docx
    - cover_letter.odt

    If the folder already exists, the ODT is updated with the text file.
    """

    safe_name = firma.strip().replace(" ", "_")
    folder = os.path.join(OUTPUT_ROOT, safe_name)

    os.makedirs(folder, exist_ok=True)

    # Prepare template data
    data = {
        "firma": {
            "navn": firma,
            "addresse": addresse,
            "postnummer": postnummer,
            "stilling": stilling
        }
    }

    docx_path = os.path.join(folder, "cover_letter.docx")
    odt_path = os.path.join(folder, "cover_letter.odt")

    if not os.path.exists(odt_path):
        doc = DocxTemplate(TEMPLATE_PATH)
        doc.render(data)
        doc.save(docx_path)

        subprocess.run(
            [
                SOFFICE,
                "--headless",
                "--convert-to",
                "odt",
                "--outdir",
                folder,
                docx_path,
            ],
            check=True,
        )

    ascii_text = _read_cover_letter_text()
    _insert_text_into_odt(odt_path, ascii_text)

    return folder
