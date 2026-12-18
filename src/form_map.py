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


def gia_block(name, moc, g1, bac, inc):
    """bac: [(den, gia), ...] các mốc sau mốc đầu, đã sắp tăng dần. [] = chỉ 1 mốc."""
    lines = [name, f'W<={moc}KG: {g1} VND']
    truoc = moc
    for den, gia in bac:
        lines.append(f'Trên {truoc}KG-{den}KG: {gia} VND')
        truoc = den
    lines.append(f'{truoc}KG<W: mỗi KG tiếp theo +{inc} VND' if bac
                 else f'{moc}<W: mỗi KG tiếp theo +{inc} VND')
    return lines


def kg_nguyen(v):
    """Mốc khối lượng cho hồ sơ MỚI: chỉ nhận số nguyên dương (2, 3, 5). 2,5 -> None."""
    s = str(v if v is not None else '').strip()
    if not re.fullmatch(r'\d+', s):
        return None
    n = int(s)
    return n if n > 0 else None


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
    moc = kg_nguyen(p.get('moc'))
    if moc is None:
        err.append(f'Mốc kg đầu "{t(p.get("moc")) or "(trống)"}" phải là số kg nguyên dương '
                   f'(2, 3, 5...). Không nhận kg lẻ như 2,5')
        moc = 2
    inc = num(p.get('tiep_theo'))
    if not inc:
        err.append('Thiếu giá mỗi kg tiếp theo')
    g_hcm, g_tinh = num(p.get('hcm')), num(p.get('tinh'))
    bac_in = list(p.get('bac') or [])
    if not bac_in and t(p.get('moc2')):   # dạng cũ: 1 mốc thêm
        bac_in = [{'den': p.get('moc2'), 'hcm': p.get('hcm2'), 'tinh': p.get('tinh2')}]
    bac_hcm, bac_tinh, truoc = [], [], moc
    for i, b in enumerate(bac_in, start=2):
        den = kg_nguyen(b.get('den'))
        if den is None:
            err.append(f'Mốc giá {i}: "{t(b.get("den")) or "(trống)"}" phải là số kg nguyên dương')
            continue
        if den <= truoc:
            err.append(f'Mốc giá {i} ({den}kg) phải lớn hơn mốc trước ({truoc}kg)')
            continue
        gh, gt = num(b.get('hcm')), num(b.get('tinh'))
        if not gh:
            err.append(f'Mốc giá {i} ({den}kg): thiếu giá HCM - HCM')
        if not gt:
            err.append(f'Mốc giá {i} ({den}kg): thiếu giá HCM - TỈNH')
        if not gh or not gt:
            continue
        bac_hcm.append((den, gh)); bac_tinh.append((den, gt)); truoc = den
    if not g_hcm or not g_tinh:
        err.append('Thiếu giá HCM - HCM hoặc HCM - TỈNH')
    elif not err:
        c['AU'] = '\n'.join(gia_block('HCM - HCM', moc, g_hcm, bac_hcm, inc)
                            + gia_block('HCM - TỈNH', moc, g_tinh, bac_tinh, inc))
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
