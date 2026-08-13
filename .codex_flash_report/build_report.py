from __future__ import annotations

from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor, Twips


ROOT = Path(r"C:\sorce\document_now\circuit_project")
OUT = ROOT / "exp" / "FLASH烧录" / "FLASH调试流程报告_GD25Q40C.docx"

BLUE = "2E74B5"
DARK_BLUE = "1F4D78"
NAVY = "17365D"
INK = "1F2937"
MUTED = "5B6573"
LIGHT_BLUE = "E8EEF5"
LIGHT_GRAY = "F2F4F7"
PALE_GREEN = "EAF5EE"
GREEN = "2F6B45"
PALE_GOLD = "FFF6DD"
GOLD = "8A6412"
PALE_RED = "FCECEC"
RED = "9B1C1C"
WHITE = "FFFFFF"

ASCII_FONT = "Calibri"
CJK_FONT = "Microsoft YaHei"
MONO_FONT = "Consolas"


def set_run_font(run, *, size=None, bold=None, italic=None, color=None, font=ASCII_FONT, east_asia=CJK_FONT):
    run.font.name = font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), font)
    rfonts.set(qn("w:hAnsi"), font)
    rfonts.set(qn("w:eastAsia"), east_asia)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def set_style_font(style, *, size, bold=False, color=INK, font=ASCII_FONT, east_asia=CJK_FONT):
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), font)
    rfonts.set(qn("w:hAnsi"), font)
    rfonts.set(qn("w:eastAsia"), east_asia)


def set_repeat_table_header(row):
    trpr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    trpr.append(tbl_header)


def prevent_row_split(row):
    trpr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    trpr.append(cant_split)


def set_cell_shading(cell, fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = tcpr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcpr.append(shd)
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tcpr = cell._tc.get_or_add_tcPr()
    tc_mar = tcpr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tcpr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, *, color="B9C2CC", size=5):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), str(size))
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)


def set_table_geometry(table, widths_dxa, indent_dxa=120):
    if sum(widths_dxa) != 9360:
        raise ValueError(f"table widths must sum to 9360 DXA, got {sum(widths_dxa)}")
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    for tag in ("w:tblW", "w:tblInd", "w:tblLayout"):
        existing = tbl_pr.find(qn(tag))
        if existing is not None:
            tbl_pr.remove(existing)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), "9360")
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)
    tbl_ind = OxmlElement("w:tblInd")
    tbl_ind.set(qn("w:w"), str(indent_dxa))
    tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        prevent_row_split(row)
        for idx, cell in enumerate(row.cells):
            width = widths_dxa[min(idx, len(widths_dxa) - 1)]
            cell.width = Twips(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr = cell._tc.get_or_add_tcPr()
            tc_w = tcpr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tcpr.append(tc_w)
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)


def set_para_shading(paragraph, fill):
    ppr = paragraph._p.get_or_add_pPr()
    shd = ppr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        ppr.append(shd)
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")


def set_para_left_border(paragraph, color, size=18, space=8):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    left = pbdr.find(qn("w:left"))
    if left is None:
        left = OxmlElement("w:left")
        pbdr.append(left)
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), str(size))
    left.set(qn("w:space"), str(space))
    left.set(qn("w:color"), color)


def add_field(paragraph, instruction):
    run = paragraph.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instruction)
    run._r.addnext(fld)
    display = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = "1"
    display.append(text)
    fld.append(display)


def configure_styles(doc):
    styles = doc.styles
    normal = styles["Normal"]
    set_style_font(normal, size=11, color=INK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.widow_control = True

    h1 = styles["Heading 1"]
    set_style_font(h1, size=16, bold=True, color=BLUE)
    h1.paragraph_format.space_before = Pt(18)
    h1.paragraph_format.space_after = Pt(10)
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.keep_together = True

    h2 = styles["Heading 2"]
    set_style_font(h2, size=13, bold=True, color=BLUE)
    h2.paragraph_format.space_before = Pt(14)
    h2.paragraph_format.space_after = Pt(7)
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.keep_together = True

    h3 = styles["Heading 3"]
    set_style_font(h3, size=12, bold=True, color=DARK_BLUE)
    h3.paragraph_format.space_before = Pt(10)
    h3.paragraph_format.space_after = Pt(5)
    h3.paragraph_format.keep_with_next = True
    h3.paragraph_format.keep_together = True

    caption = styles["Caption"]
    set_style_font(caption, size=9.5, bold=True, color=MUTED)
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(4)
    caption.paragraph_format.keep_with_next = True

    if "Report Subtitle" not in styles:
        style = styles.add_style("Report Subtitle", WD_STYLE_TYPE.PARAGRAPH)
    else:
        style = styles["Report Subtitle"]
    set_style_font(style, size=14, color=MUTED)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(18)
    style.paragraph_format.line_spacing = 1.15

    if "Small Metadata" not in styles:
        style = styles.add_style("Small Metadata", WD_STYLE_TYPE.PARAGRAPH)
    else:
        style = styles["Small Metadata"]
    set_style_font(style, size=9.5, color=MUTED)
    style.paragraph_format.space_before = Pt(0)
    style.paragraph_format.space_after = Pt(3)
    style.paragraph_format.line_spacing = 1.0

    if "Code Block" not in styles:
        style = styles.add_style("Code Block", WD_STYLE_TYPE.PARAGRAPH)
    else:
        style = styles["Code Block"]
    set_style_font(style, size=8.5, color="263238", font=MONO_FONT, east_asia=CJK_FONT)
    style.paragraph_format.left_indent = Inches(0.12)
    style.paragraph_format.right_indent = Inches(0.08)
    style.paragraph_format.space_before = Pt(5)
    style.paragraph_format.space_after = Pt(8)
    style.paragraph_format.line_spacing = 1.05
    style.paragraph_format.keep_together = True

    if "Source Note" not in styles:
        style = styles.add_style("Source Note", WD_STYLE_TYPE.PARAGRAPH)
    else:
        style = styles["Source Note"]
    set_style_font(style, size=8.5, color=MUTED)
    style.paragraph_format.space_before = Pt(4)
    style.paragraph_format.space_after = Pt(4)
    style.paragraph_format.line_spacing = 1.1


def create_numbering(doc):
    numbering = doc.part.numbering_part.element
    existing_abs = [int(n.get(qn("w:abstractNumId"))) for n in numbering.findall(qn("w:abstractNum"))]
    existing_num = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    next_abs = max(existing_abs, default=0) + 1
    next_num = max(existing_num, default=0) + 1

    definitions = []

    def make_definition(num_fmt, lvl_text, font=None):
        nonlocal next_abs
        abstract = OxmlElement("w:abstractNum")
        abstract.set(qn("w:abstractNumId"), str(next_abs))
        multi = OxmlElement("w:multiLevelType")
        multi.set(qn("w:val"), "singleLevel")
        abstract.append(multi)
        lvl = OxmlElement("w:lvl")
        lvl.set(qn("w:ilvl"), "0")
        start = OxmlElement("w:start")
        start.set(qn("w:val"), "1")
        lvl.append(start)
        fmt = OxmlElement("w:numFmt")
        fmt.set(qn("w:val"), num_fmt)
        lvl.append(fmt)
        text = OxmlElement("w:lvlText")
        text.set(qn("w:val"), lvl_text)
        lvl.append(text)
        jc = OxmlElement("w:lvlJc")
        jc.set(qn("w:val"), "left")
        lvl.append(jc)
        ppr = OxmlElement("w:pPr")
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "num")
        tab.set(qn("w:pos"), "540")
        tabs.append(tab)
        ppr.append(tabs)
        ind = OxmlElement("w:ind")
        ind.set(qn("w:left"), "540")
        ind.set(qn("w:hanging"), "270")
        ppr.append(ind)
        spacing = OxmlElement("w:spacing")
        spacing.set(qn("w:after"), "80")
        spacing.set(qn("w:line"), "300")
        spacing.set(qn("w:lineRule"), "auto")
        ppr.append(spacing)
        lvl.append(ppr)
        if font:
            rpr = OxmlElement("w:rPr")
            rfonts = OxmlElement("w:rFonts")
            rfonts.set(qn("w:ascii"), font)
            rfonts.set(qn("w:hAnsi"), font)
            rpr.append(rfonts)
            lvl.append(rpr)
        abstract.append(lvl)
        definitions.append((next_abs, abstract))
        result = next_abs
        next_abs += 1
        return result

    bullet_abs = make_definition("bullet", "•", CJK_FONT)
    number_abs = make_definition("decimal", "%1.")

    first_num = next((idx for idx, child in enumerate(numbering) if child.tag == qn("w:num")), len(numbering))
    for _, abstract in definitions:
        numbering.insert(first_num, abstract)
        first_num += 1

    def add_instance(abstract_id):
        nonlocal next_num
        num = OxmlElement("w:num")
        num.set(qn("w:numId"), str(next_num))
        abs_id = OxmlElement("w:abstractNumId")
        abs_id.set(qn("w:val"), str(abstract_id))
        num.append(abs_id)
        override = OxmlElement("w:lvlOverride")
        override.set(qn("w:ilvl"), "0")
        start_override = OxmlElement("w:startOverride")
        start_override.set(qn("w:val"), "1")
        override.append(start_override)
        num.append(override)
        numbering.append(num)
        result = next_num
        next_num += 1
        return result

    return {
        "bullet": add_instance(bullet_abs),
        "number_1": add_instance(number_abs),
        "number_2": add_instance(number_abs),
    }


def add_list_item(doc, text, num_id, *, bold_prefix=None):
    p = doc.add_paragraph(style="Normal")
    ppr = p._p.get_or_add_pPr()
    numpr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    numid = OxmlElement("w:numId")
    numid.set(qn("w:val"), str(num_id))
    numpr.extend([ilvl, numid])
    ppr.append(numpr)
    if bold_prefix and text.startswith(bold_prefix):
        r1 = p.add_run(bold_prefix)
        set_run_font(r1, bold=True)
        r2 = p.add_run(text[len(bold_prefix):])
        set_run_font(r2)
    else:
        r = p.add_run(text)
        set_run_font(r)
    return p


def add_caption(doc, text):
    p = doc.add_paragraph(style="Caption")
    r = p.add_run(text)
    set_run_font(r, size=9.5, bold=True, color=MUTED)
    return p


def add_callout(doc, label, text, *, fill=LIGHT_BLUE, accent=BLUE, text_color=INK):
    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.left_indent = Inches(0.14)
    p.paragraph_format.right_indent = Inches(0.08)
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(9)
    p.paragraph_format.line_spacing = 1.18
    set_para_shading(p, fill)
    set_para_left_border(p, accent)
    r1 = p.add_run(label + "  ")
    set_run_font(r1, bold=True, color=accent)
    r2 = p.add_run(text)
    set_run_font(r2, color=text_color)
    return p


def add_labeled_paragraph(doc, label, text):
    p = doc.add_paragraph(style="Normal")
    r = p.add_run(label)
    set_run_font(r, bold=True, color=DARK_BLUE)
    r = p.add_run(text)
    set_run_font(r)
    return p


def add_table(doc, headers, rows, widths_dxa, *, mono_cols=(), header_fill=LIGHT_BLUE, font_size=9.2):
    table = doc.add_table(rows=1, cols=len(headers))
    set_table_geometry(table, widths_dxa)
    set_table_borders(table)
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for idx, header in enumerate(headers):
        cell = hdr.cells[idx]
        set_cell_shading(cell, header_fill)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.05
        r = p.add_run(str(header))
        set_run_font(r, size=font_size, bold=True, color=NAVY)
    for row_idx, values in enumerate(rows):
        row = table.add_row()
        if row_idx % 2 == 1:
            for cell in row.cells:
                set_cell_shading(cell, "F9FAFB")
        for idx, value in enumerate(values):
            cell = row.cells[idx]
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            if idx not in mono_cols and len(str(value)) < 18:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(value))
            if idx in mono_cols:
                set_run_font(r, size=font_size - 0.3, font=MONO_FONT, east_asia=CJK_FONT)
            else:
                set_run_font(r, size=font_size)
    set_table_geometry(table, widths_dxa)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_code_block(doc, code):
    p = doc.add_paragraph(style="Code Block")
    set_para_shading(p, "F3F5F7")
    set_para_left_border(p, DARK_BLUE, size=12, space=7)
    lines = code.strip("\n").splitlines()
    for idx, line in enumerate(lines):
        r = p.add_run(line)
        set_run_font(r, size=8.5, font=MONO_FONT, east_asia=CJK_FONT, color="263238")
        if idx != len(lines) - 1:
            r.add_break()
    return p


def configure_page(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    header = section.header
    hp = header.paragraphs[0]
    hp.paragraph_format.space_after = Pt(0)
    hp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
    r = hp.add_run("FLASH 调试流程报告")
    set_run_font(r, size=8.5, bold=True, color=MUTED)
    r = hp.add_run("\t\tGD25Q40C / NT51950")
    set_run_font(r, size=8.5, color=MUTED)

    footer = section.footer
    fp = footer.paragraphs[0]
    fp.paragraph_format.space_before = Pt(0)
    fp.paragraph_format.space_after = Pt(0)
    fp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
    r = fp.add_run("V1.0  |  2026-07-22")
    set_run_font(r, size=8.3, color=MUTED)
    r = fp.add_run("\t\t第 ")
    set_run_font(r, size=8.3, color=MUTED)
    add_field(fp, "PAGE")
    r = fp.add_run(" 页")
    set_run_font(r, size=8.3, color=MUTED)


def add_cover(doc):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(22)
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run("技术调试报告")
    set_run_font(r, size=10.5, bold=True, color=BLUE)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(7)
    p.paragraph_format.keep_with_next = True
    r = p.add_run("GD25Q40C FLASH 烧录与调试流程报告")
    set_run_font(r, size=27, bold=True, color=NAVY)

    p = doc.add_paragraph(style="Report Subtitle")
    r = p.add_run("基于 NT51950 实际烧录记录、JTool SPI 工具链与 GD25Q40C Rev2.2 Datasheet")
    set_run_font(r, size=14, color=MUTED)

    for label, value in (
        ("目标器件", "GigaDevice GD25Q40C，4 Mbit / 512 KiB"),
        ("烧录接口", "JTool SPI + Python/Jupyter"),
        ("验证固件", "DV1.bin"),
        ("报告版本", "V1.0"),
        ("编制日期", "2026-07-22"),
    ):
        p = doc.add_paragraph(style="Small Metadata")
        r = p.add_run(f"{label}：")
        set_run_font(r, size=9.5, bold=True, color=DARK_BLUE)
        r = p.add_run(value)
        set_run_font(r, size=9.5, color=MUTED)

    doc.add_paragraph().paragraph_format.space_after = Pt(5)
    add_callout(
        doc,
        "已记录结论",
        "Notebook 保存的实际输出显示：JEDEC ID 为 C8 40 13，DV1.bin 全片烧录完成，"
        "2048 页均执行 Page Program，随后 512 KiB 逐字节读回校验 PASS；源文件与读回数据的 CRC32、SUM32、SHA-256 完全一致。",
        fill=PALE_GREEN,
        accent=GREEN,
    )

    p = doc.add_paragraph(style="Normal")
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run("文档用途")
    set_run_font(r, size=11, bold=True, color=DARK_BLUE)
    p = doc.add_paragraph(style="Normal")
    r = p.add_run("用于研发调试、问题复现、烧录验收与记录归档；不替代硬件原理图、量产工装规范或器件原厂最新规格书。")
    set_run_font(r, size=10.5, color=INK)

    p = doc.add_paragraph(style="Source Note")
    p.paragraph_format.space_before = Pt(18)
    r = p.add_run("说明：本报告未重新触发硬件写入，烧录结论来自 NT51950-burn.ipynb 已保存的执行输出；器件约束来自 DS-00222-GD25Q40C-Rev2.2.pdf。")
    set_run_font(r, size=8.5, color=MUTED)
    doc.add_page_break()


def build_document():
    doc = Document()
    configure_styles(doc)
    configure_page(doc)
    nums = create_numbering(doc)
    props = doc.core_properties
    props.title = "GD25Q40C FLASH 烧录与调试流程报告"
    props.subject = "NT51950 / JTool SPI / GD25Q40C"
    props.author = "Circuit Project Team"
    props.keywords = "FLASH, GD25Q40C, SPI, JTool, NT51950, 烧录, 调试"

    add_cover(doc)

    doc.add_heading("1. 报告目的与适用范围", level=1)
    doc.add_paragraph(
        "本报告把现有烧录代码、Notebook 操作记录和 GD25Q40C Datasheet 组织为一套可重复执行、可定位故障、可留存证据的调试流程。"
        "目标是先证明“数据是否正确写入 Flash”，再把已通过的数据层与 NT51950 上电、寄存器、Gamma、GOA 或电源轨等功能层问题分开。"
    )
    add_callout(
        doc,
        "判定原则",
        "只有在器件身份、写入范围、逐字节读回和文件摘要均一致时，才能判定烧录数据层通过；显示异常但数据层 PASS 时，应转入板级/面板功能调试，不应反复无依据地重烧。",
        fill=LIGHT_BLUE,
        accent=BLUE,
    )

    doc.add_heading("1.1 资料与证据基线", level=2)
    add_caption(doc, "表 1  本报告使用的资料")
    add_table(
        doc,
        ("资料", "用途", "证据状态"),
        (
            ("NT51950-burn.ipynb", "实际烧录、全片读回、checksum 输出", "有保存输出"),
            ("flash.py", "型号识别、保护解除、擦除、页写、校验", "静态核对"),
            ("jtoollib.py / jtool.dll", "JTool 设备打开及 SPI 收发封装", "静态核对"),
            ("DV1.bin", "本次已记录通过的 512 KiB 固件", "哈希已复算"),
            ("花屏激发-VGH18 VGL14d5.bin", "专项现象激发固件；仅按文件名识别用途", "无烧录 PASS 日志"),
            ("GD25Q40C Rev2.2 Datasheet", "器件组织、命令、保护、时序、电气限制", "原厂规范"),
        ),
        (2160, 5040, 2160),
    )

    doc.add_page_break()
    doc.add_heading("2. 器件规范与实现对照", level=1)
    doc.add_paragraph(
        "GD25Q40C 是 3.3 V、4 Mbit 的 SPI NOR Flash。当前工具链采用标准单线 SPI、MSB first 和 3 字节地址，"
        "其容量、组织方式与实际烧录范围完全一致。"
    )
    add_caption(doc, "表 2  关键器件参数")
    add_table(
        doc,
        ("项目", "Datasheet 规范", "当前实现 / 记录"),
        (
            ("容量", "4 Mbit = 512 KiB", "524288 B；0x000000~0x07FFFF"),
            ("JEDEC ID", "9Fh → C8 40 13", "构造 Flash 对象时强校验；记录匹配"),
            ("页 / 扇区", "256 B / 4 KiB", "256 B 分页；4096 B 校验块"),
            ("地址", "A23~A0，3 字节", "address_size=3"),
            ("供电", "2.7~3.6 V", "流程要求实测，不从 JTool 档位值推断"),
            ("SPI 模式", "Mode 0、Mode 3；MSB first", "LOW_1EDG + ENDIAN_MSB"),
            ("上电可访问", "VCC(min) 后 tVSL ≥ 1.8 ms", "建议连接后等待并先读 ID"),
        ),
        (2080, 3200, 4080),
    )
    p = doc.add_paragraph(style="Source Note")
    r = p.add_run("依据：Datasheet PDF 第 4、7、8、15、42、47 页。")
    set_run_font(r, size=8.5, color=MUTED)

    doc.add_page_break()
    doc.add_heading("2.1 命令链路合规性", level=2)
    add_caption(doc, "表 3  Datasheet 命令与代码实现映射")
    add_table(
        doc,
        ("操作", "指令", "关键约束", "当前实现"),
        (
            ("读 ID", "9Fh", "返回 MID / 类型 / 容量", "期望 C8 40 13，不匹配即报错"),
            ("写使能", "06h", "每次 WRSR / PP / SE / CE 前执行", "每个写/擦函数内部执行 WREN"),
            ("读状态", "05h / 35h", "S0=WIP；S1=WEL", "轮询 WIP=0；读取两字节状态"),
            ("写状态", "01h", "需 WREN；可写 8/16 bit", "发送 SR1+SR2 两字节，清保护"),
            ("普通读", "03h", "3 字节地址，可连续读", "4 KiB 分块读回并逐字节比较"),
            ("页编程", "02h", "≤256 B，不能跨页", "显式检查长度和页边界"),
            ("扇区擦除", "20h", "4 KiB；需 WREN 并等待 WIP", "支持覆盖范围扇区擦除"),
            ("全片擦除", "C7h", "保护位允许；需 WREN", "清保护后执行，30 s 超时"),
        ),
        (1320, 1120, 3180, 3740),
        mono_cols=(1,),
        font_size=8.8,
    )
    p = doc.add_paragraph(style="Source Note")
    r = p.add_run("依据：Datasheet PDF 第 9~18、24~28、31 页；实现见 flash.py。")
    set_run_font(r, size=8.5, color=MUTED)

    doc.add_page_break()
    doc.add_heading("3. 环境、连接与烧录前检查", level=1)
    doc.add_heading("3.1 硬件连接", level=2)
    add_caption(doc, "表 4  标准 SPI 信号检查")
    add_table(
        doc,
        ("Flash 信号", "连接 / 作用", "调试检查点"),
        (
            ("VCC", "2.7~3.6 V 电源", "烧录期间监测压降；禁止按档位名代替实测"),
            ("VSS", "JTool 与目标板共地", "优先排查地线、接触和回流路径"),
            ("CS#", "片选", "非选中时保持高，禁止上电后悬空"),
            ("SCLK", "串行时钟", "先用保守速率；必要时用逻辑分析仪检查边沿"),
            ("SI / IO0", "主机到 Flash 数据", "检查方向、短路、探针接触"),
            ("SO / IO1", "Flash 到主机数据", "ID 读成 FF/00 时重点检查"),
            ("WP# / IO2", "写保护 / Quad IO2", "标准 SPI 下 QE=0；避免 WP# 低电平锁状态寄存器"),
            ("HOLD# / IO3", "保持 / Quad IO3", "标准 SPI 通信时保持非激活状态"),
        ),
        (1700, 3160, 4500),
        font_size=8.9,
    )
    p = doc.add_paragraph(style="Source Note")
    r = p.add_run("依据：Datasheet PDF 第 5、8、11~12、41、44 页。")
    set_run_font(r, size=8.5, color=MUTED)

    doc.add_heading("3.2 软件与文件检查", level=2)
    for item in (
        "确认 Python/Jupyter 能从烧录目录加载 jtoollib.py、flash.py 和 jtool.dll，且 DLL 位数与 Python 进程一致。",
        "关闭可能占用 JTool 的其他程序；多设备环境优先按 SN 打开，避免 idx=0 指向错误工装。",
        "核对目标型号必须为 GD25Q40C；不允许在 JEDEC ID 不匹配时绕过校验继续烧录。",
        "核对固件文件名、审批版本、长度与 SHA-256；本次 DV1.bin 的长度必须为 524288 B。",
        "如目标板已有未知配置，先全片读回保存；备份文件必须记录同一套 checksum。",
        "确认烧录期间板上主控不会同时驱动 SPI 总线；必要时保持主控复位或隔离总线。",
    ):
        add_list_item(doc, item, nums["bullet"])

    add_callout(
        doc,
        "安全提示",
        "Chip Erase 会清除整个 512 KiB 阵列且不可撤销。执行前必须确认目标器件、目标板和备份策略；花屏激发固件只能用于受控复现，并明确恢复路径。",
        fill=PALE_GOLD,
        accent=GOLD,
    )

    doc.add_heading("4. 标准烧录执行流程", level=1)
    doc.add_paragraph(
        "推荐把每次烧录拆成八个可观察阶段。任何阶段失败都应在该阶段停止并记录证据，不应跳过 ID、保护状态或读回校验。"
    )
    add_caption(doc, "表 5  烧录主链路与退出条件")
    add_table(
        doc,
        ("阶段", "执行动作", "成功证据", "失败时处理"),
        (
            ("1 连接", "打开 JTool SPI 设备", "获得有效 handle", "驱动/DLL/占用/线缆"),
            ("2 识别", "9Fh 读取 JEDEC ID", "C8 40 13", "立即停止，查供电和 SPI"),
            ("3 文件审计", "计算长度与摘要", "512 KiB + 已批准哈希", "禁止继续，确认文件版本"),
            ("4 解保护", "读 SR1/SR2，写 01h", "BP4~0=0、CMP=0", "检查 WP#/SRP/WEL"),
            ("5 擦除", "06h + C7h，轮询 WIP", "WIP 在超时内回 0", "查保护、供电、忙状态"),
            ("6 页写", "2048 × 02h 页编程", "进度 100%", "定位页地址/WEL/信号"),
            ("7 校验", "03h 分块读回逐字节比较", "PASS + 摘要一致", "记录首个错误地址"),
            ("8 收尾", "关闭 handle，冷启动复核", "设备释放、复读一致", "保存日志与失败样本"),
        ),
        (980, 2780, 2700, 2900),
        font_size=8.6,
    )

    doc.add_heading("4.1 参考执行代码", level=2)
    doc.add_paragraph("下列调用与现有 NT51950-burn.ipynb 的成功记录一致：")
    add_code_block(
        doc,
        r'''BIN_PATH = r"C:\sorce\document_now\circuit_project\exp\FLASH烧录\DV1.bin"
h = jtoollib.open_device(idx=0, dev_type=jtoollib.DevTypeEnum.dev_spi)
try:
    nor = flash.Flash(h, flash.FlashModel.GD25Q40C)
    nor.print_info()
    nor.program_file(
        BIN_PATH,
        base_addr=0x000000,
        erase="chip",
        verify=True,
        clear_protection=True,
        show_checksum=True,
        program_ff_pages=True,
    )
finally:
    jtoollib.close_device(h)'''
    )

    doc.add_heading("4.2 各阶段关键判据", level=2)
    for item in (
        "打开与识别：Flash 对象在初始化时读取 9Fh；实际 ID 不等于 C8 40 13 即抛出“型号不匹配”。",
        "保护处理：先等待 WIP=0，再读取状态寄存器并写入 SR1=00h、SR2=00h，清除 BP4~BP0、CMP、SRP0/SRP1 和 QE。",
        "擦除：Chip Erase 使用 C7h；代码每次先发 06h，并以 05h 轮询 WIP。",
        "页写：从 0x000000 起按 256 B 切分；单次长度不得超过 256 B，且不得跨页。",
        "校验：按 4 KiB 读取，先做逐字节比较；若失败，异常信息给出首个错误地址、读值和期望值。",
        "关闭：无论成功还是异常，都由 finally 关闭设备，避免句柄泄漏影响下一次调试。",
    ):
        add_list_item(doc, item, nums["number_1"])

    doc.add_page_break()
    doc.add_heading("5. 本次烧录记录与结果", level=1)
    add_callout(
        doc,
        "数据层结论",
        "DV1.bin 的写入范围覆盖整个 GD25Q40C 阵列，Notebook 保存的烧录与独立全片读回输出均显示相同摘要，逐字节校验 PASS。",
        fill=PALE_GREEN,
        accent=GREEN,
    )
    add_caption(doc, "表 6  实际烧录日志摘要")
    add_table(
        doc,
        ("项目", "实际记录", "判定"),
        (
            ("指定型号", "GD25Q40C", "正确"),
            ("JEDEC ID", "C8 40 13", "匹配"),
            ("文件", "DV1.bin", "已记录"),
            ("文件长度", "524288 B / 512.00 KiB", "覆盖全片"),
            ("写入范围", "0x000000~0x07FFFF", "未越界"),
            ("擦除方式", "Chip Erase", "完成"),
            ("Page Program", "2048 页；跳过 0 页", "100%"),
            ("读回校验", "524288 / 524288 B", "PASS"),
        ),
        (2080, 4820, 2460),
        mono_cols=(1,),
    )

    add_caption(doc, "表 7  DV1.bin 与读回数据摘要")
    add_table(
        doc,
        ("摘要", "源文件 / 读回值"),
        (
            ("CRC32", "0x0CFC0DB5"),
            ("SUM32", "0x034BC11C"),
            ("SHA-256", "d18db8dc 02ab4ff5 2cb17b4b 3b3b90f9\n9047c9d1 acd2a5c2 3627197c f32f8650"),
        ),
        (1920, 7440),
        mono_cols=(1,),
    )
    p = doc.add_paragraph(
        "独立 readback 流程得到相同三种摘要，形成“在线逐字节校验”和“离线文件摘要”两类证据。"
    )
    p.paragraph_format.keep_together = True

    doc.add_page_break()
    doc.add_heading("5.1 固件清单", level=2)
    add_caption(doc, "表 8  烧录目录内 BIN 文件")
    add_table(
        doc,
        ("文件", "长度", "CRC32", "SHA-256", "状态"),
        (
            ("DV1.bin", "524288 B", "0CFC0DB5", "d18db8dc…f32f8650", "已有 PASS 记录"),
            ("花屏激发-VGH18 VGL14d5.bin", "524288 B", "7E561AD3", "fddc3877…70d5dd4", "未见 PASS 日志"),
        ),
        (2480, 1220, 1320, 2400, 1940),
        mono_cols=(1, 2, 3),
        font_size=8.4,
    )
    p = doc.add_paragraph(style="Source Note")
    r = p.add_run("两份 BIN 相差 126 字节，差异地址分布在 0x03A501~0x07B075；禁止仅凭文件名互换。")
    set_run_font(r, size=8.5, color=MUTED)

    doc.add_heading("6. FLASH 调试流程", level=1)
    doc.add_paragraph(
        "调试时先判断失败发生在哪一层。建议按以下顺序收敛：设备连接 → 器件身份 → 保护/擦除 → 页编程 → 数据完整性 → 冷启动保持 → 系统功能。"
    )

    doc.add_heading("6.1 无法识别器件", level=2)
    for item in (
        "确认打开的是 dev_spi，而不是默认 dev_i2c；多设备时扫描 SN 并指定目标。",
        "测量 VCC 与 VSS；VCC 必须在 2.7~3.6 V，且 VCC 达到最小值后至少等待 1.8 ms 再拉低 CS#。",
        "检查 CS#、SCLK、SI、SO 连线；ID 恒为 FF 通常指向 SO 开路/器件未选中，恒为 00 常见于短路、无供电或方向错误。",
        "确认 SPI Mode 0/3 与 MSB first；使用逻辑分析仪核对 9Fh 后是否返回 C8 40 13。",
        "排除器件仍在 Deep Power-Down；必要时执行 ABh 唤醒或 66h+99h 软件复位后再读 ID。",
    ):
        add_list_item(doc, item, nums["bullet"])

    doc.add_heading("6.2 ID 正确但擦除/写入失败", level=2)
    for item in (
        "先读 SR1/SR2：确认 WIP=0、WEL 能在 06h 后置 1；若 WEL 不置位，检查 CS# 字节边界、WP#、供电与总线冲突。",
        "确认 BP4~BP0=0 且 CMP=0。Datasheet 要求 Chip Erase 仅在 BP2~BP0=0、CMP=0 时执行；当前代码会更彻底地清空所有 BP 位。",
        "若状态寄存器无法写入，检查 SRP1/SRP0 与 WP#。硬件保护或一次性保护状态可能阻止 01h 生效。",
        "若 WIP 长时间不清零，停止重试并记录 SR、电源波形和最后命令；优先排查电源压降、时钟过快或器件损坏。",
        "目标地址不是 0 或长度不是整页时，检查 Page Program 是否跨 256 B 页边界；当前成功基线从 0 地址开始，不存在跨页问题。",
    ):
        add_list_item(doc, item, nums["bullet"])

    doc.add_heading("6.3 读回校验失败", level=2)
    add_caption(doc, "表 9  校验差异模式与优先排查")
    add_table(
        doc,
        ("差异模式", "可能原因", "优先动作"),
        (
            ("大段仍为 FF", "PP 未执行、保护未解除、WEL/CS# 异常", "读 SR；抓 06h/02h/WIP"),
            ("旧数据残留", "擦除未执行或目标区未覆盖", "擦后先抽读确认 FF"),
            ("每 0x100 周期错位", "Page Program 跨页回卷", "检查页起始与分块长度"),
            ("固定数据位翻转", "SI/SO 信号、焊接、探针接触", "降速并抓波形"),
            ("随机少量错误", "电源/时钟完整性或并发总线驱动", "监测 VCC，隔离主控，复测"),
            ("首错地址稳定", "固件差异或地址映射错误", "对照 BIN 并导出邻域数据"),
            ("摘要不同但无逐字节日志", "只做 checksum 或读错范围", "启用 verify=True 全量比较"),
        ),
        (2060, 3640, 3660),
        font_size=8.8,
    )
    add_callout(
        doc,
        "记录要求",
        "校验异常必须保留首个错误地址、read/expected 字节、SR1/SR2、固件 SHA-256、JTool SN、SPI 速率和电源波形；仅记录“烧录失败”不足以复现。",
        fill=PALE_GOLD,
        accent=GOLD,
    )

    doc.add_page_break()
    doc.add_heading("7. Datasheet 时序约束与代码审查", level=1)
    doc.add_paragraph(
        "现有超时设置显著大于 Datasheet 的最大典型工作范围，因此不会因正常器件自定时操作而过早超时；"
        "但超时宽松不能代替 WEL/WIP 与电源信号的诊断。"
    )
    add_caption(doc, "表 10  擦写时序与代码超时")
    add_table(
        doc,
        ("操作", "Datasheet 最大值\n-40~85 ℃", "Datasheet 最大值\n-40~105 ℃", "代码超时", "评价"),
        (
            ("WRSR", "30 ms", "30 ms", "2 s", "裕量充分"),
            ("Page Program", "2.4 ms", "4 ms", "2 s / 页", "裕量充分"),
            ("4 KiB Sector Erase", "300 ms", "400 ms", "5 s", "裕量充分"),
            ("Chip Erase", "6.5 s", "8.75 s", "30 s", "裕量充分"),
        ),
        (2000, 1900, 1900, 1500, 2060),
        mono_cols=(1, 2, 3),
        font_size=8.5,
    )
    p = doc.add_paragraph(style="Source Note")
    r = p.add_run("依据：Datasheet PDF 第 48、50 页。")
    set_run_font(r, size=8.5, color=MUTED)

    doc.add_heading("7.1 全 FF 页编程策略", level=2)
    doc.add_paragraph(
        "当前 Notebook 设置 program_ff_pages=True，并在 Chip Erase 后仍对 BIN 覆盖范围内的全部 2048 页发送 Page Program。"
        "DV1.bin 中有 528 个全 FF 页，占总页数 25.78%；因此当前策略强调“每页都经过相同命令链路”，而不是最短烧录时间。"
    )
    add_callout(
        doc,
        "优化边界",
        "擦除后的 Flash 本来就是 FF。若将 program_ff_pages=False，可理论上省去 528 次全 FF 页编程，但属于流程策略变更；应在多板、冷启动和完整读回验证后再作为量产优化，不能直接替换现有通过基线。",
        fill=PALE_GOLD,
        accent=GOLD,
    )

    doc.add_heading("7.2 当前实现的注意项", level=2)
    for item in (
        "设备选择使用 idx=0：单工装环境可用，多工装环境建议改为扫描并记录 SN。",
        "Notebook 未显式设置 JTool VCC/VIO/速度：报告要求外部确认真实电压和速率，不能从默认值推定。",
        "清保护会把 QE 清 0，符合标准单线 SPI；若未来切换 Quad 指令，需要重新设计 QE、WP#/HOLD# 与硬件连接策略。",
        "现有烧录后立即读回可证明数据一致，但不能证明断电保持和系统冷启动；验收需增加断电重上电复读。",
        "readback.bin 的示例路径位于另一个工作目录；建议每次输出到带日期、板号和固件哈希的归档目录。",
    ):
        add_list_item(doc, item, nums["bullet"])

    doc.add_heading("8. 烧录通过后的功能调试边界", level=1)
    add_callout(
        doc,
        "分层原则",
        "若逐字节校验 PASS 且断电复读仍一致，Flash 数据层可暂时关闭。面板花屏、无显示、Gamma、GOA、VGH/VGL 等问题应转入 NT51950 I2C/电源/时序调试。",
        fill=LIGHT_BLUE,
        accent=BLUE,
    )
    for item in (
        "断电等待后重新上电，先只读 ID 与全片 checksum，确认数据保持。",
        "执行系统冷启动，记录面板现象、上电时序、VGH/VGL/VCOM 和复位信号。",
        "如需使用 NT51950-TEST.ipynb 修改寄存器，应把“易失寄存器调试”与“Flash 永久内容”分别记录。",
        "使用“花屏激发-VGH18 VGL14d5.bin”前，必须记录其完整 SHA-256；复现完成后恢复 DV1.bin 并重新做全片校验。",
        "如果问题只在专项固件出现，比较两份 BIN 的 126 个差异字节及其业务含义；如果两份均异常，优先检查系统级电源和时序。",
    ):
        add_list_item(doc, item, nums["number_2"])

    doc.add_page_break()
    doc.add_heading("9. 验收准则与记录模板", level=1)
    add_caption(doc, "表 11  烧录验收准则")
    add_table(
        doc,
        ("类别", "验收项", "通过标准"),
        (
            ("身份", "器件型号与 JEDEC ID", "GD25Q40C / C8 40 13"),
            ("文件", "文件名、长度、SHA-256", "与审批基线一致"),
            ("范围", "基地址与结束地址", "0x000000~0x07FFFF"),
            ("过程", "保护、擦除、页写", "无异常；进度 100%"),
            ("数据", "逐字节读回", "PASS，无首错地址"),
            ("摘要", "CRC32/SUM32/SHA-256", "源文件与读回一致"),
            ("保持", "断电重上电复读", "摘要仍一致"),
            ("功能", "系统冷启动与目标现象", "满足项目定义"),
            ("追溯", "板号、工装 SN、操作者、时间、日志", "字段完整可复现"),
        ),
        (1600, 3500, 4260),
    )

    doc.add_page_break()
    doc.add_heading("9.1 单次烧录记录", level=2)
    add_caption(doc, "表 12  建议归档字段")
    add_table(
        doc,
        ("字段", "记录值", "字段", "记录值"),
        (
            ("日期/时间", "", "操作者", ""),
            ("板号/样品号", "", "JTool SN", ""),
            ("Flash 型号", "GD25Q40C", "JEDEC ID", "C8 40 13"),
            ("固件文件", "", "文件长度", ""),
            ("CRC32", "", "SHA-256", ""),
            ("擦除方式", "chip / sector", "SPI 速率", ""),
            ("烧录结果", "PASS / FAIL", "首错地址", ""),
            ("断电复读", "PASS / FAIL", "功能验证", "PASS / FAIL"),
            ("异常与处理", "", "复测结论", ""),
        ),
        (1600, 3080, 1600, 3080),
        font_size=8.8,
    )

    doc.add_page_break()
    doc.add_heading("附录 A：常用指令速查", level=1)
    add_caption(doc, "表 A-1  GD25Q40C 标准 SPI 指令")
    add_table(
        doc,
        ("指令", "操作码", "地址/数据", "用途"),
        (
            ("WREN", "06h", "无", "置 WEL"),
            ("WRDI", "04h", "无", "清 WEL"),
            ("RDSR1", "05h", "连续读 S7~S0", "WIP/WEL/BP"),
            ("RDSR2", "35h", "连续读 S15~S8", "CMP/QE/SRP1"),
            ("WRSR", "01h", "1 或 2 字节状态", "保护与 QE 配置"),
            ("READ", "03h", "3 字节地址 + 数据", "普通读回"),
            ("PP", "02h", "3 字节地址 + 1~256 B", "页编程"),
            ("SE", "20h", "3 字节地址", "4 KiB 擦除"),
            ("CE", "C7h / 60h", "无", "全片擦除"),
            ("RDID", "9Fh", "读 3 字节", "器件识别"),
            ("RESET", "66h + 99h", "两条命令", "软件复位"),
        ),
        (1800, 1500, 3000, 3060),
        mono_cols=(1,),
    )

    doc.add_heading("附录 B：参考资料", level=1)
    refs = (
        "[1] GigaDevice Semiconductor, DS-00222-GD25Q40C-Rev2.2, GD25Q40C Datasheet，重点页：4~18、24~31、41~50。",
        "[2] exp/FLASH烧录/NT51950-burn.ipynb，保存的烧录、校验、readback 与 checksum 输出。",
        "[3] exp/FLASH烧录/flash.py，Flash v1.6 烧录逻辑。",
        "[4] exp/FLASH烧录/jtoollib.py，JTool SPI/I2C 封装。",
        "[5] exp/FLASH烧录/DV1.bin 与 exp/FLASH烧录/花屏激发-VGH18 VGL14d5.bin，2026-07-22 本地哈希复算。",
    )
    for ref in refs:
        p = doc.add_paragraph(style="Source Note")
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(ref)
        set_run_font(r, size=8.5, color=INK)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build_document()
