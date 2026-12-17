"""Điểm vào cho trang web (chạy trong Pyodide). Dùng nguyên các script đã kiểm chứng."""
import json, os, re, shutil, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import form_map, add_row, build_from_excel as bfe, fill_contract, make_image_doc

ORDER = ['giayto', 'san_pham', 'gia_doi_thu', 'duyet_gia', 'tin_nhan']


def _run_fill(src, ops, dst, rep):
    tmp = dst + '.ops.json'
    json.dump(ops, open(tmp, 'w', encoding='utf8'), ensure_ascii=False)
    ok = True
    try:
        fill_contract.main(src, tmp, dst, rep)
    except SystemExit as e:
        ok = e.code in (0, None)
        if not os.path.exists(rep):
            open(rep, 'w', encoding='utf8').write(str(e.code))
    os.remove(tmp)
    if not ok and os.path.exists(dst):
        os.remove(dst)
    return ok, open(rep, encoding='utf8').read()


bfe.run_fill = _run_fill
import pl   # phụ lục (dùng chung run_fill ở trên)


def kiem_tra(form_json, today=None):
    """Kiểm tra trước khi gửi: trả về {'cols','errors','warnings'}."""
    f = json.loads(form_json)
    today = dt.date.fromisoformat(today) if today else None
    cols, err = form_map.build(f, today)
    d = {k: cols.get(k) for k in ['F', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'AH', 'AI', 'AJ', 'AK', 'AL',
                                  'AN', 'AU', 'AV', 'AW', 'AX', 'AY', 'AZ']}
    if not err:
        e2, warn = bfe.check(d, 'HD')
        err += e2
    else:
        warn = []
    return json.dumps({'cols': cols, 'errors': err, 'warnings': warn}, ensure_ascii=False)


def chay(form_json, images_json, tpl_dir, out_dir, today=None):
    f = json.loads(form_json)
    imgs = json.loads(images_json)
    chk = json.loads(kiem_tra(form_json, today))
    if chk['errors']:
        return json.dumps({'ok': False, 'errors': chk['errors']}, ensure_ascii=False)
    cols = chk['cols']
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir)
    ten = form_map.unaccent(cols['U'] if f.get('loai') == 'canhan' else cols['T']).upper()
    ten = re.sub(r'[\\/:*?"<>|]+', '_', ten).strip()
    kj = os.path.join(out_dir, '_khach.json')
    allimg = [p for k in ORDER for p in imgs.get(k, [])]
    json.dump({'sheet': 'MẪU HĐ', 'images': allimg, 'cols': cols}, open(kj, 'w', encoding='utf8'), ensure_ascii=False)
    xlsx = os.path.join(out_dir, f'FILE TAO MA - {ten}.xlsx')
    add_row.main(os.path.join(tpl_dir, 'MẪU FILE TẠO MÃ.xlsx'), kj, xlsx)
    os.remove(kj)
    bfe.KY_TAY = f.get('ky') == 'tay'
    work = os.path.join(out_dir, '_hd')
    bfe.main(xlsx, tpl_dir, work)
    summary = open(os.path.join(work, 'TONG KET.txt'), encoding='utf8').read()
    files = [xlsx]
    for root, _, names in os.walk(work):
        for n in sorted(names):
            if n.endswith('.docx'):
                dst = os.path.join(out_dir, n)
                shutil.move(os.path.join(root, n), dst)
                files.append(dst)
    reports = []
    for root, _, names in os.walk(work):
        for n in names:
            if n.endswith('BAO CAO.txt'):
                reports.append(open(os.path.join(root, n), encoding='utf8').read())
    shutil.rmtree(work)
    if imgs.get('giayto'):
        nm = 'CCCD' if f.get('loai') == 'canhan' else 'GPKD'
        p = os.path.join(out_dir, f'{nm} - {ten}.docx')
        make_image_doc.main(p, ('Căn cước công dân' if nm == 'CCCD' else 'Giấy phép kinh doanh'), *imgs['giayto'])
        files.append(p)
    if imgs.get('phap_ly'):
        p = os.path.join(out_dir, f'GIAY UY QUYEN - DIEU LE - {ten}.docx')
        make_image_doc.main(p, 'Giấy ủy quyền / điều lệ công ty', *imgs['phap_ly'])
        files.append(p)
    if imgs.get('tin_nhan'):
        p = os.path.join(out_dir, f'TIN NHAN CHOT - {ten}.docx')
        make_image_doc.main(p, 'Tin nhắn chốt với khách hàng', *imgs['tin_nhan'])
        files.append(p)
    ok = summary.lstrip().startswith('✅')
    return json.dumps({'ok': ok, 'files': files, 'summary': summary, 'reports': reports,
                       'warnings': chk['warnings'], 'cols': cols}, ensure_ascii=False)


def dong_goi(files_json, zip_path):
    import zipfile
    files = json.loads(files_json)
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, os.path.basename(p))
    return zip_path
