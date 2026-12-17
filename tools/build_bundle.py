#!/usr/bin/env python3
"""Đóng gói bundle.json cho trang web từ src/ (mã Python) + tpl/ (mẫu hợp đồng).

    python3 tools/build_bundle.py

- Thư viện đi kèm (openpyxl, docx, et_xmlfile, typing_extensions) lấy lại từ bundle.json
  hiện có, nên không cần cài gì thêm và không đưa hàng trăm file thư viện vào repo.
- src/*.py và tpl/** luôn lấy bản mới nhất trong repo, ghi đè bản cũ trong bundle.
- Kết quả: bundle.json mới (web tải file này rồi giải nén vào /app trong Pyodide).
"""
import base64, io, json, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE = os.path.join(ROOT, 'bundle.json')
VENDOR = ('openpyxl/', 'docx/', 'et_xmlfile/', 'typing_extensions.py')


def _ten(name):
    """Tên file trong zip cũ có thể bị đọc sai mã (zip không bật cờ UTF-8)."""
    try:
        return name.encode('cp437').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return name


def main():
    old = zipfile.ZipFile(io.BytesIO(base64.b64decode(json.load(open(BUNDLE))['b64'])))
    buf = io.BytesIO()
    n_vendor = n_src = n_tpl = 0
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for info in old.infolist():
            name = _ten(info.filename)
            if name.endswith('/') or not name.startswith(VENDOR):
                continue
            z.writestr(name, old.read(info)); n_vendor += 1
        for f in sorted(os.listdir(os.path.join(ROOT, 'src'))):
            if f.endswith('.py'):
                z.write(os.path.join(ROOT, 'src', f), f); n_src += 1
        for cur, _, files in os.walk(os.path.join(ROOT, 'tpl')):
            for f in sorted(files):
                p = os.path.join(cur, f)
                z.write(p, os.path.relpath(p, ROOT)); n_tpl += 1
    if not (n_vendor and n_src and n_tpl):
        sys.exit(f'LỖI: thiếu file (vendor {n_vendor}, src {n_src}, tpl {n_tpl})')
    json.dump({'b64': base64.b64encode(buf.getvalue()).decode()}, open(BUNDLE, 'w'))
    print(f'bundle.json: {n_vendor} file thư viện, {n_src} file mã, {n_tpl} file mẫu '
          f'-> {os.path.getsize(BUNDLE) // 1024} KB')


if __name__ == '__main__':
    main()
