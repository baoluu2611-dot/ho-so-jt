"""PHỤ LỤC: đọc file tạo mã cũ của khách -> ghép dòng phụ lục vào cuối -> tạo văn bản PLA / PLB / PLC (+ phiếu OA).

Quy luật (theo file Team HĐ làm thật):
- 1 khách = 1 file tạo mã. Dòng phụ lục ghi nối dưới dòng hợp đồng, cùng sheet.
- Dòng phụ lục chép phần nhận diện từ dòng HĐ (B-E sale, L-Q, R, T, U, V, W), chỉ ghi thêm cột thay đổi.
  Riêng PLC ghi đủ bảng phí (AO, AU-AY) vì PLC thay thế toàn bộ phụ lục phí cũ.
- Cột I = mã KH + ghi chú (vd "028LC33021      PLA ĐỔI SĐT"). Cột S = "PLA - <số HĐ gốc>".
- Làm phụ lục cùng loại lần 2, 3... -> PLA.1, PLA.2...
- Văn bản PLA in ĐỦ thông tin khách sau khi đổi (không chỉ phần đổi).
"""
import calendar, copy, datetime as dt, json, os, re, shutil
import openpyxl
from openpyxl.utils import column_index_from_string as ci, get_column_letter as L
import build_from_excel as bfe, add_row, make_image_doc, form_map

ALL = [L(i) for i in range(1, ci('BD') + 1)]
RE_TAG = re.compile(r'^\s*(PL[ABC])((?:\.\d+)?)\s*-\s*(.*)$', re.S)
DOI_PLA = [('AI', 'SĐT'), ('AN', 'MAIL'), ('AH', 'ĐỊA CHỈ'), ('AJ', 'CHỦ TK'), ('AK', 'STK'), ('AL', 'NGÂN HÀNG')]
PHI = ['AO', 'AU', 'AV', 'AW', 'AX', 'AY']
GOP = ['AH', 'Z', 'AI', 'AN', 'AJ', 'AK', 'AL', 'AZ'] + PHI   # cột phụ lục cũ được cộng dồn vào "thông tin hiện tại"


def _v(x):
    if x is None:
        return ''
    if isinstance(x, (dt.datetime, dt.date)):
        return x.strftime('%d/%m/%Y')
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    s = str(x)
    return '' if s.startswith('=') else s.strip()


def _norm(s):
    return re.sub(r'[\s–\-]+', '', bfe.unaccent(s or '')).upper()


def _ngay_tu_so_hd(hd_no):
    m = re.match(r'\s*(\d{2})(\d{2})(\d{2})\s*/', hd_no or '')
    if not m:
        return None
    try:
        return dt.date(2000 + int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def _rows(wb):
    out = []
    for ws in wb.worksheets:
        if ws.title.strip() not in ('MẪU HĐ', 'MẪU PHỤ LỤC'):
            continue
        hdr = next((r for r in range(1, 8) if _v(ws.cell(r, ci('S')).value).upper().startswith('SỐ HĐ')), None)
        if not hdr:
            continue
        for r in range(hdr + 1, ws.max_row + 1):
            s = _v(ws.cell(r, ci('S')).value)
            a = _v(ws.cell(r, 1).value).upper()
            if not s or a.startswith('DÒNG MẪU') or 'ddmmyy' in s.lower():
                continue
            d = {c: ws.cell(r, ci(c)).value for c in ALL}
            out.append((ws.title, r, d))
    return out


def doc_file_cu(path):
    """Đọc file tạo mã cũ. Trả JSON: số HĐ, ngày ký, loại khách, mã KH, thông tin hiện tại, các phụ lục đã có."""
    try:
        wb = openpyxl.load_workbook(path)
    except Exception as e:
        return json.dumps({'ok': False, 'error': 'Không mở được file Excel: ' + str(e)[:120]}, ensure_ascii=False)
    rows = _rows(wb)
    hds = [x for x in rows if not RE_TAG.match(_v(x[2]['S']))]
    if not hds:
        return json.dumps({'ok': False, 'error': 'Không thấy dòng hợp đồng (cột Số HĐ không có PLA/PLB/PLC) trong file tạo mã'}, ensure_ascii=False)
    sheet, r_hd, hd = hds[-1]
    hd_no = _v(hd['S'])
    cur = {c: _v(v) for c, v in hd.items()}
    da_co = []
    for sh, r, d in rows:
        m = RE_TAG.match(_v(d['S']))
        if not m or _norm(m.group(3)) != _norm(hd_no):
            continue
        da_co.append(m.group(1) + m.group(2))
        for c in GOP:
            if _v(d.get(c)):
                cur[c] = _v(d[c])
    ngay = _ngay_tu_so_hd(hd_no)
    mkh = re.search(r'\b\d{3}[A-Z]{2}\d{3,}\b', _v(hd.get('I')).upper())
    return json.dumps({'ok': True, 'nguon': 'xlsx', 'sheet': sheet, 'dong_hd': r_hd, 'hd_no': hd_no,
                       'ngay_hd': ngay.strftime('%d/%m/%Y') if ngay else _v(hd.get('F')),
                       'canhan': bfe.unaccent(cur.get('R', '')).upper().startswith('CA NHAN'),
                       'ma_kh': mkh.group(0) if mkh else '', 'da_co': da_co, 'hien_tai': cur}, ensure_ascii=False)


def _tag_moi(kind, da_co):
    n = sum(1 for t in da_co if t.split('.')[0] == kind)
    return kind if n == 0 else f'{kind}.{n}'


def _to_date(s):
    return dt.datetime.strptime(s, '%d/%m/%Y')


def _cong_thang(d, n=12):
    """Cộng n tháng theo lịch. 29/02/2024 + 12 tháng -> 28/02/2025 (tháng đích không có ngày 29)."""
    t = d.month - 1 + n
    y, m = d.year + t // 12, t % 12 + 1
    return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def ghep_dong(src, sheet, dong_mau, rows, dst):
    """Ghi thêm các dòng phụ lục vào cuối sheet của file tạo mã cũ (giữ nguyên mọi dòng, ảnh cũ)."""
    wb = openpyxl.load_workbook(src)
    ws = wb[sheet]
    last = max([r for r in range(1, ws.max_row + 1)
                if any(ws.cell(r, ci(c)).value not in (None, '') for c in ('B', 'S', 'T'))] or [dong_mau])
    styles = {c: copy.copy(ws.cell(dong_mau, ci(c))._style) for c in ALL}
    stt = ws.cell(last, 1).value
    for cols in rows:
        last += 1
        for c, st in styles.items():
            ws.cell(last, ci(c))._style = st
        stt = (stt + 1) if isinstance(stt, int) else None
        ws.cell(last, 1).value = stt
        for c, v in cols.items():
            ws.cell(last, ci(c)).value = _to_date(v) if c == 'F' else v
        f = ws.cell(last, ci('F')).value
        ws.cell(last, ci('BB')).value = f
        ws.cell(last, ci('BC')).value = f + dt.timedelta(days=364)
        for c in ('F', 'BB', 'BC'):
            ws.cell(last, ci(c)).number_format = 'dd/mm/yyyy'
        if 'AW' in cols:
            ws.cell(last, ci('AW')).number_format = '0.0%'
    wb.save(dst)
    add_row.fix_newlines(dst)


def chay_pl(req_json, images_json, old_path, tpl_dir, out_dir, today=None):
    q = json.loads(req_json)
    imgs = json.loads(images_json)
    today = dt.date.fromisoformat(today) if today else dt.date.today()
    cur = {k: (v or '') for k, v in q['hien_tai'].items()}
    moi = q.get('moi', {})
    hd_no = q['hd_no'].strip()
    canhan = bfe.unaccent(cur.get('R', '')).upper().startswith('CA NHAN')
    err, warn = [], []
    ma_kh = (q.get('ma_kh') or '').strip().upper()
    if not ma_kh:
        err.append('Chưa nhập mã KH J&T')
    elif not re.fullmatch(r'\d{3}[A-Z]{2}\d{3,}', ma_kh) and not q.get('xn_makh'):
        err.append('Mã KH J&T chưa đúng (vd 028LC33021)')
    ngay = q.get('ngay') or today.strftime('%d/%m/%Y')
    ngay_hd = _ngay_tu_so_hd(hd_no)
    if not ngay_hd:
        err.append(f'Không đọc được ngày hiệu lực hợp đồng từ số HĐ "{hd_no or "(trống)"}" — không làm phụ lục được. '
                   f'Số hợp đồng phải bắt đầu bằng ngày ký dạng ddmmyy (vd 170926/HDCPN - ...)')
    else:
        # mẫu HĐ: "duy trì hiệu lực trong vòng 12 (mười hai) tháng" kể từ Ngày Hiệu Lực.
        # Ngày cuối cùng còn hiệu lực VẪN làm được phụ lục; từ ngày hết hiệu lực mới chặn.
        het = _cong_thang(ngay_hd, 12)
        if q.get('ngay_tren_hd') and q['ngay_tren_hd'] != ngay_hd.strftime('%d/%m/%Y'):
            err.append('Ngày hiệu lực và số hợp đồng không khớp')
        if _to_date(ngay).date() < ngay_hd:
            err.append('Ngày phụ lục trước ngày hiệu lực hợp đồng')
        if _to_date(ngay).date() >= het:
            err.append(f'Hợp đồng có hiệu lực từ {ngay_hd:%d/%m/%Y}, hết hiệu lực từ {het:%d/%m/%Y} '
                       f'(12 tháng) — phải làm hợp đồng mới, không làm phụ lục')
    loai_doi = [k for k in ('PLA', 'PLB', 'PLC') if k in q.get('loai_doi', [])]
    if not loai_doi:
        err.append('Chưa chọn cần đổi gì (thông tin / lịch đối soát / giá phí)')
    s = q.get('sale', {})
    nhan = {'B': f"{form_map.t(s.get('ten')).upper()} - {form_map.t(s.get('msnv'))}", 'C': 'SALE',
            'D': form_map.num(s.get('khu')) if form_map.t(s.get('khu')).isdigit() else form_map.t(s.get('khu')),
            'E': form_map.t(s.get('sdt')), 'F': ngay}
    for c in ('L', 'M', 'N', 'O', 'P', 'Q', 'R', 'T', 'U', 'V', 'W'):
        if cur.get(c):
            nhan[c] = cur[c]
    nhan.setdefault('L', 'Chi nhánh - truyền thống'); nhan.setdefault('O', 'Khách thương mại điện tử')
    nhan.setdefault('P', 'Khách mạng xã hội'); nhan.setdefault('Q', 'HÀNG HÓA')
    da_co = list(q.get('da_co', []))
    full = dict(cur)
    for k, v in moi.items():
        if str(v).strip() != '':
            full[k] = str(v).strip()
    full['F'] = ngay
    jobs, rows = [], []
    ten_hd = bfe.unaccent(cur.get('U') if canhan else cur.get('T')).upper()
    for kind in loai_doi:
        tag = _tag_moi(kind, da_co); da_co.append(tag)
        row = dict(nhan, S=f'{tag} - {hd_no}')
        d = {c: full.get(c, '') for c in ALL}
        d['S'] = row['S']
        if kind == 'PLA':
            doi = [(c, n) for c, n in DOI_PLA if moi.get(c, '').strip() and moi[c].strip() != cur.get(c, '').strip()]
            if not doi:
                err.append('PLA: chưa có thông tin nào thay đổi so với hợp đồng'); continue
            for c, _ in doi:
                row[c] = moi[c].strip()
            mo_ta = 'ĐỔI ' + ', '.join(n for _, n in doi)
            thieu = [n for c, n in (('W', 'Số CCCD/MST'), ('X', 'Ngày cấp'), ('Y', 'Nơi cấp'), ('AH', 'Địa chỉ'),
                                    ('AI', 'SĐT'), ('AN', 'Email'), ('AJ', 'Chủ TK'), ('AK', 'Số TK'), ('AL', 'Ngân hàng'))
                     + (() if canhan else (('V', 'Chức vụ người đại diện'),)) if not str(full.get(c, '')).strip()]
            if thieu:
                err.append('PLA in đủ thông tin khách nên cần thêm: ' + ', '.join(thieu))
            if full.get('AJ') and bfe.unaccent(full['AJ']).upper() != ten_hd:
                err.append(f'Chủ TK "{full["AJ"]}" phải trùng người đứng tên hợp đồng "{ten_hd}"')
            ops = bfe.header_ops(d, hd_no, False) + bfe.party_ops(d, canhan)
        elif kind == 'PLB':
            if not moi.get('AZ') or bfe.doisoat_key(moi['AZ']) is None:
                err.append('PLB: chưa chọn lịch đối soát mới'); continue
            if bfe.doisoat_key(moi['AZ']) == bfe.doisoat_key(cur.get('AZ', '') or 'x'):
                warn.append('PLB: lịch đối soát mới giống lịch đang dùng')
            row['AZ'] = moi['AZ']; mo_ta = 'ĐỔI LỊCH ĐS'
            ops = bfe.header_ops(d, hd_no, False) + [{'op': 'tick', 'anchor': bfe.DOISOAT[bfe.doisoat_key(moi['AZ'])]}]
        else:
            before, _ = bfe.parse_cuoc(cur.get('AU', ''))
            after, _ = bfe.parse_cuoc(full.get('AU', ''))
            if not before or not after:
                err.append('PLC: cần đối chiếu đủ bảng giá cũ và mới, không tự suy ra mốc bị thiếu')
                continue
            old_limits = {hi for _, hi in before['_shape']}
            if any(hi != int(hi) and hi not in old_limits for _, hi in after['_shape']):
                err.append('PLC: mốc kg mới phải là số nguyên dương')
                continue
            if not all(str(full.get(k, '')).strip() for k in ('AX', 'AV', 'AW', 'AY')):
                err.append('PLC: thiếu thông tin phí, không tự dùng giá trị mẫu')
                continue
            try:
                same_rate = abs(float(cur.get('AW') or 0) - float(full['AW'])) < 1e-10
            except ValueError:
                err.append('PLC: kiểm tra lại phí khai giá')
                continue
            if (before == after and same_rate
                    and bfe.hoan_key(cur.get('AY', '')) == bfe.hoan_key(full.get('AY', ''))):
                err.append('PLC: giá và phí chưa thay đổi')
                continue
            for c in PHI:
                if str(full.get(c, '')).strip() != '':
                    row[c] = float(full[c]) if c == 'AW' else (form_map.num(full[c]) if c == 'AO' else full[c])
            d.update({c: row.get(c, d.get(c)) for c in PHI})
            mo_ta = 'ĐỔI GIÁ, PHÍ'
            ops = None   # tạo sau khi kiểm tra
        row['I'] = f'{ma_kh}      {tag} {mo_ta}'
        e2, w2 = bfe.check(d, kind)
        err += [f'{tag}: {x}' for x in e2]; warn += [f'{tag}: {x}' for x in w2]
        if kind == 'PLC' and not e2:
            ops = bfe.header_ops(d, hd_no, False) + bfe.fee_ops(d, 'PLC')
        rows.append(row); jobs.append((kind, tag, ops, d))
    if err:
        return json.dumps({'ok': False, 'errors': err, 'warnings': warn}, ensure_ascii=False)

    shutil.rmtree(out_dir, ignore_errors=True); os.makedirs(out_dir)
    ten = re.sub(r'[\\/:*?"<>|]+', '_', ten_hd).strip()
    xlsx = os.path.join(out_dir, f'FILE TAO MA {" ".join(t for _, t, _, _ in jobs)} - {ten}.xlsx')
    if old_path:
        ghep_dong(old_path, q.get('sheet') or 'MẪU HĐ', int(q.get('dong_hd') or 2), rows, xlsx)
    else:   # không có file tạo mã cũ -> file mới chỉ gồm các dòng phụ lục
        kj = os.path.join(out_dir, '_k.json')
        json.dump({'sheet': 'MẪU HĐ', 'images': [], 'cols': rows[0]}, open(kj, 'w', encoding='utf8'), ensure_ascii=False)
        add_row.main(os.path.join(tpl_dir, 'MẪU FILE TẠO MÃ.xlsx'), kj, xlsx)
        os.remove(kj)
        if len(rows) > 1:
            ghep_dong(xlsx, 'MẪU HĐ', 2, rows[1:], xlsx)
    files, lines = [xlsx], []
    folder = os.path.join(tpl_dir, 'Cá nhân' if canhan else 'Tổ chức')
    ok_all = True
    for kind, tag, ops, d in jobs:
        if q.get('ky') == 'tay':
            ops = ops + bfe.SIGN_OPS
        dst = os.path.join(out_dir, f'{tag} - {bfe.safe(hd_no)}.docx')
        ok, rep = bfe.run_fill(os.path.join(folder, bfe.TPL[kind]), ops, dst, dst[:-5] + ' - BAO CAO.txt')
        ok_all &= ok
        lines.append(('✔ ' if ok else '✘ ') + os.path.basename(dst) + ('' if ok else '  -> ' + rep.strip().splitlines()[-1]))
        if ok:
            files.append(dst)
        if ok and kind == 'PLC':
            oa = os.path.join(out_dir, f'PHIEU OA - {bfe.safe(d.get("T") or ten)}.docx')
            oa_ops = bfe.oa_ops_cho(d.get('T') or ten, dst)
            ok2, _ = bfe.run_fill(os.path.join(folder, bfe.TPL['OA']), oa_ops, oa, oa[:-5] + ' - BAO CAO.txt')
            ok_all &= ok2
            lines.append(('✔ ' if ok2 else '✘ ') + os.path.basename(oa))
            if ok2:
                files.append(oa)
    for p in [x for x in os.listdir(out_dir) if x.endswith('BAO CAO.txt')]:
        os.remove(os.path.join(out_dir, p))
    if imgs.get('tin_nhan'):
        p = os.path.join(out_dir, f'TIN NHAN CHOT {" ".join(t for _, t, _, _ in jobs)} - {ten}.docx')
        make_image_doc.main(p, 'Tin nhắn chốt với khách hàng', *imgs['tin_nhan'])
        files.append(p)
    return json.dumps({'ok': ok_all, 'files': files, 'summary': '\n'.join(lines), 'warnings': warn,
                       'tags': [t for _, t, _, _ in jobs], 'ten': ten_hd, 'rows': rows}, ensure_ascii=False, default=str)


def chu_word(path):
    """Lấy toàn bộ chữ của hợp đồng Word (cả bảng) để nhờ Gemini đọc số HĐ, thông tin khách, giá..."""
    import docx
    doc = docx.Document(path)
    out = []
    for p in doc.paragraphs:
        if p.text.strip():
            out.append(p.text.strip())
    for t in doc.tables:
        for row in t.rows:
            cells = []
            for c in row.cells:
                tx = ' '.join(x.text.strip() for x in c.paragraphs if x.text.strip())
                if tx and (not cells or cells[-1] != tx):
                    cells.append(tx)
            if cells:
                out.append(' | '.join(cells))
    return '\n'.join(out)[:60000]


DS_MAP = [('Thứ ba, Thứ năm', '02 Lần / Tuần'), ('Thứ hai, Thứ tư và Thứ sáu', '03 Lần / Tuần'),
          ('Mỗi ngày/tuần', '05 Lần / Tuần'), ('01 tháng 01 lần', '1 Lần / Tháng')]


def doc_word(path):
    """Đọc hợp đồng Word làm từ mẫu Team HĐ (web tạo hoặc Team HĐ soạn) -> cùng dạng với doc_file_cu."""
    import zipfile
    from lxml import etree
    W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    try:
        root = etree.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    except Exception as e:
        return json.dumps({'ok': False, 'error': 'Không mở được file Word: ' + str(e)[:120]}, ensure_ascii=False)
    ptx = lambda p: ''.join(t.text or '' for t in p.iter(W + 't')).strip()

    class _Row:
        def __init__(self, tr): self.tr = tr
        @property
        def cells(self): return [c for c in self.tr if c.tag == W + 'tc']

    class _Tbl:
        def __init__(self, el): self.rows = [_Row(tr) for tr in el if tr.tag == W + 'tr']

    class _Doc:
        tables = [_Tbl(t) for t in root.iter(W + 'tbl')]
    doc = _Doc()
    body = root.find(W + 'body')
    paras = [ptx(p) for p in body if p.tag == W + 'p' and ptx(p)]
    paras += [ptx(p) for p in body.iter(W + 'p') if p.getparent().tag != W + 'body' and '☒' in ptx(p)]
    cells_tx = lambda row: [' '.join(ptx(p) for p in c.iter(W + 'p') if ptx(p)) for c in row.cells]
    cur = {}
    hd_no = next((re.sub(r'^Số\s*:\s*', '', t) for t in paras if re.match(r'^Số\s*:', t)), '')
    if not hd_no:
        for t in doc.tables:
            for row in t.rows:
                for tx in cells_tx(row):
                    if re.match(r'^Số\s*:\s*\d{6}/HDCPN', tx):
                        hd_no = re.sub(r'^Số\s*:\s*', '', tx)
    m = next((re.search(r'ký vào ngày\s*(\d{2}/\d{2}/\d{4})', t) for t in paras if 'ký vào ngày' in t), None)
    ngay = m.group(1) if m else ''
    kh = next((t for t in doc.tables if any('BÊN SỬ DỤNG DỊCH VỤ' in ' '.join(cells_tx(r)) for r in t.rows)), None)
    if kh is None or not hd_no:
        return json.dumps({'ok': False, 'error': 'File Word này không giống mẫu hợp đồng J&T (không thấy số HĐ / bên sử dụng dịch vụ)'}, ensure_ascii=False)
    canhan = False
    for row in kh.rows:
        c = [x for x in cells_tx(row)]
        if not c:
            continue
        lab = c[0].strip()
        val = next((x for x in c[1:] if x and x != ':'), '').lstrip(': ').strip()
        if 'BÊN SỬ DỤNG DỊCH VỤ' in lab:
            cur['_ten'] = val
        elif lab == 'Địa chỉ':
            cur['AH'] = val
        elif 'CMND' in lab or 'CCCD' in lab or lab == 'Mã số thuế':
            canhan = 'CMND' in lab or 'CCCD' in lab
            mm = re.search(r'[Ss]ố\s+(\S+)\s+do\s+(.+?)\s+cấp ngày\s+(\d{2}/\d{2}/\d{4})', val)
            if mm:
                cur['W'], cur['Y'], cur['X'] = mm.group(1), mm.group(2).strip(), mm.group(3)
        elif lab == 'Điện thoại':
            cur['AI'] = val
        elif lab == 'Email':
            cur['AN'] = val
        elif lab == 'Đại diện bởi':
            mm = re.match(r'(.+?)\s*-\s*Chức vụ\s*:\s*(.+)', val)
            if mm:
                cur['U'], cur['V'] = mm.group(1).strip(), mm.group(2).strip()
        for x in c:
            for k, rx in (('AJ', r'Chủ tài khoản\s*:\s*(.+)'), ('AK', r'Số tài khoản\s*:?\s*(.+)'), ('AL', r'Ngân hàng\s*:?\s*(.+)')):
                mm = re.match(rx, x.lstrip(': ').strip())
                if mm:
                    cur[k] = mm.group(1).strip()
    ten = cur.pop('_ten', '')
    cur['R'] = 'Cá nhân' if canhan else 'Công Ty '
    if canhan:
        cur['U'] = cur['T'] = ten
        cur['V'] = 'Chủ shop'
    else:
        cur['T'] = ten
    cur['S'] = hd_no
    tick = ' '.join(ptx(p) for p in root.iter(W + 'p') if '☒' in ptx(p))
    for t in doc.tables:
        for row in t.rows:
            tx = ' '.join(cells_tx(row))
            if '☒' in tx:
                tick = tick or tx
    for key, val in DS_MAP:
        if key in tick:
            cur['AZ'] = val
    # bảng cước + bảng phí
    gia = next((t for t in doc.tables if any('mỗi 1Kg tiếp theo' in ' '.join(cells_tx(r)) for r in t.rows)), None)
    if gia is not None:
        rows = [cells_tx(r) for r in gia.rows]
        rows = [r for r in rows if r and re.search(r'Kg', r[0]) and any(re.search(r'\d', x) for x in r[1:])]
        num = lambda s: int(re.sub(r'\D', '', s) or 0)
        if rows:
            def khoi(col, ten):
                out = [ten]
                for r in rows:
                    lab, v = r[0], num(r[col]) if col < len(r) else 0
                    m1 = re.match(r'Dưới hoặc bằng\s*(\d+(?:[.,]\d+)?)\s*Kg', lab, re.I)
                    m2 = re.match(r'Trên\s*(\d+(?:[.,]\d+)?)\s*Kg\s*đến\s*(\d+(?:[.,]\d+)?)\s*Kg', lab, re.I)
                    m3 = re.match(r'Trên\s*(\d+(?:[.,]\d+)?)\s*Kg,?\s*mỗi', lab, re.I)
                    if not (m1 or m2 or m3) or not v:
                        return []
                    if m1:
                        out.append(f'W<={m1.group(1)}KG: {v} VND')
                    elif m2:
                        out.append(f'Trên {m2.group(1)}KG-{m2.group(2)}KG: {v} VND')
                    elif m3:
                        out.append(f'{m3.group(1)}<W: mỗi KG tiếp theo +{v} VND' if len(rows) == 2 else f'{m3.group(1)}KG<W: mỗi KG tiếp theo +{v} VND')
                return out
            local, province = khoi(1, 'HCM - HCM'), khoi(2, 'HCM - TỈNH')
            if local and province and all(khoi(i, 'HCM - TỈNH') == province for i in (3, 4)):
                cur['AU'] = '\n'.join(local + province)
    for t in doc.tables:
        for row in t.rows:
            c = cells_tx(row)
            if len(c) < 2:
                continue
            lab, val = c[0], c[-1]
            if lab.startswith('Phí chuyển hoàn'):
                cur['AY'] = 'Miễn phí chuyển hoàn' if val.startswith('Miễn phí') and '50%' not in val else '50% (năm mươi phần trăm) cước vận chuyển'
            elif lab.startswith('Phí khai giá'):
                mm = re.match(r'(\d+)(?:,(\d))?%', val)
                if mm:
                    cur['AW'] = str(round(float(mm.group(1) + '.' + (mm.group(2) or '0')) / 100, 6))
            elif lab.startswith('Phí thu Tiền Hàng'):
                cur['AX'] = 'Miễn phí phí thu hộ' if val.startswith('Miễn phí') else val
    cur.setdefault('AV', 'KHÔNG')
    d = _ngay_tu_so_hd(hd_no)
    return json.dumps({'ok': True, 'nguon': 'docx', 'hd_no': hd_no, 'ngay_hd': ngay or (d.strftime('%d/%m/%Y') if d else ''),
                       'ngay_tren_hd': ngay,   # Ngày Hiệu Lực đọc từ chính chữ trên hợp đồng (nguồn đáng tin nhất)
                       'canhan': canhan, 'ma_kh': '', 'da_co': [], 'hien_tai': cur}, ensure_ascii=False)
