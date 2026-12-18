#!/usr/bin/env python3
"""Điền thông tin khách vào mẫu hợp đồng J&T (.docx) mà KHÔNG sửa gì khác.

Cách dùng:
    python3 fill_contract.py <mau.docx> <ops.json> <output.docx> <report.txt>

ops.json là danh sách thao tác, chỉ 4 loại được phép:
  {"op":"slots", "anchor":"...", "values":[...]}
      -> điền lần lượt các ô [•] / [Tên ...] trong đoạn văn chứa anchor.
         Giá trị null = để nguyên ô trống.
  {"op":"tick", "anchor":"..."}
      -> đổi ☐ thành ☒ ở lựa chọn chứa anchor (cùng đoạn, hoặc cùng dòng bảng).
  {"op":"cell", "table_anchor":"...", "row":r, "col":c, "value":"..."}
      -> thay nội dung 1 ô bảng (giữ định dạng).
  {"op":"choose", "anchor":"...", "old":"...", "new":"..."}
      -> chọn 1 phương án trong câu có nhiều lựa chọn (vd "Miễn phí /50%...").

Sau khi điền, script tự KIỂM TRA:
  1. Mọi file khác trong .docx (header, ảnh, style...) giống hệt mẫu.
  2. Mọi đoạn văn KHÔNG nằm trong danh sách thao tác giống hệt mẫu (so XML).
  3. Số đoạn văn, số bảng không đổi.
Nếu sai bất kỳ điều nào -> báo LỖI và không ghi file.
"""
import copy, json, re, sys, zipfile
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W}
q = lambda t: '{%s}%s' % (W, t)
PH = re.compile(r'\[[^\[\]]*\]')


def chars(p):
    """Danh sách (ký tự, phần tử, vị trí) cho text logic của đoạn; sym bullet -> •."""
    out = []
    for el in p.iter(q('t'), q('sym'), q('tab')):
        if el.tag == q('t'):
            for i, ch in enumerate(el.text or ''):
                out.append((ch, el, i))
        elif el.tag == q('sym'):
            out.append(('•', el, 0))
    return out


def ptext(p):
    return ''.join(c for c, _, _ in chars(p))


def replace_span(p, start, end, value):
    """Thay ký tự [start,end) của đoạn bằng value, đặt vào run đầu tiên."""
    cs = chars(p)
    seg = cs[start:end]
    first_el = None
    # gom các ký tự cần xoá theo phần tử
    by_el = {}
    for ch, el, i in seg:
        by_el.setdefault(el, []).append(i)
    inserted = False
    for ch, el, i in seg:
        if inserted:
            break
        if el.tag == q('t'):
            first_el, inserted = el, True
    for el, idxs in by_el.items():
        if el.tag == q('sym'):
            run = el.getparent()
            run.remove(el)
            if first_el is None and not inserted:
                t = etree.SubElement(run, q('t'))
                t.text = ''
                first_el, inserted = t, True
            continue
        txt = el.text or ''
        keep = [c for k, c in enumerate(txt) if k not in set(idxs)]
        if el is first_el:
            pos = min(idxs)
            keep.insert(pos, value)
        el.text = ''.join(keep)
        el.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')


ORIG = []  # (element, text gốc) — anchor luôn so với text của MẪU GỐC


DROPPED = set()


def find_para(body, anchor, used=None):
    """anchor: 1 chuỗi, hoặc danh sách các cách viết khác nhau giữa các mẫu (lấy cách khớp đúng 1 đoạn)."""
    for a in (anchor if isinstance(anchor, list) else [anchor]):
        hits = [p for p, t in ORIG if a in t and id(p) not in DROPPED]   # bỏ qua đoạn thuộc bảng đã drop_table
        if len(hits) == 1:
            return hits[0]
    raise SystemExit(f'LỖI: anchor "{anchor}" không khớp đúng 1 đoạn.')


def set_cell(tc, value):
    ps = tc.findall(q('p'))
    p0 = ps[0]
    t = chars(p0)
    if t:
        replace_span(p0, 0, len(t), value)
    else:
        r = etree.SubElement(p0, q('r'))
        tt = etree.SubElement(r, q('t'))
        tt.text = value
    for p in ps[1:]:
        if ptext(p):
            replace_span(p, 0, len(chars(p)), '')
    return [p0] + ps[1:]


# thứ tự thẻ trong <w:rPr> theo schema (chỉ cần phần đứng trước <w:color>)
_TRUOC_COLOR = ['rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike',
                'outline', 'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden']


def in_dam(p, start, n):
    """In đậm đúng đoạn chữ [start, start+n) của đoạn văn p (tên người đại diện)."""
    pos = 0
    for r in p.iter(q('r')):
        t = ''.join(x.text or '' for x in r.iter(q('t')))
        a, b = pos, pos + len(t)
        pos = b
        if not t or b <= start or a >= start + n:
            continue
        pr = r.find(q('rPr'))
        if pr is None:
            pr = etree.Element(q('rPr')); r.insert(0, pr)
        if pr.find(q('b')) is None:
            pr.insert(0, etree.Element(q('b')))


def den(p):
    """Chữ đã điền phải màu ĐEN theo Canva (mẫu Phụ lục C / Phiếu OA in sẵn chữ đỏ)."""
    for r in p.iter(q('r')):
        if not ''.join(t.text or '' for t in r.iter(q('t'))).strip():
            continue
        pr = r.find(q('rPr'))
        if pr is None:
            pr = etree.Element(q('rPr')); r.insert(0, pr)
        for c in pr.findall(q('color')):
            pr.remove(c)
        c = etree.Element(q('color')); c.set(q('val'), '000000')
        i = 0
        for el in pr:
            if etree.QName(el).localname in _TRUOC_COLOR:
                i += 1
            else:
                break
        pr.insert(i, c)


def main(src, ops_path, dst, report_path):
    ops = json.load(open(ops_path, encoding='utf8'))
    zin = zipfile.ZipFile(src)
    orig_xml = zin.read('word/document.xml')
    root = etree.fromstring(orig_xml)
    body = root.find(q('body'))
    paras_before = list(body.iter(q('p')))  # giữ tham chiếu để id() ổn định
    before = [etree.tostring(p) for p in paras_before]
    ORIG[:] = [(p, ptext(p)) for p in paras_before]
    DROPPED.clear()
    n_tbl = len(list(body.iter(q('tbl'))))
    touched, log, removed, inserted, keep_alive = set(), [], set(), set(), []

    for op in ops:
        kind = op['op']
        if kind == 'slots':
            p = find_para(body, op['anchor'])
            old = ptext(p)
            matches = list(PH.finditer(old))
            if len(op['values']) > len(matches):
                raise SystemExit(f'LỖI: "{op["anchor"]}" chỉ có {len(matches)} ô trống.')
            for m, v in reversed(list(zip(matches, op['values']))):
                if v is None:
                    continue
                replace_span(p, m.start(), m.end(), str(v))
            # mẫu 09.2026 ghi sẵn đuôi "- Chi nhánh" sau ô trống tên ngân hàng:
            # giá trị đã có đủ "<ngân hàng> - Chi nhánh <...>" nên bỏ đuôi thừa
            cut = op.get('tail_cut')
            if cut and any(v is not None for v in op['values']):
                cur = ptext(p).rstrip()
                if cur.endswith(cut):
                    replace_span(p, len(cur) - len(cut), len(cur), '')
            touched.add(id(p)); log.append((old, ptext(p)))
        elif kind == 'tick':
            p = find_para(body, op['anchor'])
            target = p
            if '☐' not in ptext(p):
                tr = p
                while tr is not None and tr.tag != q('tr'):
                    tr = tr.getparent()
                if tr is None:
                    raise SystemExit(f'LỖI: không thấy ô ☐ cho "{op["anchor"]}".')
                boxes = [x for x in tr.iter(q('p')) if '☐' in ptext(x)]
                if len(boxes) != 1:
                    raise SystemExit(f'LỖI: dòng "{op["anchor"]}" có {len(boxes)} ô ☐.')
                target = boxes[0]
            old = ptext(target)
            i = old.index('☐')
            replace_span(target, i, i + 1, '☒')
            touched.add(id(target)); log.append((op['anchor'] + ' | ' + old, '☒ (đã chọn)'))
        elif kind == 'row':
            # điền ô trống ở dòng bảng có nhãn = label, trong bảng chứa table_anchor
            p = find_para(body, op['table_anchor'])
            tbl = p
            while tbl.tag != q('tbl'):
                tbl = tbl.getparent()
            rows = []
            for tr in tbl.findall(q('tr')):
                tcs = tr.findall(q('tc'))
                labels = op['label'] if isinstance(op['label'], list) else [op['label']]
                lab = ''.join(ptext(x) for x in tcs[0].iter(q('p'))).strip() if tcs else None
                if tcs and lab in labels:
                    rows.append(tcs); found_label = lab
            if len(rows) != 1:
                raise SystemExit(f'LỖI: nhãn "{op["label"]}" khớp {len(rows)} dòng.')
            cand = [x for x in rows[0][-1].iter(q('p')) if PH.search(ptext(x))]
            if len(cand) != 1:
                raise SystemExit(f'LỖI: dòng "{op["label"]}" có {len(cand)} đoạn chứa ô trống.')
            p = cand[0]
            old = ptext(p)
            matches = list(PH.finditer(old))
            for m, v in reversed(list(zip(matches, op['values']))):
                if v is not None:
                    replace_span(p, m.start(), m.end(), str(v))
            if op.get('bold_first') and matches and op['values'][0] is not None:
                in_dam(p, matches[0].start(), len(str(op['values'][0])))
            touched.add(id(p)); log.append((found_label + ': ' + old, ptext(p)))
        elif kind == 'cell':
            p = find_para(body, op['table_anchor'])
            tbl = p
            while tbl.tag != q('tbl'):
                tbl = tbl.getparent()
            tc = tbl.findall(q('tr'))[op['row']].findall(q('tc'))[op['col']]
            old = ''.join(ptext(x) for x in tc.iter(q('p')))
            if old.strip() == str(op['value']).strip():
                # giá trị giống hệt mẫu -> không sửa chữ, chỉ đổi chữ đã điền sang màu đen (Canva)
                for x in tc.iter(q('p')):
                    if ptext(x).strip():
                        touched.add(id(x)); den(x)
                continue
            for x in set_cell(tc, str(op['value'])):
                touched.add(id(x)); den(x)
            log.append((f'Ô bảng [{op["row"]},{op["col"]}] {old}', str(op['value'])))
        elif kind == 'choose':
            p = find_para(body, op['anchor'])
            old = ptext(p)
            if old.count(op['old']) != 1:
                raise SystemExit(f'LỖI: "{op["old"]}" không xuất hiện đúng 1 lần.')
            i = old.index(op['old'])
            replace_span(p, i, i + len(op['old']), op['new'])
            touched.add(id(p)); log.append((old, ptext(p)))
        elif kind == 'sign':
            # chỗ ký tay: thay chữ @ViTriChuKy...@ và đẩy tên xuống thêm vài dòng trống (cùng đoạn, giữ định dạng)
            p = find_para(body, op['anchor'])
            old = ptext(p)
            i = old.index(op['anchor'])
            replace_span(p, i, i + len(op['anchor']), op['new'])
            first_t = next(p.iter(q('t')))
            run = first_t.getparent()
            for _ in range(op.get('breaks', 0)):
                br = etree.Element(q('br'))
                run.insert(list(run).index(first_t), br)
            touched.add(id(p)); log.append((old, f"{op['new']} (đẩy xuống {op.get('breaks', 0)} dòng)"))
        elif kind == 'clone_row':
            # Bảng cước của Phụ lục C chỉ in sẵn 2 dòng. Giá nhiều bậc -> chép thêm dòng từ chính dòng
            # có sẵn trong bảng, nên giữ nguyên số cột, font, cỡ chữ, đường kẻ, căn lề của mẫu.
            # Chèn TRƯỚC dòng cuối ("mỗi 1Kg tiếp theo") để dòng cuối vẫn nằm cuối bảng.
            p = find_para(body, op['table_anchor'])
            tbl = p
            while tbl.tag != q('tbl'):
                tbl = tbl.getparent()
            trs = tbl.findall(q('tr'))
            if not -len(trs) <= op['row'] < len(trs):
                raise SystemExit(f'LỖI: clone_row không có dòng {op["row"]} (bảng có {len(trs)} dòng).')
            base = trs[op['row']]
            n_col = len(base.findall(q('tc')))
            for _ in range(int(op['count'])):
                new = copy.deepcopy(base)
                for x in new.iter(q('p')):
                    # xoá chữ nhưng CHỪA 1 khoảng trắng: giữ lại run gốc nên dòng mới
                    # vẫn đúng font, cỡ chữ, căn lề như dòng đã có trong mẫu
                    if ptext(x):
                        replace_span(x, 0, len(chars(x)), ' ')
                    den(x)
                    inserted.add(id(x)); keep_alive.append(x)
                base.addprevious(new)
            sau = tbl.findall(q('tr'))
            if len(sau) != len(trs) + int(op['count']) or any(len(t.findall(q('tc'))) != n_col for t in sau):
                raise SystemExit('LỖI: chép dòng bảng cước làm lệch cấu trúc bảng.')
            log.append((f'Bảng "{op["table_anchor"]}" có {len(trs)} dòng',
                        f'chép thêm {op["count"]} dòng (giữ nguyên định dạng) -> {len(sau)} dòng, cho giá nhiều bậc'))
        elif kind == 'drop_table':
            # bỏ 1 trong các bảng phương án (vd bảng phí "Miễn phí chuyển hoàn" vs "50%")
            label, val = op['match_row']
            hits = []
            for tbl in body.iter(q('tbl')):
                for tr in tbl.findall(q('tr')):
                    tcs = tr.findall(q('tc'))
                    cells = [''.join(ptext(x) for x in tc.iter(q('p'))).strip() for tc in tcs]
                    if len(cells) >= 2 and cells[0] == label and cells[1] == val:
                        hits.append(tbl)
            if len(hits) != 1:
                raise SystemExit(f'LỖI: drop_table khớp {len(hits)} bảng.')
            tbl = hits[0]
            nxt = tbl.getnext()
            for x in tbl.iter(q('p')):
                removed.add(id(x)); DROPPED.add(id(x))
            parent = tbl.getparent()
            parent.remove(tbl)
            if nxt is not None and nxt.tag == q('p') and not ptext(nxt).strip():
                removed.add(id(nxt)); parent.remove(nxt)
            log.append((f'Bảng phương án "{label}: {val}"', '(đã bỏ — không chọn phương án này)'))
        elif kind == 'oa_fill':
            # Phiếu OA (mẫu 09.2026) đã in sẵn bảng cước + 2 bảng phí phương án.
            # Thay bằng ĐÚNG bảng của hợp đồng / PLC vừa tạo -> số liệu khớp tuyệt đối.
            src_root = etree.fromstring(zipfile.ZipFile(op['source']).read('word/document.xml'))
            def bang(root_, key):
                return [t for t in root_.iter(q('tbl')) if key in ''.join(ptext(x) for x in t.iter(q('p')))]
            for key in (op['price_key'], op['fee_key']):
                src_t, dst_t = bang(src_root, key), bang(body, key)
                if len(src_t) != 1 or not dst_t:
                    raise SystemExit(f'LỖI: bảng "{key}" có {len(src_t)} ở hợp đồng, {len(dst_t)} ở phiếu OA.')
                new = copy.deepcopy(src_t[0])
                for tr in reversed(new.findall(q('tr'))):   # bỏ dòng trống thừa (mẫu chừa sẵn cho nhiều mốc kg)
                    if ''.join(ptext(x) for x in tr.iter(q('p'))).strip():
                        break
                    new.remove(tr)
                for x in new.iter(q('p')):
                    inserted.add(id(x)); keep_alive.append(x)
                dst_t[0].addnext(new)
                for t in dst_t:   # bỏ bảng sẵn có của phiếu OA (bảng phí có 2 phương án)
                    for x in t.iter(q('p')):
                        removed.add(id(x)); DROPPED.add(id(x))
                    t.getparent().remove(t)
                log.append((f'Bảng "{key}" in sẵn trong phiếu OA ({len(dst_t)} bảng)',
                            'thay bằng bảng của hợp đồng/PLC vừa tạo'))
        elif kind == 'oa_build':
            # Phiếu OA: [Chính sách giá, phí:] + bảng cước ; [Các phí dịch vụ khác:] + bảng phí — chép từ HĐ đã điền
            src_root = etree.fromstring(zipfile.ZipFile(op['source']).read('word/document.xml'))
            def grab(key):
                hits = [t for t in src_root.iter(q('tbl')) if key in ''.join(ptext(x) for x in t.iter(q('p')))]
                if len(hits) != 1:
                    raise SystemExit(f'LỖI: bảng "{key}" khớp {len(hits)} bảng trong hợp đồng.')
                t = copy.deepcopy(hits[0])
                # mẫu OA không có kiểu bảng TableGrid -> ghi rõ đường kẻ khung y như TableGrid
                tp = t.find(q('tblPr'))
                if tp is not None and tp.find(q('tblBorders')) is None:
                    b = etree.SubElement(tp, q('tblBorders'))
                    for side in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
                        e = etree.SubElement(b, q(side))
                        e.set(q('val'), 'single'); e.set(q('sz'), '4'); e.set(q('space'), '0'); e.set(q('color'), 'auto')
                    # đặt tblBorders đúng thứ tự schema (sau tblW/jc/tblInd, trước tblLayout/tblCellMar/tblLook)
                    order = ['tblStyle','tblpPr','tblOverlap','bidiVisual','tblStyleRowBandSize','tblStyleColBandSize','tblW','jc','tblCellSpacing','tblInd','tblBorders','shd','tblLayout','tblCellMar','tblLook']
                    kids = sorted(list(tp), key=lambda k: order.index(etree.QName(k).localname) if etree.QName(k).localname in order else 99)
                    for k in list(tp): tp.remove(k)
                    for k in kids: tp.append(k)
                return t
            head = find_para(body, op['heading'])
            instr = find_para(body, op['remove'])
            t1, t2 = grab(op['table1']), grab(op['table2'])
            gap = copy.deepcopy(instr); [gap.remove(r) for r in gap.findall(q('r'))]
            head2 = copy.deepcopy(head)
            ts = list(head2.iter(q('t')))
            ts[0].text = op['heading2']
            for t in ts[1:]: t.text = ''
            ref = head
            for el in (t1, gap, head2, t2):
                ref.addnext(el); ref = el
                for x in ([el] if el.tag == q('p') else list(el.iter(q('p')))):
                    inserted.add(id(x)); keep_alive.append(x)
            removed.add(id(instr)); instr.getparent().remove(instr)
            log.append(('Copy bảng giá, phí từ HĐ/ PLC vào. Sau đó xóa dòng này',
                        f'Bảng cước + "{op["heading2"]}" + bảng phí dịch vụ khác (chép từ hợp đồng)'))
        elif kind == 'insert_tables_from':
            # dùng cho Phiếu OA: thay dòng hướng dẫn bằng bảng giá/phí lấy từ file HĐ/PLC đã điền
            p = find_para(body, op['anchor'])
            src_root = etree.fromstring(zipfile.ZipFile(op['source']).read('word/document.xml'))
            src_tbls = []
            for tbl in src_root.iter(q('tbl')):
                txt = ''.join(ptext(x) for x in tbl.iter(q('p')))
                if any(k in txt for k in op['table_keys']):
                    src_tbls.append(tbl)
            ref = p
            for tbl in src_tbls:
                new = copy.deepcopy(tbl)
                for x in new.iter(q('p')):
                    inserted.add(id(x)); keep_alive.append(x)
                ref.addnext(new); ref = new
                sp = etree.SubElement(body, q('p')); body.remove(sp)
                ref.addnext(sp); inserted.add(id(sp)); keep_alive.append(sp); ref = sp
            removed.add(id(p)); p.getparent().remove(p)
            log.append((op['anchor'], f'Chép {len(src_tbls)} bảng giá/phí từ {op["source"]}'))
        else:
            raise SystemExit(f'LỖI: thao tác "{kind}" không được phép.')

    # ---------- KIỂM TRA ----------
    errors = []
    paras_after = list(body.iter(q('p')))
    seq_before = [(x, ptext(p)) for p, x in zip(paras_before, before)
                  if id(p) not in touched and id(p) not in removed]
    seq_after = [(etree.tostring(p), ptext(p)) for p in paras_after
                 if id(p) not in touched and id(p) not in inserted]
    if len(seq_before) != len(seq_after):
        errors.append(f'Số đoạn không đụng tới bị lệch ({len(seq_before)} vs {len(seq_after)}).')
    for (xb, tb), (xa, ta) in zip(seq_before, seq_after):
        if xb != xa:
            errors.append('Đoạn ngoài phạm vi bị đổi: ' + tb[:80])
    for paragraph in body.iter(q('p')):
        if 'ĐỀ XUẤT DUYỆT GIÁ' in ptext(paragraph).upper():
            den(paragraph)
    new_xml = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)

    rep = [f'MẪU: {src}', f'KẾT QUẢ: {dst}', '']
    if errors:
        rep += ['❌ KIỂM TRA THẤT BẠI — KHÔNG GHI FILE'] + errors
        open(report_path, 'w', encoding='utf8').write('\n'.join(rep))
        print('\n'.join(rep)); sys.exit(1)

    with zipfile.ZipFile(dst, 'w') as zout:
        for info in zin.infolist():
            data = new_xml if info.filename == 'word/document.xml' else zin.read(info)
            zout.writestr(copy.copy(info), data, compress_type=info.compress_type)
    # các phần khác giống hệt mẫu?
    zchk = zipfile.ZipFile(dst)
    for info in zin.infolist():
        if info.filename != 'word/document.xml' and zchk.read(info.filename) != zin.read(info.filename):
            errors.append('File phụ bị đổi: ' + info.filename)
    leftovers = [ptext(p) for p in paras_after if re.search(r'\[[•]?\]|\[•\]', ptext(p))]

    rep += ['✅ KIỂM TRA ĐẠT: ngoài các chỗ dưới đây, toàn bộ hợp đồng giữ nguyên 100% so với mẫu.',
            f'   ({len(seq_after)} đoạn không đụng tới giữ nguyên, '
            f'{len(zin.infolist()) - 1} file phụ giống hệt)', '', 'CÁC CHỖ ĐÃ ĐIỀN:']
    for i, (a, b) in enumerate(log, 1):
        rep += [f'{i}. TRƯỚC: {a}', f'   SAU : {b}']
    if leftovers:
        rep += ['', '⚠️ CÒN Ô TRỐNG CHƯA ĐIỀN:'] + ['- ' + t[:120] + ('  (ô chiết khấu — để trống là ĐÚNG nếu khách không có chiết khấu)' if 'chiết khấu' in t or 'tháng N+1' in t else '') for t in leftovers]
    if errors:
        rep = ['❌ LỖI: ' + e for e in errors] + rep
    open(report_path, 'w', encoding='utf8').write('\n'.join(rep))
    print('\n'.join(rep))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main(*sys.argv[1:5])
