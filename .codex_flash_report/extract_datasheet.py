from pathlib import Path
import sys

import pdfplumber


PDF = Path(r"C:\sorce\document_now\工作\17.2海微乐道\SPI\DS-00222-GD25Q40C-Rev2.2.pdf")

needles = (
    "JEDEC", "Read Identification", "RDID", "Status Register", "Write Enable",
    "Write Disable", "Page Program", "Sector Erase", "Chip Erase", "Write Status",
    "WIP", "WEL", "Block Protect", "BP4", "CMP", "SRP", "QE", "Reset",
    "0x9F", "9FH", "06H", "05H", "35H", "01H", "02H", "20H", "C7H",
    "60H", "04H", "tPP", "tSE", "tCE", "512K", "4M-bit", "4K-byte",
)

selected_pages = {int(value) for value in sys.argv[1:] if value.isdigit()}

with pdfplumber.open(PDF) as pdf:
    print("PDF:", PDF)
    print("pages:", len(pdf.pages))
    for page_num, page in enumerate(pdf.pages, start=1):
        if selected_pages and page_num not in selected_pages:
            continue
        text = page.extract_text(layout=True) or ""
        matched = [needle for needle in needles if needle.casefold() in text.casefold()]
        if selected_pages or matched:
            print("\n" + "=" * 88)
            print(f"PAGE {page_num} matches: {', '.join(matched)}")
            print(text[:12000])
