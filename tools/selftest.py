#!/usr/bin/env python3
"""Tự kiểm thử bộ tạo file (chạy ngoài trình duyệt, dùng đúng mã + mẫu trong bundle.json).

    python3 tools/selftest.py        # 2 lượt: bộ tạo file gốc, rồi "như trên web"
    python3 tools/selftest.py web    # chỉ lượt có áp các bản vá trong index.html

Mỗi ca: tạo hồ sơ -> kiểm tra đủ file, không lỗi, và số liệu giữa các file khớp nhau
(bảng cước/phí trên Phiếu OA phải giống hệt hợp đồng / PLC).
"""
import base64, contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, zipfile
from lxml import etree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
GIA_1MOC = {'moc': '2', 'hcm': '20000', 'tinh': '25000', 'tiep_theo': '8000'}
GIA_2MOC = {'moc': '2', 'hcm': '16000', 'tinh': '16000', 'moc2': '5',
            'hcm2': '25000', 'tinh2': '25000', 'tiep_theo': '5000'}
loi, so_ca = [], 0


def giai_nen(dst):
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(json.load(open(os.path.join(ROOT, 'bundle.json')))['b64'])))
    z.extractall(dst)
    return dst


def _go_escape(s):
    out, i = [], 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s):
            out.append({'n': '\n', 't': '\t', 'r': '\r', '"': '"', '\\': '\\', "'": "'", '/': '/'}
                       .get(s[i + 1], '\\' + s[i + 1])); i += 2
        else:
            out.append(s[i]); i += 1
    return ''.join(out)


def va_nhu_web():
    """Chạy đúng các đoạn Python mà index.html nạp thêm vào bộ tạo file khi web khởi động."""
    html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    dau, cuoi = html.index('function engine(){'), html.index('st("sẵn sàng")')
    html, moc, n = html[dau:cuoi], 'py.runPython("', 0
    i = html.find(moc)
    while i != -1:
        j, k = i + len(moc), i + len(moc)
        while k < len(html):
            if html[k] == '\\':
                k += 2; continue
            if html[k] == '"':
                break
            k += 1
        exec(compile(_go_escape(html[j:k]), f'index.html#{n}', 'exec'), {}); n += 1
        i = html.find(moc, k)
    return n


def chu(path, loc=None):
    r = etree.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    out = []
    for t in r.iter(W + 'tbl'):
        s = ''.join(x.text or '' for x in t.iter(W + 't'))
        if loc is None or loc in s:
            out.append(re.sub(r'\s+', ' ', s).strip())
    return out


def bang_cuoc(path):
    """Các dòng của bảng cước (dòng -> danh sách ô), để kiểm đủ bậc giá và đúng số cột."""
    r = etree.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    for t in r.iter(W + 'tbl'):
        if 'Khối lượng' not in ''.join(x.text or '' for x in t.iter(W + 't')):
            continue
        rows = []
        for tr in t.findall(W + 'tr'):
            rows.append([re.sub(r'\s+', ' ', ''.join(x.text or '' for x in tc.iter(W + 't'))).strip()
                         for tc in tr.findall(W + 'tc')])
        return rows
    return []


def toan_van(path):
    r = etree.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    return re.sub(r'\s+', ' ', ''.join(t.text or '' for t in r.iter(W + 't')))


def form(loai, **kw):
    f = {'loai': loai, 'ky': 'online', 'khai_gia': '1', 'doi_soat': '02', 'cod': 'co', 'giao_1_phan': 'co',
         'sale': {'ten': 'Nguyen Van A', 'msnv': '12345', 'khu': '3', 'sdt': '0900000000', 'bc_tao_ma': '028Y99'},
         'sdt': '0912345678', 'email': 'khachmau.jt@gmail.com', 'mat_hang': 'Quan ao', 'san_luong': '100',
         'bc_lay_hang': '028Y99', 'doi_thu': 'GHTK', 'hoan': '50',
         'bank': {'chu_tk': '', 'so_tk': '0123456789', 'ngan_hang': 'Vietcombank - Chi nhánh Đông Sài Gòn'},
         'lay_hang': {'so_nha': '12', 'duong': 'Le Loi', 'phuong': 'Ben Nghe', 'quan': 'Quan 1'},
         'gia': dict(GIA_1MOC)}
    if loai == 'canhan':
        f['ten_shop'] = 'Hoa Shop'
        f['giayto'] = {'ho_ten': 'Nguyen Thi Hoa', 'so': '079300012345', 'ngay_cap': '01/01/2022',
                       'noi_cap': 'Cục Cảnh sát Quản lý hành chính về trật tự xã hội', 'ngay_sinh': '01/01/1990',
                       'gioi_tinh': 'Nữ', 'dia_chi': '12 Le Loi, Ben Nghe, TP HCM', 'ngay_het_han': '01/01/2040'}
    else:
        ten = 'Ho Kinh Doanh Mau' if loai == 'hkd' else 'Cong ty TNHH Mau'
        f['giayto'] = {'ten_to_chuc': ten, 'nguoi_dai_dien': 'Tran Van B',
                       'chuc_vu': 'Chủ hộ kinh doanh' if loai == 'hkd' else 'Giam doc',
                       'so': '0315248195', 'ngay_cap': '29/08/2018',
                       'noi_cap': 'SỞ TÀI CHÍNH THÀNH PHỐ HỒ CHÍ MINH',
                       'dia_chi': '1 Duong A, Phuong B, TP HCM', 'ngay_sinh': '', 'gioi_tinh': ''}
    for k, v in kw.items():
        f[k] = dict(f[k], **v) if isinstance(v, dict) and isinstance(f.get(k), dict) else v
    return f


def check(ten, dieu_kien, mo_ta):
    if not dieu_kien:
        loi.append(f'{ten}: {mo_ta}')
    return bool(dieu_kien)


def doi_chieu_oa(ten, thu_muc, nguon):
    """Phiếu OA phải có bảng cước + bảng phí giống hệt hợp đồng / PLC."""
    oa = [p for p in os.listdir(thu_muc) if p.startswith('PHIEU OA')]
    if not check(ten, len(oa) == 1, f'phải có đúng 1 Phiếu OA, đang có {len(oa)}'):
        return
    p_oa = os.path.join(thu_muc, oa[0])
    for khoa in ('Khối lượng', 'Tên dịch vụ'):
        a, b = chu(nguon, khoa), chu(p_oa, khoa)
        check(ten, len(b) == 1, f'Phiếu OA phải còn 1 bảng "{khoa}", đang có {len(b)}')
        check(ten, a and b and a[0] == b[0], f'bảng "{khoa}" trên Phiếu OA khác hợp đồng')


def ca_hop_dong(we, tpl, out, ten, f, cho_doi):
    global so_ca; so_ca += 1
    thu_muc = os.path.join(out, re.sub(r'\W+', '_', ten))
    with contextlib.redirect_stdout(io.StringIO()):
        r = json.loads(we.chay(json.dumps(f), json.dumps({}), tpl, thu_muc, '2026-12-17'))
    if not check(ten, r.get('ok'), f'tạo file lỗi: {r.get("errors") or r.get("summary", "")[:300]}'):
        return None
    ds = sorted(os.listdir(thu_muc))
    check(ten, sum(x.endswith('.xlsx') for x in ds) == 1, 'thiếu file tạo mã')
    hd = [x for x in ds if x.endswith('.docx') and not x.startswith('PHIEU OA')]
    check(ten, len(hd) == 1, f'phải có đúng 1 hợp đồng, đang có {hd}')
    if hd:
        doi_chieu_oa(ten, thu_muc, os.path.join(thu_muc, hd[0]))
        t = toan_van(os.path.join(thu_muc, hd[0]))
        check(ten, '- Chi nhánh - Chi nhánh' not in t and not t.rstrip().endswith('- Chi nhánh'),
              'tên ngân hàng bị lặp chữ "Chi nhánh"')
        for mong in cho_doi:
            check(ten, mong in t, f'hợp đồng thiếu nội dung: {mong}')
    return os.path.join(thu_muc, [x for x in ds if x.endswith('.xlsx')][0])


def ca_phu_luc(pl, fm, tpl, out, ten, xlsx, loai_doi, moi, ky='online', cho_loi=None,
               bang_mong=None, giu_nguyen=None):
    global so_ca; so_ca += 1
    cu = json.loads(pl.doc_file_cu(xlsx))
    if not check(ten, cu.get('ok'), f'không đọc được file tạo mã: {cu.get("error")}'):
        return
    thu_muc = os.path.join(out, re.sub(r'\W+', '_', ten))
    q = {'sale': {'ten': 'Nguyen Van A', 'msnv': '12345', 'khu': '3', 'sdt': '0900000000'},
         'ma_kh': '028LC33021', 'ngay': '17/12/2026', 'loai_doi': loai_doi, 'ky': ky,
         'hien_tai': cu['hien_tai'], 'hd_no': cu['hd_no'], 'da_co': [], 'sheet': cu['sheet'],
         'dong_hd': cu['dong_hd'], 'moi': moi}
    with contextlib.redirect_stdout(io.StringIO()):
        r = json.loads(pl.chay_pl(json.dumps(q), json.dumps({}), xlsx, tpl, thu_muc, '2026-12-17'))
    if cho_loi:
        check(ten, any(cho_loi in x for x in (r.get('errors') or [])),
              f'phải báo lỗi "{cho_loi}", thực tế: {r.get("errors")}')
        return
    if not check(ten, r.get('ok'), f'tạo phụ lục lỗi: {r.get("errors") or r.get("summary", "")[:300]}'):
        return
    for tag in loai_doi:
        co = [x for x in os.listdir(thu_muc) if x.startswith(tag + ' -')]
        check(ten, len(co) == 1, f'thiếu file {tag}')
    if 'PLC' in loai_doi:
        plc = [x for x in os.listdir(thu_muc) if x.startswith('PLC -')]
        if plc:
            doi_chieu_oa(ten, thu_muc, os.path.join(thu_muc, plc[0]))
            if bang_mong:
                thuc = bang_cuoc(os.path.join(thu_muc, plc[0]))
                check(ten, thuc == bang_mong, f'bảng cước PLC sai bậc giá.\n     mong: {bang_mong}\n     thực: {thuc}')
            for mong in (giu_nguyen or []):
                check(ten, mong in toan_van(os.path.join(thu_muc, plc[0])),
                      f'PLC mất nội dung cố định: {mong}')
    else:
        check(ten, not [x for x in os.listdir(thu_muc) if x.startswith('PHIEU OA')],
              'PLA/PLB không kèm Phiếu OA (lấy phiếu OA cũ trên hệ thống)')
    if ky == 'tay':
        # kiểm TỪNG phụ lục đã tạo, không lấy file .docx đầu tiên (có thể trúng PHIEU OA)
        for tag in loai_doi:
            for f in sorted(x for x in os.listdir(thu_muc) if x.startswith(tag + ' -') and x.endswith('.docx')):
                check(ten, 'CHEN KECHAO' in toan_van(os.path.join(thu_muc, f)),
                      f'ký tay: {f} thiếu tên người ký J&T')


def main():
    voi_web = 'web' in sys.argv
    tmp = tempfile.mkdtemp(prefix='jt-selftest-')
    app, out = giai_nen(os.path.join(tmp, 'app')), os.path.join(tmp, 'out')
    sys.path.insert(0, app)
    import web_entry as we, pl, build_from_excel as bfe, form_map as fm
    print(('— Lượt 2: BỘ TẠO FILE + %d bản vá của index.html (giống hệt trên web)' % va_nhu_web())
          if voi_web else '— Lượt 1: bộ tạo file trong bundle.json')
    tpl = os.path.join(app, 'tpl')
    hoan50 = '50% (năm mươi phần trăm) cước vận chuyển'

    x_cn = ca_hop_dong(we, tpl, out, 'HĐ cá nhân (ký online, 1 mốc, hoàn 50%)',
                       form('canhan'), ['0912345678', hoan50, '01% (một phần trăm)'])
    x_hkd = ca_hop_dong(we, tpl, out, 'HĐ hộ kinh doanh (ký tay, 2 mốc giá, hoàn miễn phí)',
                        form('hkd', ky='tay', hoan='mien', gia=GIA_2MOC), ['Ho Kinh Doanh Mau'])
    x_ct = ca_hop_dong(we, tpl, out, 'HĐ công ty (ký online, khai giá 0.5%, đối soát 1 lần/tháng)',
                       form('congty', khai_gia='0.5', doi_soat='thang'),
                       ['Cong ty TNHH Mau', '5% (không', 'năm phần trăm)'])
    ca_hop_dong(we, tpl, out, 'HĐ công ty (ký tay, đối soát 05 lần/tuần)',
                form('congty', ky='tay', doi_soat='05'), ['CHEN KECHAO'])
    ca_hop_dong(we, tpl, out, 'HĐ cá nhân (sale gõ tắt tên ngân hàng + chi nhánh HCM)',
                form('canhan', bank={'ngan_hang': 'NH TMCP Tien Phong CN HCM'}),
                ['Ngân hàng: TMCP Tien Phong - Chi nhánh Hồ Chí Minh'])

    if x_cn:
        ca_phu_luc(pl, fm, tpl, out, 'PLA cá nhân (đổi SĐT, email)', x_cn, ['PLA'],
                   {'AI': '0987654321', 'AN': 'moimau.jt@gmail.com'})
        ca_phu_luc(pl, fm, tpl, out, 'PLB cá nhân (đổi lịch đối soát)', x_cn, ['PLB'],
                   {'AZ': fm.DOISOAT['03']})
        ca_phu_luc(pl, fm, tpl, out, 'PLC cá nhân (đổi giá)', x_cn, ['PLC'],
                   {'AU': 'HCM - HCM\nW<=2KG: 21000 VND\n2<W: mỗi KG tiếp theo +8000 VND\n'
                          'HCM - TỈNH\nW<=2KG: 26000 VND\n2<W: mỗi KG tiếp theo +8000 VND'})
    if x_ct:
        ca_phu_luc(pl, fm, tpl, out, 'PLA+PLB+PLC công ty (ký tay, đổi giá + phí hoàn)', x_ct,
                   ['PLA', 'PLB', 'PLC'],
                   {'AI': '0987654321', 'AZ': fm.DOISOAT['05'],
                    'AU': 'HCM - HCM\nW<=2KG: 22000 VND\n2<W: mỗi KG tiếp theo +9000 VND\n'
                          'HCM - TỈNH\nW<=2KG: 22000 VND\n2<W: mỗi KG tiếp theo +9000 VND',
                    'AY': 'Miễn phí chuyển hoàn'}, ky='tay')
        # PLC giá nhiều bậc: mẫu chỉ in sẵn 2 dòng -> chép thêm dòng, KHÔNG được mất bậc giá
        ca_phu_luc(pl, fm, tpl, out, 'PLC giá 3 bậc (chép thêm dòng bảng cước)', x_ct, ['PLC'],
                   {'AU': 'HCM - HCM\nW<=2KG: 22000 VND\nTrên 2KG-5KG: 30000 VND\n'
                          '5KG<W: mỗi KG tiếp theo +9000 VND\nHCM - TỈNH\nW<=2KG: 22000 VND\n'
                          'Trên 2KG-5KG: 30000 VND\n5KG<W: mỗi KG tiếp theo +9000 VND'},
                   bang_mong=[['Khối lượng', 'Nội tỉnh', 'Nội miền', 'Cận miền', 'Liên miền'],
                              ['Dưới hoặc bằng 2Kg', '22.000', '22.000', '22.000', '22.000'],
                              ['Trên 2Kg đến 5Kg', '30.000', '30.000', '30.000', '30.000'],
                              ['Trên 5Kg, mỗi 1Kg tiếp theo', '9.000', '9.000', '9.000', '9.000']],
                   giu_nguyen=['Trong đó'])
        # PLC giá 2,5kg: mốc kg thập phân không được biến thành 25kg
        ca_phu_luc(pl, fm, tpl, out, 'PLC mốc 2,5kg (số thập phân)', x_ct, ['PLC'],
                   {'AU': 'HCM - HCM\nW<=2.5KG: 21000 VND\n2.5<W: mỗi KG tiếp theo +9000 VND\n'
                          'HCM - TỈNH\nW<=2.5KG: 21000 VND\n2.5<W: mỗi KG tiếp theo +9000 VND'},
                   bang_mong=[['Khối lượng', 'Nội tỉnh', 'Nội miền', 'Cận miền', 'Liên miền'],
                              ['Dưới hoặc bằng 2.5Kg', '21.000', '21.000', '21.000', '21.000'],
                              ['Trên 2.5Kg, mỗi 1Kg tiếp theo', '9.000', '9.000', '9.000', '9.000']])
    if x_hkd:
        ca_phu_luc(pl, fm, tpl, out, 'PLA hộ kinh doanh (đổi tài khoản ngân hàng)', x_hkd, ['PLA'],
                   {'AJ': 'HO KINH DOANH MAU', 'AK': '999888777', 'AL': 'Techcombank - Chi nhánh Hồ Chí Minh'})

    print(f'  {len(loi)} lỗi' if loi else f'  {so_ca} ca: đạt hết')
    for x in loi:
        print('   -', x)
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if loi else 0)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        main()
    else:
        ma = 0
        for luot in ('goc', 'web'):
            ma |= subprocess.run([sys.executable, '-I', os.path.abspath(__file__), luot]).returncode
        print('✅ Đạt cả 2 lượt.' if ma == 0 else '❌ Còn lỗi.')
        sys.exit(ma)
