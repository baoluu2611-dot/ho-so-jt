#!/usr/bin/env python3
"""Đọc dòng khách trong "MẪU FILE TẠO MÃ.xlsx" -> sinh bộ hợp đồng từ mẫu gốc.

    python3 build_from_excel.py <file_tao_ma.xlsx> <thu_muc_mau> <thu_muc_ket_qua> [--row N ...]

Thư mục mẫu: chứa "Cá nhân/" và "Tổ chức/" như thư mục MẪU HD CPN của Team hợp đồng.
Mỗi dòng (bỏ qua các dòng "DÒNG MẪU"):
  - Số HĐ không có tiền tố   -> Hợp đồng L2 + Phiếu OA
  - Số HĐ bắt đầu "PLA-"     -> Phụ lục A (điều chỉnh thông tin)
  - Số HĐ bắt đầu "PLB-"     -> Phụ lục B (điều chỉnh ngày đối soát)
  - Số HĐ bắt đầu "PLC-"     -> Phụ lục C (điều chỉnh phí) + Phiếu OA
Dòng nào có LỖI chặn -> không sinh file, ghi lý do vào báo cáo.
"""
import datetime as dt, json, os, re, subprocess, sys, unicodedata
import openpyxl
from openpyxl.utils import column_index_from_string as ci

HERE = os.path.dirname(os.path.abspath(__file__))
FILL = os.path.join(HERE, 'fill_contract.py')
TPL = {'HD': 'L2_ HD CPN khách hàng khu vực.docx',
       'PLA': 'Cap 2 - PLA_Dieu chinh thong tin.docx',
       'PLB': 'Cap 2 - PLB _Dieu chinh quy trinh thanh toan.docx',
       'PLC': 'Cap 2 - PLC_Dieu chinh phi dich vu.docx',
       'OA': 'PHIEU_OA.docx'}
DOISOAT = {'02': '02 ngày/tuần vào Thứ ba, Thứ năm',
           '03': '03 ngày/tuần vào Thứ hai, Thứ tư và Thứ sáu',
           '05': 'Mỗi ngày/tuần từ Thứ hai đến Thứ sáu',
           'THANG': '01 tháng 01 lần vào ngày cuối cùng của tháng'}
HOAN_50 = '50% (năm mươi phần trăm) cước vận chuyển.'


def unaccent(s):
    s = s.replace('Đ', 'D').replace('đ', 'd')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def fmt_date(v):
    if v is None or v == '':
        return None
    if isinstance(v, (int, float)):
        v = dt.datetime(1899, 12, 30) + dt.timedelta(days=float(v))
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime('%d/%m/%Y')
    return str(v).strip()


def clean(v):
    if v is None:
        return ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r'\s+', ' ', str(v)).strip()


def money(n):
    return f'{int(n):,}'.replace(',', '.')


def _kg(s):
    """Mốc kg trong bảng cước: '2' -> 2, '2.5' -> 2.5 (số nguyên giữ là int để in '2Kg')."""
    try:
        x = float(str(s).replace(',', '.').strip('.'))
    except ValueError:
        return None
    if x <= 0:
        return None
    return int(x) if x == int(x) else x


def parse_cuoc(text):
    """Đọc cột cước -> {zone: {'tiers': [(tu_kg, den_kg, gia), ...], 'inc': gia_moi_kg}} cho 4 vùng.
    Hỗ trợ: W<=2KG: 16000 / 2KG-5KG: 22000 / 5KG<W: mỗi KG tiếp theo +5000 (1 hoặc nhiều bậc)."""
    t = unaccent(text or '').upper().replace(' ', '')
    t = re.sub(r'(\d)\.(\d{3})', r'\1\2', t)
    blocks = re.split(r'(HCM-HCM|HCM-TINH|NOITINH|NOIMIEN|CANMIEN|LIENMIEN|TOANQUOC)', t)
    found = {}
    for i in range(1, len(blocks), 2):
        body = blocks[i + 1]
        a = re.search(r'W?<=([\d.,]+)KG:?(\d+)', body)
        mids = re.findall(r'([\d.,]+)KG?-([\d.,]+)KG:?(\d+)', body)
        b = re.search(r'TIEPTHEO:?\+?(\d+)', body)
        if a and b:
            tiers = [(0, _kg(a.group(1)), int(a.group(2)))] + [(_kg(x), _kg(y), int(p)) for x, y, p in mids]
            if any(lo is None or hi is None for lo, hi, _ in tiers):
                continue        # mốc kg không đọc được -> coi như thiếu vùng, báo lỗi ở ngoài
            if (blocks[i] in found or int(b.group(1)) <= 0 or
                    any(hi <= lo or price <= 0 or (j and lo != tiers[j-1][1])
                        for j, (lo, hi, price) in enumerate(tiers))):
                return None, ['Mốc giá bị trùng, gián đoạn hoặc giá không hợp lệ']
            tail = re.search(r'([\d.,]+)(?:KG)?<W', body)
            if tail and _kg(tail.group(1)) != tiers[-1][1]:
                return None, ['Mốc tính kg tiếp theo khác mốc cuối']
            found[blocks[i]] = {'tiers': tiers, 'inc': int(b.group(1))}
    if 'TOANQUOC' in found:
        for k in ('NOITINH', 'NOIMIEN', 'CANMIEN', 'LIENMIEN'):
            found.setdefault(k, found['TOANQUOC'])
    zones = ['Nội tỉnh', 'Nội miền', 'Cận miền', 'Liên miền']
    keys = {'NOITINH': 0, 'NOIMIEN': 1, 'CANMIEN': 2, 'LIENMIEN': 3}
    out, notes = {}, []
    for k, idx in keys.items():
        if k in found:
            out[zones[idx]] = found[k]
    if 'HCM-HCM' in found and 'Nội tỉnh' not in out:
        out['Nội tỉnh'] = found['HCM-HCM']
    if 'HCM-TINH' in found:
        for z in zones[1:]:
            out.setdefault(z, found['HCM-TINH'])
        notes.append('HCM - TỈNH áp cho Nội miền, Cận miền, Liên miền.')
    if len(out) != 4:
        return None, notes
    shapes = {tuple((lo, hi) for lo, hi, _ in v['tiers']) for v in out.values()}
    if len(shapes) > 1:
        return None, ['Các vùng có mốc kg khác nhau — bảng cước hợp đồng chỉ có 1 cột mốc chung']
    shape = shapes.pop()
    if shape != ((0, 2),):
        notes.append('Mốc kg khác mẫu (2kg) -> đã sửa nhãn dòng bảng cước: '
                     + ' | '.join(tier_labels(shape)) + '. Team HĐ cần chấp nhận.')
    out['_shape'] = shape
    return out, notes


def pct_text(w):
    """0.005 -> '0,5% (không phẩy năm phần trăm)'. Hỗ trợ 0 - 0,9% và số nguyên 1-5%."""
    so = ['không', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín']
    p = round(w * 100, 2)
    if p == int(p) and 0 <= p <= 5:
        return f'{int(p):02d}% ({so[int(p)]} phần trăm)' if p else '0% (không phần trăm)'
    if 0 < p < 1 and round(p * 10) == p * 10:
        d = int(round(p * 10))
        return f'0,{d}% (không phẩy {so[d]} phần trăm)'
    return None


def _skg(x):
    """Số kg viết theo kiểu Việt Nam: 2 -> '2', 2.5 -> '2,5'."""
    return f'{x:g}'.replace('.', ',')


def loi_email(e):
    """Email khách: nhận gmail và email tên miền riêng của doanh nghiệp; chỉ 1 địa chỉ. Trả câu báo lỗi hoặc None."""
    m = re.fullmatch(r'[A-Za-z0-9._%+-]+@((?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,})', e)
    if not m:
        return f'Email "{e}" không đúng: chỉ ghi 1 địa chỉ, vd ten@gmail.com hoặc ten@congty.vn'
    mien = m.group(1).lower()
    if mien != 'gmail.com' and re.match(r'(gmail|gmai|gmial|gamil|gmal|gmail)\.', mien):
        return f'Email "{e}" có vẻ gõ sai đuôi, phải là @gmail.com'
    return None


def tier_labels(shape):
    labels = []
    for lo, hi in shape:
        labels.append(f'Dưới hoặc bằng {_skg(hi)}Kg' if lo == 0 else f'Trên {_skg(lo)}Kg đến {_skg(hi)}Kg')
    labels.append(f'Trên {_skg(shape[-1][1])}Kg, mỗi 1Kg tiếp theo')
    return labels


def read_rows(xlsx, only_rows=None):
    wb = openpyxl.load_workbook(xlsx, data_only=False)
    rows = []
    for name, header_row in (('MẪU HĐ', 1), ('MẪU PHỤ LỤC ', 3)):
        if name not in wb.sheetnames:
            continue
        ws = wb[name]
        for r in range(header_row + 1, ws.max_row + 1):
            g = lambda col: ws.cell(r, ci(col)).value
            label = clean(g('A')).upper()
            if label.startswith('DÒNG MẪU') or not clean(g('S')):
                continue
            if only_rows and (ws.title.strip(), r) not in only_rows and r not in [x[1] for x in only_rows]:
                continue
            rows.append((ws.title.strip(), r, {c: g(c) for c in
                         ['F', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'AH', 'AI', 'AJ', 'AK', 'AL',
                          'AN', 'AU', 'AV', 'AW', 'AX', 'AY', 'AZ']}))
    return rows


def check(d, kind):
    """Trả về (lỗi_chặn, cảnh_báo)."""
    err, warn = [], []
    canhan = unaccent(clean(d['R'])).upper().startswith('CA NHAN')
    need = {'HD': ['F', 'R', 'S', 'T', 'U', 'W', 'X', 'Y', 'AH', 'AI', 'AJ', 'AK', 'AL', 'AN', 'AU', 'AX', 'AY', 'AZ'],
            'PLB': ['F', 'S', 'AZ'], 'PLC': ['F', 'S', 'T', 'AU', 'AX', 'AY'], 'PLA': ['F', 'S']}[kind]
    if not canhan and kind in ('HD',):
        need = need + ['V']
    names = {'F': 'Ngày xin mở HĐ', 'R': 'Công ty hay cá nhân', 'S': 'Số HĐ', 'T': 'Tên shop/Công ty',
             'U': 'Tên người đại diện', 'V': 'Chức vụ', 'W': 'MST/CCCD', 'X': 'Ngày cấp', 'Y': 'Nơi cấp',
             'AH': 'Địa chỉ thường trú/trụ sở', 'AI': 'SĐT', 'AJ': 'Chủ TK', 'AK': 'Số TK', 'AL': 'Ngân hàng',
             'AN': 'Email', 'AU': 'Cước vận chuyển', 'AX': 'Phí thu hộ', 'AY': 'Phí chuyển hoàn', 'AZ': 'Đối soát'}
    for c in need:
        if not clean(d[c]):
            err.append(f'Thiếu {names[c]} (cột {c})')
    s = clean(d['S'])
    if 'ddmmyy' in s.lower() or '[' in s:
        err.append('Số HĐ (cột S) còn để mẫu "ddmmyy/[Tên KH]" — chưa điền số thật')
    if clean(d['AI']) and not re.fullmatch(r'0\d{9}', clean(d['AI']).replace(' ', '')):
        err.append(f'SĐT "{clean(d["AI"])}" không đúng 10 số')
    if clean(d['AN']):
        e = clean(d['AN'])
        loi = loi_email(e)
        if loi:
            err.append(loi)
    if kind == 'HD' and canhan and clean(d['W']) and not re.fullmatch(r'\d{12}', clean(d['W'])):
        err.append(f'Số CCCD "{clean(d["W"])}" phải là 12 số của căn cước gắn chip '
                   f'(không dùng CMND 9 số hoặc CCCD cũ)')
    aj = clean(d['AJ'])
    if aj and aj != unaccent(aj).upper():
        err.append(f'Chủ TK "{aj}" phải VIẾT HOA, KHÔNG DẤU')
    if kind == 'HD' and canhan and aj and clean(d['U']) and unaccent(clean(d['U'])).upper() != aj:
        err.append(f'Chủ TK "{aj}" khác tên người đại diện "{clean(d["U"])}" (KH cá nhân phải cùng 1 người)')
    if kind in ('HD', 'PLC'):
        if clean(d['AX']) and unaccent(clean(d['AX'])).upper() != 'MIEN PHI PHI THU HO':
            err.append(f'Phí thu hộ "{clean(d["AX"])}": mẫu HĐ chỉ có dòng "Miễn phí" — cần Team HĐ duyệt câu chữ, không tự viết')
        if clean(d['AV']) and clean(d['AV']).upper() not in ('KHÔNG', 'KHONG'):
            err.append('Có chiết khấu (cột AV): cần ghi rõ số ngày rà soát, đơn/ngày cam kết, % chiết khấu — tạm chặn')
        w = d['AW']
        if w not in (None, '') and abs(float(w) - 0.01) > 1e-9:
            if pct_text(float(w)) and kind in ('HD', 'PLC'):
                warn.append(f'Phí khai giá {float(w)*100:g}% (mẫu 01%) -> đã sửa ô phí khai giá. Cần có duyệt giá của TPKD đính kèm.')
            else:
                err.append(f'Phí bảo hiểm {w}: chưa hỗ trợ — cần Team HĐ duyệt câu chữ')
        if clean(d['AU']):
            cuoc, notes = parse_cuoc(clean(d['AU']))
            if cuoc:
                le = sorted({x for lo, hi in cuoc['_shape'] for x in (lo, hi) if x and x != int(x)})
                if le:
                    warn.append('Bảng giá của khách có mốc kg lẻ (' + ', '.join(_skg(x) + 'kg' for x in le)
                                + '). Web giữ nguyên y như hồ sơ cũ, không tự làm tròn. '
                                  'Hồ sơ mới chỉ nhận mốc kg nguyên.')
            if not cuoc:
                err.append('Không đọc được bảng cước (cột AU). Ghi theo dạng: "HCM - HCM W<=2KG: 20.000 VND / 2<W: mỗi KG tiếp theo +8.000 VND / HCM - TỈNH ..." hoặc theo 4 vùng NỘI TỈNH/NỘI MIỀN/CẬN MIỀN/LIÊN MIỀN')
            warn += notes
    if clean(d['AZ']) and doisoat_key(clean(d['AZ'])) is None:
        err.append(f'Lịch đối soát "{clean(d["AZ"])}" không thuộc 02/03/05 lần/tuần hoặc 1 lần/tháng')
    if clean(d['AY']) and hoan_key(clean(d['AY'])) is None:
        err.append(f'Phí chuyển hoàn "{clean(d["AY"])}" không phải "Miễn phí" hoặc "50%"')
    return err, warn


def doisoat_key(v):
    u = unaccent(v).upper()
    if 'THANG' in u:
        return 'THANG'
    m = re.search(r'0?([235])\s*LAN', u)
    return {'2': '02', '3': '03', '5': '05'}.get(m.group(1)) if m else None


def hoan_key(v):
    u = unaccent(v).upper()
    return 'MIEN' if 'MIEN PHI' in u else ('50' if '50%' in u else None)


def header_ops(d, hd_no, bracket):
    no_ph = ('[ddmmyy]' if bracket else 'ddmmyy') + '/HDCPN – [Tên KH] – [Tên CN] – [Tên Tỉnh]'
    return [{'op': 'choose', 'anchor': no_ph, 'old': no_ph, 'new': hd_no},
            {'op': 'slots', 'anchor': 'được ký vào ngày [' if bracket else 'Hôm nay, ngày [', 'values': [fmt_date(d['F'])]}]


def ten_ngan_hang(s):
    """Ô ngân hàng trên mẫu đã có sẵn chữ "Ngân hàng" -> bỏ chữ "Ngân hàng"/"NH" sale gõ ở đầu
    ("Ngân Hàng TMCP Tiên Phong" -> "TMCP Tiên Phong"); chi nhánh TP.HCM ghi thống nhất
    "- Chi nhánh Hồ Chí Minh" như cách Team hợp đồng ghi."""
    if not isinstance(s, str) or not s.strip():
        return s
    s = unicodedata.normalize('NFC', s)
    t = re.sub(r'^\s*(?:ng[aâ]n\s*h[aà]ng|nh)(?=[\s.:,\-]|$)[\s.:,\-]*', '', s, flags=re.I)
    t = t if t.strip() else s
    m = re.search(r'[\s,\-–(]*((?:chi\s*nh[aá]nh|cn)\.?\s*)?(?:(?:tp|th[aà]nh\s*ph[oố])\.?\s*)?'
                  r'(?:h[oồ]\s*ch[ií]\s*minh|hcm)\s*\.?\s*\)?\s*$', t, flags=re.I)
    if m:
        ngh = t[:m.start()].strip(' -–,(')
        co_cn = re.search(r'chi\s*nh[aá]nh|\bcn\b', ngh, flags=re.I)
        if ngh and (m.group(1) or not co_cn):
            t = ngh + ' - Chi nhánh Hồ Chí Minh'
    return t


_bo_nh = ten_ngan_hang
_nh_1lan = True   # web không cần vá lại hàm này nữa (đã nằm sẵn trong bộ tạo file)


def party_ops(d, canhan, partial=False):
    name_ph = '[Tên cá nhân]' if canhan else '[Tên tổ chức]'
    id_label = ['Số CMND/ CCCD', 'CMND/ CCCD'] if canhan else 'Mã số thuế'
    v = lambda c: clean(d[c]) or None
    ops = []
    def add(op):
        if not partial or any(x is not None for x in op.get('values', [])):
            ops.append(op)
    add({'op': 'row', 'table_anchor': name_ph, 'label': 'Địa chỉ', 'values': [v('AH')]})
    add({'op': 'row', 'table_anchor': name_ph, 'label': id_label, 'values': [v('W'), v('Y'), fmt_date(d['X'])]})
    add({'op': 'row', 'table_anchor': name_ph, 'label': 'Điện thoại', 'values': [v('AI')]})
    add({'op': 'row', 'table_anchor': name_ph, 'label': 'Email', 'values': [v('AN')]})
    add({'op': 'slots', 'anchor': 'Chủ tài khoản: [Tên chủ TK]', 'values': [v('AJ')]})
    add({'op': 'slots', 'anchor': ['Số tài khoản [', 'Số tài khoản: ['], 'values': [v('AK')]})
    add({'op': 'slots', 'tail_cut': ' - Chi nhánh',   # mẫu 09.2026 có sẵn đuôi "- Chi nhánh"
         'anchor': ['Ngân hàng [Tên Ngân hàng]', 'Ngân hàng: [Tên Ngân hàng]', 'Ngân hàng:  [Tên Ngân hàng]'],
         'values': [ten_ngan_hang(v('AL'))]})
    if not canhan:
        add({'op': 'row', 'table_anchor': name_ph, 'label': 'Đại diện bởi', 'bold_first': True,
             'values': [clean(d['U']).upper() or None, v('V')]})
    ten = (clean(d['U']).upper() if canhan else clean(d['T'])) or None
    add({'op': 'slots', 'anchor': name_ph, 'values': [ten]})  # tên cuối cùng (anchor bảng dùng text gốc)
    return ops


def fee_ops(d, kind):
    cuoc, _ = parse_cuoc(clean(d['AU']))
    ops, shape = [], cuoc['_shape']
    labels = tier_labels(shape)
    default = ['Dưới hoặc bằng 2Kg', 'Trên 2Kg, mỗi 1Kg tiếp theo']
    if kind == 'PLC' and len(labels) > 2:
        # mẫu Phụ lục C chỉ in sẵn 2 dòng cước -> chép thêm dòng từ dòng cuối của bảng
        ops.append({'op': 'clone_row', 'table_anchor': 'Dưới hoặc bằng 2Kg', 'row': -1,
                    'count': len(labels) - 2})
    for r, lab in enumerate(labels, start=1):
        # luôn gửi op cho ô nhãn: trùng mẫu thì chỉ đổi chữ sang màu đen, khác mẫu thì ghi đè
        ops.append({'op': 'cell', 'table_anchor': 'Dưới hoặc bằng 2Kg', 'row': r, 'col': 0, 'value': lab})
    for col, z in enumerate(['Nội tỉnh', 'Nội miền', 'Cận miền', 'Liên miền'], start=1):
        vals = [p for _, _, p in cuoc[z]['tiers']] + [cuoc[z]['inc']]
        for r, v in enumerate(vals, start=1):
            ops.append({'op': 'cell', 'table_anchor': 'Dưới hoặc bằng 2Kg', 'row': r, 'col': col, 'value': money(v)})
    w = d['AW']
    hk = hoan_key(clean(d['AY']))
    if kind != 'HD':   # PLC có 2 bảng phí (miễn phí hoàn / 50%): bỏ bảng không dùng trước, rồi mới sửa ô phí khai giá
        drop = HOAN_50 if hk == 'MIEN' else 'Miễn phí'
        ops.append({'op': 'drop_table', 'match_row': ['Phí chuyển hoàn', drop]})
    if w not in (None, '') and abs(float(w) - 0.01) > 1e-9:
        pct = pct_text(float(w))
        ops.append({'op': 'choose', 'anchor': '01% (một phần trăm) giá trị hàng hóa khai giá',
                    'old': '01% (một phần trăm)', 'new': pct})
    if kind == 'HD':
        new = 'Miễn phí' if hk == 'MIEN' else HOAN_50
        ops.append({'op': 'choose', 'anchor': 'Miễn phí /50%', 'old': 'Miễn phí /' + HOAN_50, 'new': new})
    return ops


def oa_ops_cho(ten_shop, src):
    """Phiếu OA: điền tên shop + thay bảng cước/phí in sẵn bằng bảng của hợp đồng (hoặc PLC) vừa tạo."""
    return [{'op': 'cell', 'table_anchor': 'Tên Shop:', 'row': 0, 'col': 1, 'value': ten_shop},
            {'op': 'oa_fill', 'source': src, 'price_key': 'Khối lượng', 'fee_key': 'Tên dịch vụ'}]


def run_fill(src, ops, dst, rep):
    tmp = dst + '.ops.json'
    json.dump(ops, open(tmp, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    r = subprocess.run([sys.executable, FILL, src, tmp, dst, rep], capture_output=True, text=True)
    os.remove(tmp)
    if r.returncode != 0 and not os.path.exists(rep):
        open(rep, 'w', encoding='utf8').write(r.stderr + r.stdout)
    return r.returncode == 0, open(rep, encoding='utf8').read()


def safe(s):
    return re.sub(r'[\\/:*?"<>|]+', '_', s).strip()


KY_TAY = False
SIGN_BREAKS = 3  # số dòng trống thêm phía trên tên ký (khoảng cách để ký)
SIGN_OPS = [{'op': 'sign', 'anchor': '@ViTriChuKyBenA@', 'new': 'CHEN KECHAO', 'breaks': SIGN_BREAKS},
            {'op': 'sign', 'anchor': '@ViTriChuKyBenB@', 'new': '..................................', 'breaks': SIGN_BREAKS}]


def main(xlsx, tpl_dir, out_dir, only_rows=None):
    os.makedirs(out_dir, exist_ok=True)
    summary = []
    for sheet, r, d in read_rows(xlsx, only_rows):
        s = clean(d['S'])
        m = re.match(r'(PL[ABC])((?:\.\d+)?)\s*-\s*(.*)', s)
        kind, hd_no = (m.group(1), m.group(3).strip()) if m else ('HD', s)
        pl_tag = (m.group(1) + m.group(2)) if m else ''
        canhan = unaccent(clean(d['R'])).upper().startswith('CA NHAN')
        folder = os.path.join(tpl_dir, 'Cá nhân' if canhan else 'Tổ chức')
        err, warn = check(d, kind)
        tag = f'[{sheet} dòng {r}] {kind} – {clean(d["T"]) or clean(d["U"])}'
        if err:
            summary.append(f'❌ {tag}: KHÔNG TẠO FILE\n' + '\n'.join('   - ' + e for e in err))
            continue
        cdir = os.path.join(out_dir, safe(f'{clean(d["T"]) or clean(d["U"])} - {kind}'))
        os.makedirs(cdir, exist_ok=True)
        jobs = []
        if kind == 'HD':
            ops = header_ops(d, hd_no, True) + party_ops(d, canhan)
            ops.append({'op': 'tick', 'anchor': DOISOAT[doisoat_key(clean(d['AZ']))]})
            ops += fee_ops(d, 'HD')
            jobs.append(('HD', ops, f'{safe(hd_no)}.docx'))
        elif kind == 'PLA':
            jobs.append(('PLA', header_ops(d, hd_no, False) + party_ops(d, canhan, partial=True), f'{pl_tag} - {safe(hd_no)}.docx'))
        elif kind == 'PLB':
            jobs.append(('PLB', header_ops(d, hd_no, False) + [{'op': 'tick', 'anchor': DOISOAT[doisoat_key(clean(d['AZ']))]}], f'{pl_tag} - {safe(hd_no)}.docx'))
        elif kind == 'PLC':
            jobs.append(('PLC', header_ops(d, hd_no, False) + fee_ops(d, 'PLC'), f'{pl_tag} - {safe(hd_no)}.docx'))
        ok_all, lines = True, [f'✅ {tag}'] + ['   ⚠️ ' + w for w in warn]
        for k, ops, name in jobs:
            if KY_TAY:  # ký tay: thay chỗ ký online bằng tên người ký J&T + dòng chấm cho khách
                ops = ops + SIGN_OPS
            dst = os.path.join(cdir, name)
            ok, rep = run_fill(os.path.join(folder, TPL[k]), ops, dst, dst[:-5] + ' - BAO CAO.txt')
            ok_all &= ok
            lines.append(f'   {"✔" if ok else "✘"} {name}' + ('' if ok else '  -> ' + rep.strip().splitlines()[-1]))
            if ok and k in ('HD', 'PLC'):
                oa_dst = os.path.join(cdir, f'PHIEU OA - {safe(clean(d["T"]))}.docx')
                oa_ops = oa_ops_cho(clean(d['T']), dst)
                ok2, _ = run_fill(os.path.join(folder, TPL['OA']), oa_ops, oa_dst, oa_dst[:-5] + ' - BAO CAO.txt')
                ok_all &= ok2
                lines.append(f'   {"✔" if ok2 else "✘"} {os.path.basename(oa_dst)}')
        lines[0] = ('✅ ' if ok_all else '❌ ') + tag
        summary.append('\n'.join(lines))
    txt = '\n\n'.join(summary) or 'Không có dòng khách nào (chỉ có dòng mẫu).'
    open(os.path.join(out_dir, 'TONG KET.txt'), 'w', encoding='utf8').write(txt)
    print(txt)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--ky-tay' in a:
        a.remove('--ky-tay'); KY_TAY = True
    rows = [int(x) for x in a[4:]] if len(a) > 3 and a[3] == '--row' else None
    main(a[0], a[1], a[2], [('', x) for x in rows] if rows else None)
