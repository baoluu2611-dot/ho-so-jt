"""Tạo mẫu giả cho e2e_web.js, e2e_phu_luc.js trong thư mục thử riêng."""
import json
from pathlib import Path
from tempfile import mkdtemp
from PIL import Image
import openpyxl
from mau_nghiem_thu import GIA_3MOC, HOM_NAY, TPL, form, we

if __name__ == '__main__':
    dest = Path(mkdtemp(prefix='jt-e2e-'))
    for name in ('tn.png', 'gpkd.png'):
        Image.new('RGB', (320, 240), 'white').save(dest / name)
    gia = dict(GIA_3MOC, bac=GIA_3MOC['bac'][:1])
    result = json.loads(we.chay(json.dumps(form('congty', gia=gia)), '{}',
                                TPL, str(dest / 'mau'), HOM_NAY))
    assert result['ok'], result.get('errors')
    book = openpyxl.load_workbook(next((dest / 'mau').glob('*.xlsx')))
    number = book['MẪU HĐ']['S2']
    for prefix, name in [('171224', 'het_han'), ('??????', 'khong_doc_ngay')]:
        number.value = prefix + number.value[6:]
        book.save(dest / 'mau' / (name + '.xlsx'))
    print('JT_FIXTURES=' + str(dest))
