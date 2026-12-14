# -*- coding: utf-8 -*-
"""
محرك توليد وثائق PDF وWord (DOCX) المتطابقة بصرياً بنسبة 100%
وفق الهوية البصرية المرجعية للمجلس الأعلى للسلطة القضائية.
"""
import os
import re
import html as html_lib
from io import BytesIO
from PIL import Image
import weasyprint
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from pypdf import PdfReader, PdfWriter
import docx
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from docx.opc import constants as opc_constants

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_INTER = os.path.join(BASE_DIR, "assets")
TEMP_DIR = os.path.join(BASE_DIR, "workdir")
OUT_DIR = os.path.join(BASE_DIR, "outputs")
IMG_DIR = os.path.join(TEMP_DIR, "images")

W_NS = nsdecls("w")
PRIMARY = "163A4A"
TEAL = "1B6B82"
GOLD = "A8823C"
FRAME = "7EB2D6"
SURFACE = "F2F8FA"
GOLD_SURFACE = "FAF6EE"
BORDER = "CFE0EA"
GOLD_BORDER = "D9CBA8"
TEXT = "1A202C"
MUTED = "4A5568"
NAVY_BADGE = "233A54"
FONT_HEAD = "Noto Kufi Arabic"
FONT_BODY = "Noto Naskh Arabic"
LATIN_FONT = "Arial"
CONTENT_W = 6.93
DATE_BADGE = "بتاريخ اليوم"
ATTRIBUTION = "إعداد: خلية الرصد والمواكبة الإعلامية — شعبة التواصل"
DOC1_SECTIONS = []
DOC2_VIDEOS = []

# ==============================================================================
# SHARED HELPERS (HTML / PDF / DOCX)
# ==============================================================================
def wrap_latin_nums_html(text):
    escaped = html_lib.escape(text, quote=False)
    return re.sub(
        r"([A-Za-z0-9]+(?:[.,:%/_-][A-Za-z0-9]+)*)",
        lambda m: f'<span class="num">{m.group(1)}</span>' if re.search(r"[0-9]", m.group(1)) else m.group(1),
        escaped,
    )


def apply_blue_frame_and_save(raw_pdf, final_pdf, prev_dir):
    def make_frame_overlay(width_pt, height_pt):
        buf = BytesIO()
        c = canvas.Canvas(buf, pagesize=(width_pt, height_pt))
        c.setStrokeColorRGB(0x7E / 255.0, 0xB2 / 255.0, 0xD6 / 255.0)
        m1 = 6.5 * mm
        m2 = 8.2 * mm
        c.setLineWidth(1.0)
        c.rect(m1, m1, width_pt - 2 * m1, height_pt - 2 * m1)
        c.setLineWidth(0.55)
        c.rect(m2, m2, width_pt - 2 * m2, height_pt - 2 * m2)
        c.showPage()
        c.save()
        buf.seek(0)
        return PdfReader(buf).pages[0]

    writer = PdfWriter(clone_from=raw_pdf)
    for i, page in enumerate(writer.pages):
        if i > 0:
            overlay = make_frame_overlay(float(page.mediabox.width), float(page.mediabox.height))
            page.merge_page(overlay)

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(final_pdf, "wb") as f:
        writer.write(f)
    print(f"Saved PDF: {os.path.abspath(final_pdf)} ({len(writer.pages)} pages)")

    return final_pdf


def render_docx_previews(docx_path, prev_dir):
    return docx_path

def common_css():
    return """
    :root {
      --primary: #163a4a;
      --teal:    #1b6b82;
      --gold:    #a8823c;
      --frame:   #7eb2d6;
      --beige:   #eee8dc;
      --surface: #f2f8fa;
      --gold-bg: #faf6ee;
      --border:  #cfe0ea;
      --text:    #1a202c;
      --muted:   #4a5568;
      --bg:      #ffffff;
    }
    @page {
      size: A4;
      margin: 14mm 15mm 19mm 15mm;
      background: var(--bg);
      @bottom-center {
        content: counter(page);
        font-family: 'Liberation Sans', 'Noto Sans', Arial, sans-serif;
        font-size: 10pt;
        font-weight: 700;
        color: var(--primary);
      }
    }
    @page cover {
      size: A4;
      margin: 0;
      background: var(--beige);
      @bottom-center { content: none; }
    }
    *, *::before, *::after { box-sizing: border-box; }
    html, body { margin: 0; padding: 0; background: transparent; }
    body {
      font-family: 'Noto Naskh Arabic', 'Noto Sans Arabic', serif;
      font-size: 14pt;
      line-height: 1.48;
      color: var(--text);
    }
    .cover-page {
      page: cover;
      width: 210mm;
      height: 297mm;
      background-color: var(--beige);
      background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='80' height='80' viewBox='0 0 80 80'%3E%3Cg fill='none' stroke='%23dcd2bf' stroke-width='1.2' opacity='0.55'%3E%3Cpath d='M40 0 L52 28 L80 40 L52 52 L40 80 L28 52 L0 40 L28 28 Z'/%3E%3Ccircle cx='40' cy='40' r='10'/%3E%3C/g%3E%3C/svg%3E");
      display: flex;
      flex-direction: column;
      justify-content: flex-start;
      align-items: center;
      overflow: hidden;
      break-after: page;
      page-break-after: page;
    }
    .cover-header-wrap { width: 100%; padding: 10mm 12mm 4mm 12mm; }
    .cover-header-wrap img { width: 100%; height: auto; display: block; }
    .cover-gold-rule {
      width: 72%;
      height: 2px;
      background: linear-gradient(90deg, transparent, var(--gold), transparent);
      margin: 4mm auto 22mm auto;
    }
    .cover-title-block { width: 100%; text-align: center; padding: 0 10mm; }
    .cover-title {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 24pt;
      font-weight: 700;
      line-height: 1.48;
      color: var(--primary);
      margin: 0 0 22px 0;
    }
    .cover-date-badge {
      display: inline-block;
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 12pt;
      font-weight: 700;
      color: #ffffff;
      background: var(--primary);
      padding: 8px 28px;
      border-radius: 4px;
      border: 1px solid var(--gold);
      margin-bottom: 14px;
    }
    .cover-meta-line {
      font-family: 'Noto Naskh Arabic', serif;
      font-size: 12pt;
      color: var(--muted);
      margin: 6px 0 0 0;
      text-align: center;
    }
    .cover-building-wrap { margin-top: auto; width: 100%; }
    .cover-building-wrap img { width: 100%; height: auto; display: block; }

    .sec-block { margin-bottom: 14px; }
    .sec-block.page-start { break-before: page; page-break-before: always; }
    .sec-heading {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 20pt;
      font-weight: 700;
      color: var(--primary);
      background: var(--surface);
      border-right: 4.5px solid var(--primary);
      border-bottom: 1px solid var(--border);
      padding: 6px 12px;
      margin: 0 0 10px 0;
      line-height: 1.35;
      break-after: avoid;
      page-break-after: avoid;
    }
    .sub-heading {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 16pt;
      font-weight: 700;
      color: var(--primary);
      border-right: 4px solid var(--teal);
      background: var(--surface);
      padding: 5px 10px;
      margin: 12px 0 8px 0;
      line-height: 1.35;
      break-after: avoid;
      page-break-after: avoid;
    }
    .dossier-card {
      border: 1px solid var(--border);
      border-right: 4.5px solid var(--teal);
      border-radius: 4px;
      background: #ffffff;
      padding: 8px 13px 10px 13px;
      margin-bottom: 10px;
    }
    .dossier-card.priority {
      border-color: #d9cba8;
      border-right-color: var(--gold);
      background: var(--gold-bg);
    }
    .badge-row { text-align: center; margin-bottom: 6px; }
    .outlet-badge {
      display: inline-block;
      background: #233a54;
      color: #ffffff;
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 10pt;
      font-weight: 700;
      padding: 4px 16px;
      border-radius: 3px;
      border-bottom: 2px solid var(--gold);
    }
    .card-title {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 14.5pt;
      font-weight: 700;
      color: var(--primary);
      margin: 4px 0 6px 0;
      line-height: 1.42;
      text-align: right;
    }
    .card-meta {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 9.5pt;
      color: var(--muted);
      margin-bottom: 8px;
      line-height: 1.45;
    }
    .card-meta a { color: var(--teal); text-decoration: underline; }
    .photo-wrap { text-align: center; margin: 6px 0 9px 0; }
    .src-photo {
      max-width: 72%;
      max-height: 40mm;
      border-radius: 4px;
      border: 1px solid var(--border);
      display: inline-block;
      object-fit: cover;
    }
    .card-body {
      margin: 0 0 8px 0;
      text-align: justify;
      font-size: 14pt;
      line-height: 1.48;
    }
    .card-body:last-child { margin-bottom: 0; }

    /* YouTube Analytical Specific */
    .id-bar {
      background: #233a54;
      color: #ffffff;
      border-bottom: 3px solid var(--gold);
      border-radius: 4px;
      padding: 8px 14px;
      margin-bottom: 10px;
      text-align: center;
    }
    .id-bar-channel {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 15pt;
      font-weight: 700;
      color: #ffffff;
      margin: 0 0 3px 0;
    }
    .id-bar-scope {
      font-family: 'Noto Naskh Arabic', serif;
      font-size: 11.5pt;
      color: #e6dcc8;
      margin: 0;
    }
    .yt-header-box {
      border: 1px solid var(--border);
      border-right: 4.5px solid var(--primary);
      border-radius: 4px;
      padding: 10px 14px;
      background: #ffffff;
      margin-bottom: 10px;
    }
    .yt-title {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 15.5pt;
      font-weight: 700;
      color: var(--primary);
      margin: 0 0 6px 0;
      line-height: 1.4;
      text-align: center;
    }
    .yt-thumb {
      max-width: 78%;
      max-height: 56mm;
      border-radius: 4px;
      border: 1px solid var(--border);
      display: inline-block;
    }
    .frame-box {
      border: 1px solid var(--border);
      border-right: 4.5px solid var(--teal);
      border-radius: 4px;
      background: var(--surface);
      padding: 8px 12px;
      margin-bottom: 8px;
      break-inside: avoid;
    }
    .frame-box.gold {
      border-color: #d9cba8;
      border-right-color: var(--gold);
      background: var(--gold-bg);
    }
    .frame-title {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 12.5pt;
      font-weight: 700;
      color: var(--primary);
      margin: 0 0 4px 0;
    }
    .frame-text {
      margin: 0;
      text-align: justify;
      font-size: 14pt;
      line-height: 1.5;
    }
    .detail-block {
      margin-bottom: 10px;
      break-inside: avoid;
    }
    .detail-heading {
      font-family: 'Noto Kufi Arabic', sans-serif;
      font-size: 14.5pt;
      font-weight: 700;
      color: var(--teal);
      margin: 0 0 4px 0;
    }
    .num {
      direction: ltr;
      unicode-bidi: isolate;
      display: inline-block;
      font-family: 'Liberation Sans', 'Noto Sans', Arial, sans-serif;
    }
    """


# ==============================================================================
# DOCX HELPER PRIMITIVES (100% PARITY)
# ==============================================================================
def set_bidi(p):
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:bidi {W_NS}/>'))


def set_run_font(r, font_name, size_pt, bold=False, color=None, rtl=True, underline=False):
    rPr = r._r.get_or_add_rPr()
    rPr.append(parse_xml(
        f'<w:rFonts {W_NS} w:ascii="{font_name}" w:hAnsi="{font_name}" '
        f'w:cs="{font_name}" w:eastAsia="{font_name}"/>'
    ))
    sz = int(round(size_pt * 2))
    rPr.append(parse_xml(f'<w:sz {W_NS} w:val="{sz}"/>'))
    rPr.append(parse_xml(f'<w:szCs {W_NS} w:val="{sz}"/>'))
    if bold:
        rPr.append(parse_xml(f'<w:b {W_NS}/>'))
        rPr.append(parse_xml(f'<w:bCs {W_NS}/>'))
    if color:
        rPr.append(parse_xml(f'<w:color {W_NS} w:val="{color}"/>'))
    if underline:
        rPr.append(parse_xml(f'<w:u {W_NS} w:val="single"/>'))
    if rtl:
        rPr.append(parse_xml(f'<w:rtl {W_NS}/>'))


def add_mixed_runs(p, text, size_pt=14.0, bold=False, color=TEXT, font_name=FONT_BODY, underline=False):
    parts = re.split(r"([A-Za-z0-9]+(?:[.,:%/_-][A-Za-z0-9]+)*)", text)
    for part in parts:
        if not part:
            continue
        is_latin_num = bool(re.search(r"[0-9]", part) and re.fullmatch(r"[A-Za-z0-9.,:%/_-]+", part))
        r = p.add_run(part)
        if is_latin_num:
            set_run_font(r, LATIN_FONT, size_pt - 0.5, bold=bold, color=color, rtl=False, underline=underline)
        else:
            set_run_font(r, font_name, size_pt, bold=bold, color=color, rtl=True, underline=underline)


def add_hyperlink(p, text, url, size_pt=9.5, font_name=FONT_HEAD):
    part = p.part
    r_id = part.relate_to(url, opc_constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rPr.append(parse_xml(
        f'<w:rFonts {W_NS} w:ascii="{font_name}" w:hAnsi="{font_name}" w:cs="{font_name}"/>'
    ))
    sz = int(round(size_pt * 2))
    rPr.append(parse_xml(f'<w:sz {W_NS} w:val="{sz}"/>'))
    rPr.append(parse_xml(f'<w:szCs {W_NS} w:val="{sz}"/>'))
    rPr.append(parse_xml(f'<w:color {W_NS} w:val="{TEAL}"/>'))
    rPr.append(parse_xml(f'<w:u {W_NS} w:val="single"/>'))
    rPr.append(parse_xml(f'<w:rtl {W_NS}/>'))
    new_run.append(rPr)
    t_el = OxmlElement("w:t")
    t_el.text = text
    new_run.append(t_el)
    hl.append(new_run)
    p._p.append(hl)


def add_rtl_para(container, text, size_pt=14.0, bold=False, color=TEXT, font_name=FONT_BODY,
                 align=None, space_before=0, space_after=4, line_spacing=1.18, keep_with_next=False):
    p = container.add_paragraph()
    set_bidi(p)
    if align is not None:
        p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if keep_with_next:
        p.paragraph_format.keep_with_next = True
    add_mixed_runs(p, text, size_pt=size_pt, bold=bold, color=color, font_name=font_name)
    return p


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {W_NS} w:val="clear" w:color="auto" w:fill="{fill_hex}"/>'))


def set_cell_width(cell, inches_w):
    tcPr = cell._tc.get_or_add_tcPr()
    for old in tcPr.findall(qn("w:tcW")):
        tcPr.remove(old)
    tcPr.append(parse_xml(f'<w:tcW {W_NS} w:w="{int(round(inches_w * 1440))}" w:type="dxa"/>'))


def add_tiny_spacer(doc, pt_after=3):
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(pt_after)
    sp.paragraph_format.line_spacing = 1.0
    sp.add_run().font.size = Pt(2)


def add_guard_para(cell):
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.add_run().font.size = Pt(1)
    return p


def add_navy_badge(cell, label):
    badge_w = min(6.2, max(4.2, len(label) * 0.095))
    btbl = cell.add_table(rows=1, cols=1)
    btbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    btPr = btbl._tbl.tblPr
    btPr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
    btPr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(badge_w * 1440))}" w:type="dxa"/>'))
    btPr.append(parse_xml(
        f'<w:tblBorders {W_NS}>'
        f'<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
        f'<w:bottom w:val="single" w:sz="16" w:color="{GOLD}"/>'
        f'</w:tblBorders>'
    ))
    btPr.append(parse_xml(
        f'<w:tblCellMar {W_NS}>'
        f'<w:top w:w="45" w:type="dxa"/><w:bottom w:w="50" w:type="dxa"/>'
        f'<w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))
    bc = btbl.rows[0].cells[0]
    set_cell_width(bc, badge_w)
    set_cell_shading(bc, NAVY_BADGE)
    bp = bc.paragraphs[0]
    set_bidi(bp)
    bp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    bp.paragraph_format.space_before = Pt(0)
    bp.paragraph_format.space_after = Pt(0)
    add_mixed_runs(bp, label, size_pt=10.0, bold=True, color="FFFFFF", font_name=FONT_HEAD)


def add_bg_image_behind_page(paragraph, img_path, width_in=8.27, height_in=11.69):
    run = paragraph.add_run()
    inline_shape = run.add_picture(img_path, width=Inches(width_in), height=Inches(height_in))
    inline = inline_shape._inline
    cx = int(round(width_in * 914400))
    cy = int(round(height_in * 914400))
    blip_elem = inline.find(".//" + qn("a:blip"))
    rId = blip_elem.get(qn("r:embed"))
    anchor_xml = (
        f'<wp:anchor xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        f'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
        f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        f'distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="0" '
        f'behindDoc="1" locked="1" layoutInCell="1" allowOverlap="1">'
        f'<wp:simplePos x="0" y="0"/>'
        f'<wp:positionH relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="page"><wp:posOffset>0</wp:posOffset></wp:positionV>'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:wrapNone/>'
        f'<wp:docPr id="9001" name="CoverZelligeBg"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        f'<pic:pic>'
        f'<pic:nvPicPr><pic:cNvPr id="9002" name="cover_zellige_bg.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rId}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic></a:graphicData></a:graphic></wp:anchor>'
    )
    drawing = inline.getparent()
    drawing.remove(inline)
    drawing.append(parse_xml(anchor_xml))


def add_fitted_image(container, img_path, max_w_in=4.5, max_h_in=1.85, space_before=3, space_after=4):
    if not img_path or not os.path.exists(img_path):
        return
    with Image.open(img_path) as im:
        w, h = im.size
    aspect = w / float(h)
    target_w = max_w_in
    target_h = target_w / aspect
    if target_h > max_h_in:
        target_h = max_h_in
        target_w = target_h * aspect
    p_img = container.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(space_before)
    p_img.paragraph_format.space_after = Pt(space_after)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(target_w))


def init_cspj_docx(cover_title):
    doc = docx.Document()
    sec1 = doc.sections[0]
    sec1.page_width = Inches(8.27)
    sec1.page_height = Inches(11.69)
    sec1.top_margin = Inches(0.38)
    sec1.bottom_margin = Inches(0.0)
    sec1.left_margin = Inches(0.0)
    sec1.right_margin = Inches(0.0)
    sec1.different_first_page_header_footer = True

    p_hdr = doc.add_paragraph()
    p_hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_hdr.paragraph_format.space_before = Pt(0)
    p_hdr.paragraph_format.space_after = Pt(8)
    add_bg_image_behind_page(p_hdr, os.path.join(BASE_INTER, "cover_zellige_bg.png"), 8.27, 11.69)
    p_hdr.add_run().add_picture(os.path.join(BASE_INTER, "cspj_header.png"), width=Inches(7.35))

    tbl_rule = doc.add_table(rows=1, cols=1)
    tbl_rule.alignment = WD_TABLE_ALIGNMENT.CENTER
    tr_pr = tbl_rule._tbl.tblPr
    tr_pr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
    tr_pr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(5.95 * 1440))}" w:type="dxa"/>'))
    tr_pr.append(parse_xml(
        f'<w:tblBorders {W_NS}>'
        f'<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
        f'<w:bottom w:val="single" w:sz="12" w:color="{GOLD}"/>'
        f'</w:tblBorders>'
    ))
    c_rule = tbl_rule.rows[0].cells[0]
    set_cell_width(c_rule, 5.95)
    c_rule.paragraphs[0].paragraph_format.space_before = Pt(0)
    c_rule.paragraphs[0].paragraph_format.space_after = Pt(0)
    c_rule.paragraphs[0].add_run().font.size = Pt(2)

    add_rtl_para(doc, cover_title,
                 size_pt=24.0, bold=True, color=PRIMARY, font_name=FONT_HEAD,
                 align=WD_ALIGN_PARAGRAPH.CENTER, space_before=52, space_after=22, line_spacing=1.25)

    tbl_date = doc.add_table(rows=1, cols=1)
    tbl_date.alignment = WD_TABLE_ALIGNMENT.CENTER
    td_pr = tbl_date._tbl.tblPr
    td_pr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
    td_pr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(2.75 * 1440))}" w:type="dxa"/>'))
    td_pr.append(parse_xml(
        f'<w:tblBorders {W_NS}>'
        f'<w:top w:val="single" w:sz="8" w:color="{GOLD}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:color="{GOLD}"/>'
        f'<w:left w:val="single" w:sz="8" w:color="{GOLD}"/>'
        f'<w:right w:val="single" w:sz="8" w:color="{GOLD}"/>'
        f'</w:tblBorders>'
    ))
    td_pr.append(parse_xml(
        f'<w:tblCellMar {W_NS}>'
        f'<w:top w:w="95" w:type="dxa"/><w:bottom w:w="95" w:type="dxa"/>'
        f'<w:left w:w="160" w:type="dxa"/><w:right w:w="160" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))
    c_dt = tbl_date.rows[0].cells[0]
    set_cell_width(c_dt, 2.75)
    set_cell_shading(c_dt, PRIMARY)
    p_dt = c_dt.paragraphs[0]
    set_bidi(p_dt)
    p_dt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dt.paragraph_format.space_before = Pt(0)
    p_dt.paragraph_format.space_after = Pt(0)
    add_mixed_runs(p_dt, DATE_BADGE, size_pt=12.0, bold=True, color="FFFFFF", font_name=FONT_HEAD)

    add_rtl_para(doc, ATTRIBUTION,
                 size_pt=12.0, bold=False, color=MUTED, font_name=FONT_BODY,
                 align=WD_ALIGN_PARAGRAPH.CENTER, space_before=16, space_after=48)

    p_bldg = doc.add_paragraph()
    p_bldg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_bldg.paragraph_format.space_before = Pt(18)
    p_bldg.paragraph_format.space_after = Pt(0)
    p_bldg.add_run().add_picture(os.path.join(BASE_INTER, "cspj_building.png"), width=Inches(8.27))

    # Section 2: Interior pages with double #7EB2D6 border
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    sec2.page_width = Inches(8.27)
    sec2.page_height = Inches(11.69)
    sec2.top_margin = Inches(0.56)
    sec2.bottom_margin = Inches(0.66)
    sec2.left_margin = Inches(0.62)
    sec2.right_margin = Inches(0.62)
    sec2.header_distance = Inches(0.25)
    sec2.footer_distance = Inches(0.32)
    sec2.different_first_page_header_footer = False
    sec2.header.is_linked_to_previous = False
    sec2.footer.is_linked_to_previous = False

    sectPr2 = sec2._sectPr
    sectPr2.append(parse_xml(
        f'<w:pgBorders {W_NS} w:offsetFrom="page" w:display="allPages">'
        f'<w:top w:val="double" w:sz="8" w:space="18" w:color="{FRAME}"/>'
        f'<w:bottom w:val="double" w:sz="8" w:space="18" w:color="{FRAME}"/>'
        f'<w:left w:val="double" w:sz="8" w:space="18" w:color="{FRAME}"/>'
        f'<w:right w:val="double" w:sz="8" w:space="18" w:color="{FRAME}"/>'
        f'</w:pgBorders>'
    ))

    fp = sec2.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    fp._p.append(parse_xml(
        f'<w:fldSimple {W_NS} w:instr="PAGE"><w:r><w:rPr>'
        f'<w:rFonts w:ascii="{LATIN_FONT}" w:hAnsi="{LATIN_FONT}" w:cs="{LATIN_FONT}"/>'
        f'<w:color w:val="{PRIMARY}"/><w:sz w:val="20"/><w:b/>'
        f'</w:rPr></w:r></w:fldSimple>'
    ))
    return doc


def add_section_heading_docx(doc, title, size_pt=20.0, accent=PRIMARY):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
    tblPr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(CONTENT_W * 1440))}" w:type="dxa"/>'))
    tblPr.append(parse_xml(
        f'<w:tblBorders {W_NS}>'
        f'<w:top w:val="single" w:sz="2" w:color="{SURFACE}"/>'
        f'<w:left w:val="single" w:sz="2" w:color="{SURFACE}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:color="{BORDER}"/>'
        f'<w:right w:val="single" w:sz="26" w:color="{accent}"/>'
        f'</w:tblBorders>'
    ))
    tblPr.append(parse_xml(
        f'<w:tblCellMar {W_NS}>'
        f'<w:top w:w="45" w:type="dxa"/><w:bottom w:w="65" w:type="dxa"/>'
        f'<w:left w:w="100" w:type="dxa"/><w:right w:w="130" w:type="dxa"/>'
        f'</w:tblCellMar>'
    ))
    tbl.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {W_NS}/>'))
    c = tbl.rows[0].cells[0]
    set_cell_width(c, CONTENT_W)
    set_cell_shading(c, SURFACE)
    add_guard_para(c)
    p = c.add_paragraph()
    set_bidi(p)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.keep_with_next = True
    add_mixed_runs(p, title, size_pt=size_pt, bold=True, color=PRIMARY, font_name=FONT_HEAD)
    add_tiny_spacer(doc, pt_after=4)


# ==============================================================================
# BUILD DOCUMENT 1 — النشرة الدورية للرصد والمواكبة الإعلامية
# ==============================================================================
def build_doc1():
    title = "النشرة الدورية للرصد والمواكبة الإعلامية"
    html_out = os.path.join(TEMP_DIR, "last_doc1.html")
    raw_pdf = os.path.abspath(os.path.join(TEMP_DIR, "raw_doc1.pdf"))
    pdf_out = os.path.join(OUT_DIR, f"CSPJ_Media_Monitoring_{_DATE_SLUG}_Daily.pdf")
    docx_out = os.path.join(OUT_DIR, f"CSPJ_Media_Monitoring_{_DATE_SLUG}_Daily.docx")

    # 1) HTML -> PDF
    secs_html = []
    for idx, sec in enumerate(DOC1_SECTIONS):
        cards_h = []
        for card in sec["cards"]:
            links_h = " &nbsp;•&nbsp; ".join(
                f'<a href="{html_lib.escape(u)}">{wrap_latin_nums_html(l)}</a>' for l, u in card["links"]
            )
            img_path = os.path.abspath(os.path.join(IMG_DIR, card["image"])) if card.get("image") else ""
            img_h = (
                f'<div class="photo-wrap"><img class="src-photo" src="file://{img_path}" alt="صورة من المصدر"></div>'
                if img_path and os.path.isfile(img_path) else ""
            )
            paras_h = "".join(f'<p class="card-body">{wrap_latin_nums_html(p)}</p>' for p in card["paragraphs"])
            cls = "dossier-card priority" if card["priority"] else "dossier-card"
            cards_h.append(f"""
            <div class="{cls}">
              <div class="badge-row"><span class="outlet-badge">{wrap_latin_nums_html(card['badge'])}</span></div>
              <h3 class="card-title">{wrap_latin_nums_html(card['title'])}</h3>
              <div class="card-meta">{wrap_latin_nums_html(card['meta'])} &nbsp;|&nbsp; {links_h}</div>
              {img_h}
              {paras_h}
            </div>
            """)
        sec_cls = "sec-block page-start" if idx > 0 else "sec-block"
        secs_html.append(f"""
        <section class="{sec_cls}">
          <h2 class="sec-heading">{wrap_latin_nums_html(sec['heading'])}</h2>
          {''.join(cards_h)}
        </section>
        """)

    html_doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <title>{title}</title>
  <style>{common_css()}</style>
</head>
<body>
  <div class="cover-page">
    <div class="cover-header-wrap"><img src="cspj_header.png" alt="المجلس الأعلى للسلطة القضائية"></div>
    <div class="cover-gold-rule"></div>
    <div class="cover-title-block">
      <h1 class="cover-title">{title}</h1>
      <div class="cover-date-badge">{wrap_latin_nums_html(DATE_BADGE)}</div>
      <p class="cover-meta-line">{ATTRIBUTION}</p>
    </div>
    <div class="cover-building-wrap"><img src="cspj_building.png" alt="مقر المجلس الأعلى للسلطة القضائية"></div>
  </div>
  <main>{''.join(secs_html)}</main>
</body>
</html>
"""
    with open(html_out, "w", encoding="utf-8") as f:
        f.write(html_doc)
    weasyprint.HTML(filename=os.path.abspath(html_out), base_url=os.path.abspath(BASE_INTER)).write_pdf(raw_pdf)
    apply_blue_frame_and_save(raw_pdf, pdf_out, os.path.join(BASE_INTER, "daily_doc1_pdf_previews"))

    # 2) DOCX
    doc = init_cspj_docx(title)
    for idx, sec in enumerate(DOC1_SECTIONS):
        if idx > 0:
            doc.add_page_break()
        add_section_heading_docx(doc, sec["heading"], size_pt=20.0)
        for cidx, card in enumerate(sec["cards"]):
            tbl = doc.add_table(rows=1, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tblPr = tbl._tbl.tblPr
            tblPr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
            tblPr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(CONTENT_W * 1440))}" w:type="dxa"/>'))
            accent = GOLD if card["priority"] else TEAL
            bdr = GOLD_BORDER if card["priority"] else BORDER
            bg = GOLD_SURFACE if card["priority"] else "FFFFFF"
            tblPr.append(parse_xml(
                f'<w:tblBorders {W_NS}>'
                f'<w:top w:val="single" w:sz="6" w:color="{bdr}"/>'
                f'<w:bottom w:val="single" w:sz="6" w:color="{bdr}"/>'
                f'<w:left w:val="single" w:sz="6" w:color="{bdr}"/>'
                f'<w:right w:val="single" w:sz="26" w:color="{accent}"/>'
                f'</w:tblBorders>'
            ))
            tblPr.append(parse_xml(
                f'<w:tblCellMar {W_NS}>'
                f'<w:top w:w="70" w:type="dxa"/><w:bottom w:w="75" w:type="dxa"/>'
                f'<w:left w:w="125" w:type="dxa"/><w:right w:w="130" w:type="dxa"/>'
                f'</w:tblCellMar>'
            ))
            c = tbl.rows[0].cells[0]
            set_cell_width(c, CONTENT_W)
            set_cell_shading(c, bg)
            add_guard_para(c)
            add_navy_badge(c, card["badge"])

            add_rtl_para(c, card["title"], size_pt=14.5, bold=True, color=PRIMARY, font_name=FONT_HEAD,
                         align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=4, space_after=4, line_spacing=1.18)

            pm = c.add_paragraph()
            set_bidi(pm)
            pm.paragraph_format.space_before = Pt(0)
            pm.paragraph_format.space_after = Pt(5)
            pm.paragraph_format.line_spacing = 1.12
            add_mixed_runs(pm, card["meta"] + "  |  ", size_pt=9.5, color=MUTED, font_name=FONT_HEAD)
            for li, (lbl, url) in enumerate(card["links"]):
                if li > 0:
                    add_mixed_runs(pm, " • ", size_pt=9.5, color=MUTED, font_name=FONT_HEAD)
                add_hyperlink(pm, lbl, url, size_pt=9.5, font_name=FONT_HEAD)

            if card.get("image") and os.path.exists(os.path.join(IMG_DIR, card["image"])):
                add_fitted_image(c, os.path.join(IMG_DIR, card["image"]), max_w_in=4.5, max_h_in=1.55, space_before=2, space_after=5)

            for pi, ptxt in enumerate(card["paragraphs"]):
                pb = c.add_paragraph()
                set_bidi(pb)
                pb.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                pb.paragraph_format.space_before = Pt(3 if pi == 0 else 5)
                pb.paragraph_format.space_after = Pt(0)
                pb.paragraph_format.line_spacing = 1.12
                add_mixed_runs(pb, ptxt, size_pt=14.0, color=TEXT, font_name=FONT_BODY)

            if cidx < len(sec["cards"]) - 1:
                add_tiny_spacer(doc, pt_after=6)

    os.makedirs(OUT_DIR, exist_ok=True)
    doc.save(docx_out)
    print(f"Saved DOCX: {os.path.abspath(docx_out)}")
    render_docx_previews(docx_out, os.path.join(BASE_INTER, "daily_doc1_docx_previews"))


# ==============================================================================
# BUILD DOCUMENT 2 — المواكبة الإعلامية لقنوات يوتيوب
# ==============================================================================
def build_doc2():
    title = "المواكبة الإعلامية لقنوات يوتيوب"
    html_out = os.path.join(TEMP_DIR, "last_doc2.html")
    raw_pdf = os.path.abspath(os.path.join(TEMP_DIR, "raw_doc2.pdf"))
    pdf_out = os.path.join(OUT_DIR, f"CSPJ_YouTube_Monitoring_{_DATE_SLUG}_Daily.pdf")
    docx_out = os.path.join(OUT_DIR, f"CSPJ_YouTube_Monitoring_{_DATE_SLUG}_Daily.docx")

    # 1) HTML -> PDF
    vids_html = []
    for idx, v in enumerate(DOC2_VIDEOS):
        frames_h = []
        for tone, ftitle, ftext in v["frames"]:
            fcls = "frame-box gold" if tone == "gold" else "frame-box"
            frames_h.append(f"""
            <div class="{fcls}">
              <div class="frame-title">{wrap_latin_nums_html(ftitle)}</div>
              <p class="frame-text">{wrap_latin_nums_html(ftext)}</p>
            </div>
            """)
        details_h = []
        for dtitle, dtext in v["sections"]:
            details_h.append(f"""
            <div class="detail-block">
              <div class="detail-heading">{wrap_latin_nums_html(dtitle)}</div>
              <p class="card-body">{wrap_latin_nums_html(dtext)}</p>
            </div>
            """)
        thumb_path = os.path.abspath(os.path.join(IMG_DIR, v["thumbnail"])) if v.get("thumbnail") else ""
        thumb_h = (
            f'<div class="photo-wrap"><img class="yt-thumb" src="file://{thumb_path}" alt="الصورة المصغرة للحلقة"></div>'
            if thumb_path and os.path.isfile(thumb_path) else ""
        )
        sec_cls = "sec-block page-start" if idx > 0 else "sec-block"
        vids_html.append(f"""
        <section class="{sec_cls}">
          <div class="id-bar">
            <div class="id-bar-channel">المتدخل / القناة: {wrap_latin_nums_html(v['channel_name'])}</div>
            <div class="id-bar-scope">نطاق المعالجة: {wrap_latin_nums_html(v['scope'])}</div>
          </div>
          <div class="yt-header-box">
            <h2 class="yt-title">{wrap_latin_nums_html(v['title'])}</h2>
            <div class="card-meta" style="text-align:center;">
              {wrap_latin_nums_html(v['meta'])} &nbsp;|&nbsp;
              <a href="{html_lib.escape(v['url'])}">رابط الحلقة الأصلي على يوتيوب</a>
            </div>
            {thumb_h}
          </div>

          <h2 class="sec-heading">الملخص العام والشامل</h2>
          <p class="card-body">{wrap_latin_nums_html(v['summary'])}</p>

          <h2 class="sec-heading" style="margin-top:12px;">أطر تلخيصية لأبرز مضامين الحلقة</h2>
          {''.join(frames_h)}

          <h2 class="sec-heading" style="margin-top:12px;">التفصيل المحوري لمضامين الحلقة</h2>
          {''.join(details_h)}
        </section>
        """)

    html_doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <title>{title}</title>
  <style>{common_css()}</style>
</head>
<body>
  <div class="cover-page">
    <div class="cover-header-wrap"><img src="cspj_header.png" alt="المجلس الأعلى للسلطة القضائية"></div>
    <div class="cover-gold-rule"></div>
    <div class="cover-title-block">
      <h1 class="cover-title">{title}</h1>
      <div class="cover-date-badge">{wrap_latin_nums_html(DATE_BADGE)}</div>
      <p class="cover-meta-line">{ATTRIBUTION}</p>
    </div>
    <div class="cover-building-wrap"><img src="cspj_building.png" alt="مقر المجلس الأعلى للسلطة القضائية"></div>
  </div>
  <main>{''.join(vids_html)}</main>
</body>
</html>
"""
    with open(html_out, "w", encoding="utf-8") as f:
        f.write(html_doc)
    weasyprint.HTML(filename=os.path.abspath(html_out), base_url=os.path.abspath(BASE_INTER)).write_pdf(raw_pdf)
    apply_blue_frame_and_save(raw_pdf, pdf_out, os.path.join(BASE_INTER, "daily_doc2_pdf_previews"))

    # 2) DOCX
    doc = init_cspj_docx(title)
    for idx, v in enumerate(DOC2_VIDEOS):
        if idx > 0:
            doc.add_page_break()

        # Identification Bar
        id_tbl = doc.add_table(rows=1, cols=1)
        id_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        idPr = id_tbl._tbl.tblPr
        idPr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
        idPr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(CONTENT_W * 1440))}" w:type="dxa"/>'))
        idPr.append(parse_xml(
            f'<w:tblBorders {W_NS}>'
            f'<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
            f'<w:bottom w:val="single" w:sz="20" w:color="{GOLD}"/>'
            f'</w:tblBorders>'
        ))
        idPr.append(parse_xml(
            f'<w:tblCellMar {W_NS}>'
            f'<w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/>'
            f'<w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/>'
            f'</w:tblCellMar>'
        ))
        id_c = id_tbl.rows[0].cells[0]
        set_cell_width(id_c, CONTENT_W)
        set_cell_shading(id_c, NAVY_BADGE)
        p1 = id_c.paragraphs[0]
        set_bidi(p1)
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p1.paragraph_format.space_before = Pt(0)
        p1.paragraph_format.space_after = Pt(2)
        add_mixed_runs(p1, f"المتدخل / القناة: {v['channel_name']}", size_pt=15.0, bold=True, color="FFFFFF", font_name=FONT_HEAD)
        add_rtl_para(id_c, f"نطاق المعالجة: {v['scope']}", size_pt=11.5, color="E6DCC8", font_name=FONT_BODY,
                     align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=0, line_spacing=1.1)
        add_tiny_spacer(doc, pt_after=5)

        # Video Header Box (Title + Link + Thumbnail)
        vtbl = doc.add_table(rows=1, cols=1)
        vtbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        vPr = vtbl._tbl.tblPr
        vPr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
        vPr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(CONTENT_W * 1440))}" w:type="dxa"/>'))
        vPr.append(parse_xml(
            f'<w:tblBorders {W_NS}>'
            f'<w:top w:val="single" w:sz="6" w:color="{BORDER}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:color="{BORDER}"/>'
            f'<w:left w:val="single" w:sz="6" w:color="{BORDER}"/>'
            f'<w:right w:val="single" w:sz="26" w:color="{PRIMARY}"/>'
            f'</w:tblBorders>'
        ))
        vPr.append(parse_xml(
            f'<w:tblCellMar {W_NS}>'
            f'<w:top w:w="70" w:type="dxa"/><w:bottom w:w="75" w:type="dxa"/>'
            f'<w:left w:w="120" w:type="dxa"/><w:right w:w="125" w:type="dxa"/>'
            f'</w:tblCellMar>'
        ))
        vc = vtbl.rows[0].cells[0]
        set_cell_width(vc, CONTENT_W)
        add_guard_para(vc)
        add_rtl_para(vc, v["title"], size_pt=15.0, bold=True, color=PRIMARY, font_name=FONT_HEAD,
                     align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0, space_after=4, line_spacing=1.18)
        pm = vc.add_paragraph()
        set_bidi(pm)
        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pm.paragraph_format.space_before = Pt(0)
        pm.paragraph_format.space_after = Pt(5)
        add_mixed_runs(pm, v["meta"] + "  |  ", size_pt=9.5, color=MUTED, font_name=FONT_HEAD)
        add_hyperlink(pm, "رابط الحلقة الأصلي على يوتيوب", v["url"], size_pt=9.5, font_name=FONT_HEAD)
        if v.get("thumbnail") and os.path.isfile(os.path.join(IMG_DIR, v["thumbnail"])):
            add_fitted_image(vc, os.path.join(IMG_DIR, v["thumbnail"]), max_w_in=4.8, max_h_in=2.15, space_before=2, space_after=2)
        add_tiny_spacer(doc, pt_after=6)

        # Summary
        add_section_heading_docx(doc, "الملخص العام والشامل", size_pt=20.0)
        add_rtl_para(doc, v["summary"], size_pt=14.0, color=TEXT, font_name=FONT_BODY,
                     align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=8, line_spacing=1.16)

        # Alternating Summary Frames
        add_section_heading_docx(doc, "أطر تلخيصية لأبرز مضامين الحلقة", size_pt=20.0)
        for tone, ftitle, ftext in v["frames"]:
            ftbl = doc.add_table(rows=1, cols=1)
            ftbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            fPr = ftbl._tbl.tblPr
            fPr.append(parse_xml(f'<w:tblLayout {W_NS} w:type="fixed"/>'))
            fPr.append(parse_xml(f'<w:tblW {W_NS} w:w="{int(round(CONTENT_W * 1440))}" w:type="dxa"/>'))
            accent = GOLD if tone == "gold" else TEAL
            bdr = GOLD_BORDER if tone == "gold" else BORDER
            bg = GOLD_SURFACE if tone == "gold" else SURFACE
            fPr.append(parse_xml(
                f'<w:tblBorders {W_NS}>'
                f'<w:top w:val="single" w:sz="4" w:color="{bdr}"/>'
                f'<w:bottom w:val="single" w:sz="4" w:color="{bdr}"/>'
                f'<w:left w:val="single" w:sz="4" w:color="{bdr}"/>'
                f'<w:right w:val="single" w:sz="26" w:color="{accent}"/>'
                f'</w:tblBorders>'
            ))
            fPr.append(parse_xml(
                f'<w:tblCellMar {W_NS}>'
                f'<w:top w:w="55" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/>'
                f'<w:left w:w="115" w:type="dxa"/><w:right w:w="120" w:type="dxa"/>'
                f'</w:tblCellMar>'
            ))
            ftbl.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {W_NS}/>'))
            fc = ftbl.rows[0].cells[0]
            set_cell_width(fc, CONTENT_W)
            set_cell_shading(fc, bg)
            add_guard_para(fc)
            add_rtl_para(fc, ftitle, size_pt=12.5, bold=True, color=PRIMARY, font_name=FONT_HEAD,
                         align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=0, space_after=3, line_spacing=1.15)
            add_rtl_para(fc, ftext, size_pt=14.0, color=TEXT, font_name=FONT_BODY,
                         align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=0, line_spacing=1.15)
            add_tiny_spacer(doc, pt_after=5)

        # Detailed Thematic Breakdown
        add_section_heading_docx(doc, "التفصيل المحوري لمضامين الحلقة", size_pt=20.0)
        for dtitle, dtext in v["sections"]:
            add_rtl_para(doc, dtitle, size_pt=14.5, bold=True, color=TEAL, font_name=FONT_HEAD,
                         align=WD_ALIGN_PARAGRAPH.RIGHT, space_before=4, space_after=3, line_spacing=1.15, keep_with_next=True)
            add_rtl_para(doc, dtext, size_pt=14.0, color=TEXT, font_name=FONT_BODY,
                         align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_before=0, space_after=7, line_spacing=1.16)

    os.makedirs(OUT_DIR, exist_ok=True)
    doc.save(docx_out)
    print(f"Saved DOCX: {os.path.abspath(docx_out)}")
    render_docx_previews(docx_out, os.path.join(BASE_INTER, "daily_doc2_docx_previews"))



_DATE_SLUG = "2026-12-14"


def generate_reports(
    date_badge: str,
    date_slug: str,
    doc1_sections: list,
    doc2_videos: list,
    images_dir: str = None,
    output_dir: str = None,
) -> dict:
    """توليد ملفات PDF وDOCX للتقريرين وإرجاع المسارات النهائية."""
    global DATE_BADGE, _DATE_SLUG, DOC1_SECTIONS, DOC2_VIDEOS, IMG_DIR, OUT_DIR
    DATE_BADGE = date_badge
    _DATE_SLUG = re.sub(r"[^A-Za-z0-9_-]", "_", date_slug or "report")
    DOC1_SECTIONS = doc1_sections or []
    DOC2_VIDEOS = doc2_videos or []
    if images_dir:
        IMG_DIR = os.path.abspath(images_dir)
    if output_dir:
        OUT_DIR = os.path.abspath(output_dir)
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TEMP_DIR, exist_ok=True)
    os.makedirs(IMG_DIR, exist_ok=True)

    generated = {}
    if DOC1_SECTIONS:
        build_doc1()
        generated["doc1_pdf"] = f"CSPJ_Media_Monitoring_{_DATE_SLUG}_Daily.pdf"
        generated["doc1_docx"] = f"CSPJ_Media_Monitoring_{_DATE_SLUG}_Daily.docx"
    if DOC2_VIDEOS:
        build_doc2()
        generated["doc2_pdf"] = f"CSPJ_YouTube_Monitoring_{_DATE_SLUG}_Daily.pdf"
        generated["doc2_docx"] = f"CSPJ_YouTube_Monitoring_{_DATE_SLUG}_Daily.docx"
    return generated
