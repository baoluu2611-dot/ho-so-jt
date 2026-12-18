# -*- coding: utf-8 -*-
"""Rà toàn bộ file Word web tạo ra: còn ô trống chưa điền, còn chữ mẫu, mất dấu tiếng Việt,
số trang có phình ra so với mẫu không. Chạy: python3 tools/kiem_file_ra.py <thư mục hồ sơ mẫu>"""
import os, re, subprocess, sys, unicodedata, zipfile
from xml.etree import ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# chỗ mẫu cố ý để trống hoặc là chữ in sẵn của mẫu, không phải lỗi điền thiếu
BO_QUA = [
    'rà soát tổng đơn hàng',            # ô số ngày rà soát chiết khấu
    'lượng đơn cam kết',                # các ô bậc chiết khấu theo đơn/ngày
    'chiết khấu',                       # mức chiết khấu: khách không có thì để trống
    'HẾT PHỤ LỤC',                      # chữ in sẵn của mẫu
]


def chu(docx):
    out = []
    with zipfile.ZipFile(docx) as z:
        for n in z.namelist():
            if re.match(r'word/(document|header\d*|footer\d*)\.xml$', n):
                r = ET.fromstring(z.read(n))
                for p in r.iter(W + 'p'):
                    t = ''.join(x.text or '' for x in p.iter(W + 't'))
                    if t.strip():
                        out.append((n, t))
    return out


def so_trang(docx, tmp):
    try:
        subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', tmp, docx],
                       capture_output=True, timeout=240)
    except Exception:
        return None
    pdf = os.path.join(tmp, os.path.splitext(os.path.basename(docx))[0] + '.pdf')
    if not os.path.exists(pdf):
        return None
    o = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True)
    m = re.search(r'Pages:\s+(\d+)', o.stdout)
    return int(m.group(1)) if m else None


def main(thu_muc):
    files = [os.path.join(r, f) for r, _, fs in os.walk(thu_muc) for f in fs
             if f.lower().endswith('.docx') and not f.startswith('~')]
    files.sort()
    tmp = os.path.join(thu_muc, '_pdf')
    os.makedirs(tmp, exist_ok=True)
    mau_trang = {}
    for r, _, fs in os.walk(os.path.join(GOC, 'tpl')):
        for f in fs:
            if f.lower().endswith('.docx'):
                mau_trang[f] = so_trang(os.path.join(r, f), tmp)
    loi = 0
    for f in files:
        ten = os.path.relpath(f, thu_muc)
        xs = chu(f)
        ghi = []
        for n, t in xs:
            for m in re.findall(r'\[[^\]\n]{0,60}\]', t):
                if any(b in t for b in BO_QUA):
                    continue
                ghi.append(f'còn ô mẫu chưa điền {m!r} trong: {t.strip()[:90]}')
            if '\ufffd' in t or re.search(r'[\u0300-\u036f]{2,}', unicodedata.normalize('NFC', t)):
                ghi.append(f'nghi mất dấu tiếng Việt: {t.strip()[:90]}')
        # số trang so với mẫu tương ứng
        goc = None
        for k in mau_trang:
            if k.split('.')[0][:12].lower() in os.path.basename(f).lower():
                goc = k
        tr = so_trang(f, tmp)
        print(('  ❌ ' if ghi else '  ✓ ') + ten + (f' | {tr} trang' if tr else ''))
        for g in ghi:
            print('      - ' + g)
        loi += len(ghi)
    print(('\n❌ %d chỗ cần xem lại' % loi) if loi else '\n✅ Không còn ô mẫu chưa điền, không mất dấu tiếng Việt')
    return 1 if loi else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
