#!/usr/bin/env python3
"""Ghi 1 dòng khách vào bản sao "MẪU FILE TẠO MÃ.xlsx" (giữ nguyên header, dropdown, dòng mẫu).

    python3 add_row.py <mau_tao_ma.xlsx> <khach.json> <output.xlsx>

khach.json: {"sheet": "MẪU HĐ" | "MẪU PHỤ LỤC ", "cols": {"B": "...", "F": "2026-11-16", ...}}
- Cột ngày (F, X, AA) nhận "YYYY-MM-DD" hoặc "DD/MM/YYYY".
- Cột công thức AG, BB, BC tự sinh giống dòng mẫu.
- Chỉ ghi vào dòng trống đầu tiên sau các dòng mẫu, không đụng ô nào khác.
"""
import copy, datetime as dt, json, re, sys
import openpyxl
from openpyxl.utils import column_index_from_string as ci

DATE_COLS = {'F', 'X', 'AA'}


def to_date(v):
    if v in (None, ''):
        return None
    for f in ('%Y-%m-%d', '%d/%m/%Y'):
        try:
            return dt.datetime.strptime(str(v).strip(), f)
        except ValueError:
            pass
    raise SystemExit(f'LỖI: ngày "{v}" không đúng dạng DD/MM/YYYY')


def fix_newlines(path):
    """Xuống dòng trong ô (vd cột cước) ghi thành &#10; như file mẫu -> app nào mở cũng xuống dòng đúng."""
    import re, zipfile, shutil, os
    tmp = path + '.tmp'
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename.startswith('xl/worksheets/sheet'):
                s = data.decode('utf8')
                s = re.sub(r'<is><t>(.*?)</t></is>',
                           lambda m: '<is><t xml:space="preserve">' + m.group(1).replace('\r', '').replace('\n', '&#10;') + '</t></is>',
                           s, flags=re.S)
                data = s.encode('utf8')
            zout.writestr(copy.copy(info), data)
    shutil.move(tmp, path)


def main(src, data_path, dst):
    data = json.load(open(data_path, encoding='utf8'))
    wb = openpyxl.load_workbook(src)
    ws = wb[data.get('sheet', 'MẪU HĐ')]
    header = 1 if ws.title == 'MẪU HĐ' else 3
    sample = header + 2  # dòng "DÒNG MẪU HỢP ĐỒNG" dùng làm mẫu định dạng
    styles = {c: copy.copy(ws.cell(sample, c)._style) for c in range(1, ci('BE') + 1)}
    # BẢN SẠCH: xóa dòng mẫu, ảnh mẫu, sheet mẫu còn lại -> chỉ còn header + dòng khách
    for other in [s for s in wb.sheetnames if s.strip() in ('MẪU HĐ', 'MẪU PHỤ LỤC') and s != ws.title]:
        del wb[other]
    ws._images = []
    if ws.max_row > header:
        ws.delete_rows(header + 1, ws.max_row - header)
    for k in [k for k in list(ws.row_dimensions.keys()) if k > header]:
        del ws.row_dimensions[k]
    r = header + 1
    for c, st in styles.items():
        ws.cell(r, c)._style = st
    for col, v in data['cols'].items():
        ws.cell(r, ci(col)).value = to_date(v) if col in DATE_COLS else v
    ws.cell(r, 1).value = 1
    for col in ('F', 'X', 'AA', 'BB', 'BC'):   # ngày: không hiện giờ
        ws.cell(r, ci(col)).number_format = 'dd/mm/yyyy'
    ws.cell(r, ci('AW')).number_format = '0.0%'  # phí bảo hiểm (= phí khai giá) hiện dạng %
    # ghi GIÁ TRỊ (không để công thức) để mở bằng app nào cũng thấy
    parts = [str(data['cols'][c]).strip() for c in ('AC', 'AD', 'AE', 'AF') if data['cols'].get(c)]
    ws.cell(r, ci('AG')).value = (', '.join(parts) + ', TP. Hồ Chí Minh') if parts else None
    # ảnh (sản phẩm/kho, giá đối thủ, duyệt giá...) đặt cạnh dòng khách, bên phải vùng ảnh mẫu
    from openpyxl.drawing.image import Image as XImg
    from openpyxl.utils import get_column_letter
    col = ci('BE')
    if data.get('images'):
        ws.row_dimensions[r].height = 240
    def colpx(c):
        cd = ws.column_dimensions.get(get_column_letter(c))
        w = cd.width if cd is not None and cd.width else 8.43
        return int(w * 7 + 5)
    for path in data.get('images', []):
        im = XImg(path)
        k = 310 / im.height
        im.height, im.width = 310, int(im.width * k)
        ws.add_image(im, f'{get_column_letter(col)}{r}')
        used = 0
        while used < im.width + 10:   # nhảy qua đủ số cột ảnh chiếm -> ảnh không đè nhau
            used += colpx(col); col += 1
    f = ws.cell(r, ci('F')).value
    ws.cell(r, ci('BB')).value = f
    ws.cell(r, ci('BC')).value = (f + dt.timedelta(days=364)) if f else None
    wb.save(dst)
    fix_newlines(dst)
    print(f'Đã ghi khách vào sheet "{ws.title}" dòng {r}')


if __name__ == '__main__':
    main(*sys.argv[1:4])
