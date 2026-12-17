"""Form web -> cột FILE TẠO MÃ, theo đúng quy tắc Bảo đã duyệt. Chỉ ánh xạ, không đụng hợp đồng."""
import datetime as dt, re, unicodedata

DOISOAT = {'02': '02 Lần / Tuần', '03': '03 Lần / Tuần', '05': '05 Lần / Tuần', 'thang': '1 Lần / Tháng'}
HOAN = {'mien': 'Miễn phí chuyển hoàn', '50': '50% (năm mươi phần trăm) cước vận chuyển'}


def unaccent(s):
    s = s.replace('Đ', 'D').replace('đ', 'd')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def t(v):
    return re.sub(r'\s+', ' ', str(v if v is not None else '')).strip()


def num(v):
    """Số TIỀN: bỏ mọi ký tự không phải chữ số (16.000 -> 16000)."""
    s = re.sub(r'[^\d]', '', str(v or ''))
    return int(s) if s else None


def kg(v):
    """KHỐI LƯỢNG: giữ phần thập phân (2,5 -> 2.5), KHÔNG bỏ dấu chấm như số tiền.
    Trả None nếu không đọc được. Số nguyên trả int để ghi '2KG' chứ không phải '2.0KG'."""
    s = re.sub(r'[^\d.]', '', str(v if v is not None else '').strip().replace(',', '.'))
    if s.count('.') > 1 or s in ('', '.'):
        return None
    try:
        x = float(s)
    except ValueError:
        return None
    if x <= 0:
        return None
    return int(x) if x == int(x) else x


def gia_block(name, moc, g1, moc2, g2, inc):
    lines = [name, f'W<={moc}KG: {g1} VND']
    if moc2 and g2:
        lines += [f'Trên {moc}KG-{moc2}KG: {g2} VND', f'{moc2}KG<W: mỗi KG tiếp theo +{inc} VND']
    else:
        lines.append(f'{moc}<W: mỗi KG tiếp theo +{inc} VND')
    return lines


def build(f, today=None):
    """f: dict từ form. Trả về (cols, errors)."""
    err = []
    today = today or dt.date.today()
    loai = f.get('loai')  # canhan | congty | hkd
    canhan = loai == 'canhan'
    c = {}
    s = f.get('sale', {})
    c['B'] = f"{t(s.get('ten')).upper()} - {t(s.get('msnv'))}"
    c['C'] = 'SALE'
    c['D'] = num(s.get('khu')) if t(s.get('khu')).isdigit() else t(s.get('khu'))
    c['E'] = t(s.get('sdt'))
    c['F'] = today.strftime('%d/%m/%Y')
    if t(f.get('crm')):
        c['J'] = t(f.get('crm'))
    c['K'] = t(f.get('doi_thu'))
    c['L'] = 'Chi nhánh - truyền thống'
    c['M'] = t(s.get('bc_tao_ma'))
    c['N'] = t(f.get('bc_lay_hang'))
    c['O'] = 'Khách thương mại điện tử'
    c['P'] = 'Khách mạng xã hội'
    c['Q'] = 'HÀNG HÓA'
    g = f.get('giayto', {})
    if canhan:
        ho_ten = t(g.get('ho_ten')).upper()
        c['R'] = 'Cá nhân'
        c['T'] = t(f.get('ten_shop')).upper() or ho_ten
        c['U'] = ho_ten
        c['V'] = 'Chủ shop'
        c['Y'] = 'Cục Cảnh sát Quản lý hành chính về trật tự xã hội'
        ten_hd = ho_ten
    else:
        c['R'] = 'Công Ty '
        c['T'] = t(g.get('ten_to_chuc'))
        c['U'] = t(g.get('nguoi_dai_dien')).upper()
        c['V'] = t(g.get('chuc_vu')) or ('Chủ hộ' if loai == 'hkd' else '')
        c['Y'] = t(g.get('noi_cap'))
        ten_hd = c['T']
    c['W'] = re.sub(r'\s', '', t(g.get('so')))
    c['X'] = t(g.get('ngay_cap'))
    c['AH'] = t(g.get('dia_chi'))
    if t(g.get('ngay_sinh')):
        c['AA'] = t(g.get('ngay_sinh'))
    if t(g.get('gioi_tinh')):
        c['AB'] = t(g.get('gioi_tinh'))
    lh = f.get('lay_hang', {})
    for col, k in zip(('AC', 'AD', 'AE', 'AF'), ('so_nha', 'duong', 'phuong', 'quan')):
        c[col] = t(lh.get(k))
    # địa chỉ tạm trú (Z): cá nhân = địa chỉ lấy hàng (giống ô AG); công ty / hộ KD không có tạm trú -> ghi địa chỉ trụ sở trên GPKD
    _p = [c[k] for k in ('AC', 'AD', 'AE', 'AF') if c.get(k)]
    c['Z'] = (', '.join(_p) + ', TP. Hồ Chí Minh') if (_p and canhan) else c['AH']
    ten_s = ' '.join(w.capitalize() for w in unaccent(ten_hd).lower().split())
    for a, b in (('Ho Kinh Doanh', 'Ho kinh doanh'), ('Cong Ty', 'Cong ty'), ('Tnhh', 'TNHH'), ('Mtv', 'MTV')):
        ten_s = re.sub(r'\b%s\b' % a, b, ten_s)
    c['S'] = f"{today.strftime('%d%m%y')}/HDCPN - {ten_s} - CN hcm - hcm"
    c['AI'] = re.sub(r'\s', '', t(f.get('sdt')))
    b = f.get('bank', {})
    c['AJ'] = unaccent(t(b.get('chu_tk'))).upper() or unaccent(ten_hd).upper()
    c['AK'] = re.sub(r'\s', '', t(b.get('so_tk')))
    c['AL'] = t(b.get('ngan_hang'))
    c['AM'] = t(f.get('mat_hang'))
    c['AN'] = t(f.get('email'))
    c['AO'] = num(f.get('san_luong'))
    c['AP'] = 'Có COD' if f.get('cod', 'co') == 'co' else 'Không COD'
    c['AQ'] = 'PP_PM'
    c['AR'] = 'Có' if f.get('giao_1_phan', 'co') == 'co' else 'Không'
    c['AS'] = 'EXPRESS'
    c['AT'] = 'ET'
    p = f.get('gia', {})
    moc = kg(p.get('moc')) or 2
    if t(p.get('moc')) and kg(p.get('moc')) is None:
        err.append(f'Mốc kg đầu "{t(p.get("moc"))}" không phải số kg hợp lệ')
    inc = num(p.get('tiep_theo')) or 5000
    g_hcm, g_tinh = num(p.get('hcm')), num(p.get('tinh'))
    moc2 = kg(p.get('moc2'))
    if t(p.get('moc2')) and moc2 is None:
        err.append(f'Mốc kg bậc 2 "{t(p.get("moc2"))}" không phải số kg hợp lệ')
    if moc2 is not None and moc2 <= moc:
        err.append(f'Mốc kg bậc 2 ({moc2}kg) phải lớn hơn mốc kg đầu ({moc}kg)')
        moc2 = None
    if moc2 and not num(p.get('hcm2')):
        err.append('Có bậc giá thứ 2 nhưng thiếu giá HCM - HCM của bậc 2')
    if moc2 and not num(p.get('tinh2')):
        err.append('Có bậc giá thứ 2 nhưng thiếu giá HCM - TỈNH của bậc 2')
    if not moc2 and (num(p.get('hcm2')) or num(p.get('tinh2'))):
        err.append('Có giá bậc 2 nhưng chưa nhập mốc kg bậc 2')
    if not g_hcm or not g_tinh:
        err.append('Thiếu giá HCM - HCM hoặc HCM - TỈNH')
    else:
        c['AU'] = '\n'.join(gia_block('HCM - HCM', moc, g_hcm, moc2, num(p.get('hcm2')), inc)
                            + gia_block('HCM - TỈNH', moc, g_tinh, moc2, num(p.get('tinh2')), inc))
    c['AV'] = 'KHÔNG'
    try:
        c['AW'] = round(float(str(f.get('khai_gia', '1')).replace(',', '.').replace('%', '')) / 100, 6)
    except ValueError:
        err.append('Phí khai giá không phải số')
    c['AX'] = 'Miễn phí phí thu hộ'
    c['AY'] = HOAN.get(f.get('hoan', 'mien'), HOAN['mien'])
    c['AZ'] = DOISOAT.get(f.get('doi_soat', '02'))
    c['BA'] = t(f.get('nguon')) or 'Hội Nhóm MXH'
    for k in [k for k, v in c.items() if v in ('', None)]:
        del c[k]
    return c, err
