#!/usr/bin/env python3
"""Tạo file Word chứa ảnh (CCCD / GPKD / tin nhắn chốt). Chỉ chèn ảnh, không sửa ảnh.

    python3 make_image_doc.py <output.docx> "<Tiêu đề>" <anh1> [anh2 ...]
"""
import sys
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt
from PIL import Image


def main(dst, title, *imgs):
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21)
    for side in ('left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
        setattr(sec, side, Cm(1.5))
    usable_w, usable_h = 18.0, 24.0
    h = doc.add_paragraph()
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = h.add_run(title.upper())
    run.bold, run.font.size, run.font.name = True, Pt(14), 'Times New Roman'
    for path in imgs:
        with Image.open(path) as im:
            w, hgt = im.size
        width = usable_w
        if hgt / w * width > usable_h:  # ảnh dọc (chụp màn hình) -> giới hạn theo chiều cao
            width = usable_h * w / hgt
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Cm(width))
    doc.save(dst)
    print(f'Đã tạo {dst} với {len(imgs)} ảnh')


if __name__ == '__main__':
    main(*sys.argv[1:])
