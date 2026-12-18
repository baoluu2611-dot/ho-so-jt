# -*- coding: utf-8 -*-
"""Xuất bộ hồ sơ mẫu để OWNER nghiệm thu. CHỈ DÙNG DỮ LIỆU GIẢ, không có hồ sơ khách thật.
Chạy: python3 tools/mau_nghiem_thu.py <thư mục ra>"""
import json, os, shutil, sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, 'src'))
import web_entry as we
import pl as PL

TPL = os.path.join(GOC, 'tpl')
HOM_NAY = '2026-12-17'


def form(loai, **kw):
    f = {'loai': loai, 'ky': 'online', 'khai_gia': '1', 'doi_soat': '02', 'cod': 'co', 'giao_1_phan': 'co',
         'sale': {'ten': 'Nguyen Van A', 'msnv': '12345', 'khu': '3', 'sdt': '0900000000', 'bc_tao_ma': '028Y99'},
         'sdt': '0912345678', 'email': 'khachmau.jt@gmail.com', 'mat_hang': 'Quan ao', 'san_luong': '100',
         'bc_lay_hang': '028Y99', 'doi_thu': 'GHTK', 'hoan': '50',
         'bank': {'chu_tk': '', 'so_tk': '0123456789', 'ngan_hang': 'Vietcombank - Chi nhánh Đông Sài Gòn'},
         'lay_hang': {'so_nha': '12', 'duong': 'Le Loi', 'phuong': 'Ben Nghe', 'quan': 'Quan 1'},
         'gia': {'moc': '2', 'hcm': '20000', 'tinh': '28000', 'tiep_theo': '8800', 'bac': []}}
    if loai == 'canhan':
        f['ten_shop'] = 'Shop Mau'
        f['giayto'] = {'ho_ten': 'Nguyen Thi Mau', 'so': '079300000001', 'ngay_cap': '01/03/2022',
                       'noi_cap': 'Cục Cảnh sát quản lý hành chính về trật tự xã hội',
                       'het_han': '01/03/2042', 'ngay_sinh': '15/05/1995', 'gioi_tinh': 'Nữ',
                       'dia_chi': '10 Duong B, Phuong C, TP HCM'}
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


GIA_1MOC = {'moc': '2', 'hcm': '16000', 'tinh': '16000', 'tiep_theo': '5000', 'bac': []}
GIA_3MOC = {'moc': '2', 'hcm': '16000', 'tinh': '16000', 'tiep_theo': '5000',
            'bac': [{'den': '5', 'hcm': '25000', 'tinh': '25000'},
                    {'den': '10', 'hcm': '30000', 'tinh': '35000'}]}

HO_SO = [
    ('1 - CA NHAN', form('canhan')),
    ('2 - HO KINH DOANH (ky giay)', form('hkd', ky='tay', hoan='mien')),
    ('3 - CONG TY', form('congty')),
    ('4 - KHACH NHIEU MOC GIA (2kg 16k, 5kg 25k, 10kg 30k)', form('congty', gia=GIA_3MOC)),
    ('5 - KHACH 1 MOC GIA (de lam phu luc doi gia)', form('congty', gia=GIA_1MOC)),
]


def au(moc, hcm, tinh, inc, bac):
    """Dựng cột bảng giá y như web dựng, để làm phụ lục đổi giá."""
    import form_map as fm
    return '\n'.join(fm.gia_block('HCM - HCM', moc, hcm, [(b['den'], b['hcm']) for b in bac], inc)
                     + fm.gia_block('HCM - TỈNH', moc, tinh, [(b['den'], b['tinh']) for b in bac], inc))


def main(out):
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    xlsx = {}
    for ten, f in HO_SO:
        d = os.path.join(out, ten)
        r = json.loads(we.chay(json.dumps(f), json.dumps({}), TPL, d, HOM_NAY))
        print(('OK   ' if r.get('ok') else 'LỖI  ') + ten,
              '' if r.get('ok') else (r.get('errors') or r.get('summary', '')[:300]))
        for x in os.listdir(d):
            if x.lower().endswith('.xlsx'):
                xlsx[ten] = os.path.join(d, x)

    # Phụ lục C: 2kg 16.000 -> 2kg 16.000 + mốc 3kg 17.000 (ca OWNER yêu cầu xem)
    goc = xlsx.get('5 - KHACH 1 MOC GIA (de lam phu luc doi gia)')
    if goc:
        cu = json.loads(PL.doc_file_cu(goc))
        if not cu.get('ok'):
            print('LỖI  đọc file tạo mã để làm phụ lục:', cu.get('error'))
            return
        moi_au = au('2', '16000', '16000', '5000', [{'den': '3', 'hcm': '17000', 'tinh': '17000'}])
        d = os.path.join(out, '6 - PHU LUC C doi gia (them moc 3kg 17k)')
        q = {'sale': {'ten': 'Nguyen Van A', 'msnv': '12345', 'khu': '3', 'sdt': '0900000000'},
             'ma_kh': '028LC33021', 'ngay': '17/12/2026', 'loai_doi': ['PLC'], 'ky': 'online',
             'hien_tai': cu['hien_tai'], 'hd_no': cu['hd_no'], 'da_co': [], 'sheet': cu['sheet'],
             'dong_hd': cu['dong_hd'], 'moi': {'AU': moi_au}}
        r = json.loads(PL.chay_pl(json.dumps(q), json.dumps({}), goc, TPL, d, HOM_NAY))
        print(('OK   ' if r.get('ok') else 'LỖI  ') + '6 - PHU LUC C doi gia (them moc 3kg 17k)',
              '' if r.get('ok') else (r.get('errors') or r.get('summary', '')[:300]))


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(GOC, 'mau-nghiem-thu'))
