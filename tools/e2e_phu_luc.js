const { chromium } = require('playwright');
// Chạy python tools/mau_e2e.py rồi đặt JT_FIXTURES theo dòng cuối.
if (!process.env.JT_FIXTURES) throw new Error('Thiếu JT_FIXTURES');
const D = process.env.JT_FIXTURES + '/';
const M = D + 'mau/';
const XL = M + 'FILE TAO MA - CONG TY TNHH MAU.xlsx';
const HD = M + '171226_HDCPN - Cong ty TNHH Mau - CN hcm - hcm.docx';
let bad = 0;
const ok = (t, c, ct) => { if (!c){ bad++; console.log('  ❌ ' + t + (ct ? ' | ' + ct : '')); } else console.log('  ✓ ' + t); };
const doi = async (p, sel, ms=90) => { for (let i=0;i<ms;i++){ const t = await p.textContent(sel).catch(()=>''); if (t && !/Đang/.test(t)) return t; await p.waitForTimeout(500);} return await p.textContent(sel).catch(()=>''); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.clock.setFixedTime(new Date('2026-12-18T02:00:00Z'));
  await p.route(/https?:\/\/script\.google(?:usercontent)?\.com\//, route => route.abort());
  const errs = []; p.on('pageerror', e => errs.push(String(e).slice(0,200)));
  await p.goto('http://127.0.0.1:8731/index.html', { waitUntil: 'load', timeout: 60000 });
  await p.click('#tab-pl');
  const napXl = async (xlsx) => { await p.setInputFiles('#pl_xlsx', xlsx); await doi(p, '#pl_xlsxmsg'); await p.waitForTimeout(400); };
  const napHd = async () => { await p.setInputFiles('#pl_hd', HD); await doi(p, '#pl_hdmsg'); await p.waitForTimeout(400); };
  const nap = async (xlsx) => { await napXl(xlsx); await napHd(); };

  console.log('— Hợp đồng hết hiệu lực (ký 17/12/2024, hôm nay đã quá 12 tháng)');
  await napXl(M + 'het_han.xlsx');
  let info = await p.textContent('#pl_info');
  ok('báo đỏ hợp đồng đã hết hiệu lực', /đã hết hiệu lực/.test(info), info.replace(/\s+/g,' ').slice(0,200));
  ok('có ghi rõ ngày cuối còn hiệu lực', /còn hiệu lực đến hết 16\/12\/2025/.test(info), info.replace(/\s+/g,' ').slice(0,200));

  console.log('— Ngày trên hợp đồng khác ngày trong số hợp đồng');
  await napHd();
  info = await p.textContent('#pl_info');
  ok('báo lệch ngày, không tự chọn', /khác ngày trong số hợp đồng/.test(info), info.replace(/\s+/g,' ').slice(0,220));
  await p.evaluate(() => { document.getElementById('pl_doi').querySelector('input[value="sdt"]').click(); });
  await p.fill('#pl_makh', '028LC33021'); await p.fill('#pl_hethan', '01/01/2040');
  await p.fill('#pa_AI', '0988888888');
  await p.setInputFiles('#pl_tn', D + 'tn.png'); await p.waitForTimeout(1200);
  await p.click('#pl_check');
  let t = (await doi(p, '#pl_checkout')).replace(/\s+/g,' ');
  ok('chặn làm phụ lục khi lệch ngày', /khác ngày trong số hợp đồng/.test(t), t.slice(0,250));

  console.log('— Không đọc được Ngày Hiệu Lực');
  await p.reload({waitUntil:'load'}); await p.click('#tab-pl');
  await napXl(M + 'khong_doc_ngay.xlsx');
  info = await p.textContent('#pl_info');
  ok('báo không đọc được Ngày Hiệu Lực', /không đọc được Ngày Hiệu Lực/.test(info), info.replace(/\s+/g,' ').slice(0,200));

  console.log('— Hợp đồng còn hạn: CCCD và bảng giá nhiều mốc');
  await p.reload({waitUntil:'load'}); await p.click('#tab-pl');
  await nap(XL);
  info = await p.textContent('#pl_info');
  ok('báo còn hiệu lực đến hết 16/12/2027', /còn hiệu lực đến hết 16\/12\/2027/.test(info) && !/hết hiệu lực,/.test(info), info.replace(/\s+/g,' ').slice(0,200));
  await p.evaluate(() => { document.getElementById('pl_doi').querySelector('input[value="gia"]').click(); });
  await p.waitForTimeout(400);
  await p.fill('#pl_makh', '028LC33021');
  for (const [id, v] of [['s_ten','Nguyen Van A'],['s_msnv','12345'],['s_khu','3'],['s_sdt','0900000000'],
    ['s_bc','028W61'],['s_email','sale.mau@gmail.com']]) { const el = await p.$('#'+id); if (el) await p.fill('#'+id, v); }
  await p.setInputFiles('#pl_tn', D + 'tn.png'); await p.waitForTimeout(1200);

  ok('web đã chép sẵn bảng giá đang áp dụng', (await p.textContent('#plg_cu')).includes('Trên 2KG-5KG: 25000'), (await p.textContent('#plg_cu')).replace(/\s+/g,' ').slice(0,200));
  const co = async id => !!(await p.$('#'+id));
  ok('bảng sau điều chỉnh có sẵn mốc giá 2', await co('plg_den0') && await co('plg_hcm0') && await co('plg_tinh0'));
  const cu = await p.evaluate(() => ({moc: plg_moc.value, hcm: plg_hcm.value, tinh: plg_tinh.value,
    den0: plg_den0.value, hcm0: plg_hcm0.value, tinh0: plg_tinh0.value, inc: plg_inc.value}));
  console.log('  web tự điền sẵn:', JSON.stringify(cu));
  ok('điền đúng bảng giá cũ, không phải để trống', cu.moc === '2' && cu.hcm === '16000' && cu.tinh === '16000'
    && cu.den0 === '5' && cu.hcm0 === '25000' && cu.tinh0 === '25000' && cu.inc === '5000', JSON.stringify(cu));

  console.log('— Không sửa gì mà vẫn tick "Giá cước" thì phải bị chặn');
  await p.click('#pl_check');
  let t0 = (await doi(p, '#pl_checkout')).replace(/\s+/g,' ');
  ok('chặn phụ lục giá vô nghĩa (y hệt bảng cũ)', /y hệt bảng giá đang áp dụng/.test(t0), t0.slice(0,300));

  await p.fill('#plg_hcm', '17000');            // chỉ đổi giá mốc đầu HCM → HCM
  await p.waitForTimeout(300);
  await p.click('#pl_check');
  let t2 = (await doi(p, '#pl_checkout')).replace(/\s+/g,' ');
  ok('chặn khi chưa nhập hạn CCCD', /có giá trị đến/.test(t2), t2.slice(0,250));
  await p.fill('#pl_hethan', '01/01/2020'); await p.click('#pl_check');
  t2 = (await doi(p, '#pl_checkout')).replace(/\s+/g,' ');
  ok('chặn khi CCCD hết hạn', /CCCD của người ký đã hết hạn/.test(t2), t2.slice(0,250));
  await p.fill('#pl_hethan', '01/01/2040');
  await p.setInputFiles('#pl_dg', D + 'tn.png'); await p.setInputFiles('#pl_mc', D + 'tn.png');
  await p.waitForTimeout(1200);
  await p.click('#pl_check');
  t2 = (await doi(p, '#pl_checkout', 180)).replace(/\s+/g,' ');
  // script.google.com bị chặn trong môi trường kiểm thử -> chỉ còn lỗi mạng là đạt
  const conLoi = t2.replace(/Chưa kiểm tra được các phụ lục đã gửi cho mã KH này[^]*?Kiểm tra lại/, '').replace(/Cần sửa trước khi gửi:/, '').trim();
  ok('không còn lỗi nghiệp vụ nào (ngoài lỗi mạng của môi trường thử)', conLoi === '' || /hợp lệ/i.test(t2), conLoi.slice(0,300));
  const au = await p.evaluate(() => plReq().moi.AU);
  console.log('  Bảng giá mới web dựng:\n   ' + String(au).split('\n').join('\n   '));
  ok('giữ nguyên mốc 2–5kg hai tuyến', (String(au).match(/Trên 2KG-5KG: 25000/g) || []).length === 2, String(au));
  ok('đổi đúng mốc đầu HCM → HCM thành 17000', /HCM - HCM\nW<=2KG: 17000/.test(au));
  ok('giữ nguyên mốc đầu HCM → TỈNH 16000', /HCM - TỈNH\nW<=2KG: 16000/.test(au));

  console.log('— Thêm mốc giá mới ngay trên phụ lục');
  await p.click('#plg_add'); await p.waitForTimeout(300);
  await p.fill('#plg_den1', '10'); await p.fill('#plg_hcm1', '30000'); await p.fill('#plg_tinh1', '35000');
  await p.waitForTimeout(300);
  const au2 = await p.evaluate(() => plReq().moi.AU);
  ok('bảng giá mới có đủ 3 mốc', /Trên 2KG-5KG: 25000/.test(au2) && /Trên 5KG-10KG: 30000/.test(au2) && /10KG<W/.test(au2), String(au2));

  console.log('— Xóa mốc giá trên phụ lục');
  await p.click('[data-plgxoa="1"]'); await p.waitForTimeout(300);
  const au3 = await p.evaluate(() => plReq().moi.AU);
  ok('đã bỏ mốc 10kg', !/10KG/.test(au3) && /Trên 2KG-5KG: 25000/.test(au3), String(au3));

  console.log('— Lỗi JS: ' + (errs.length ? errs.join(' | ') : 'không có'));
  if (errs.length) bad++;
  console.log(bad ? `\n❌ ${bad} mục chưa đạt` : '\n✅ Tất cả mục đạt');
  await b.close(); process.exit(bad ? 1 : 0);
})();
