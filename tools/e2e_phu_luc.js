const { chromium } = require('playwright');
const M = '/tmp/claude-0/-home-user-ho-so-jt/67ee98c4-f9cd-528d-9938-5c67850bcb2d/scratchpad/mau/';
const D = '/tmp/claude-0/-home-user-ho-so-jt/67ee98c4-f9cd-528d-9938-5c67850bcb2d/scratchpad/';
const XL = M + '4 - KHACH NHIEU BAC GIA/FILE TAO MA - CONG TY TNHH MAU.xlsx';
const HD = M + '4 - KHACH NHIEU BAC GIA/171226_HDCPN - Cong ty TNHH Mau - CN hcm - hcm.docx';
let bad = 0;
const ok = (t, c, ct) => { if (!c){ bad++; console.log('  ❌ ' + t + (ct ? ' | ' + ct : '')); } else console.log('  ✓ ' + t); };
const doi = async (p, sel, ms=90) => { for (let i=0;i<ms;i++){ const t = await p.textContent(sel).catch(()=>''); if (t && !/Đang/.test(t)) return t; await p.waitForTimeout(500);} return await p.textContent(sel).catch(()=>''); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(String(e).slice(0,200)));
  await p.goto('http://127.0.0.1:8731/index.html', { waitUntil: 'load', timeout: 60000 });
  await p.click('#tab-pl');
  const nap = async (xlsx) => {
    await p.setInputFiles('#pl_xlsx', xlsx);
    await doi(p, '#pl_xlsxmsg');
    await p.setInputFiles('#pl_hd', HD);
    await doi(p, '#pl_hdmsg');
    await p.waitForTimeout(500);
  };
  console.log('— Hợp đồng hết hạn / không đọc được ngày hiệu lực');
  await nap(M + 'het_han.xlsx');
  ok('báo đỏ hợp đồng đã hết hạn', /đã hết hạn/.test(await p.textContent('#pl_info')), (await p.textContent('#pl_info')).slice(0,160));
  await p.evaluate(() => { document.getElementById('pl_doi').querySelector('input[value="sdt"]').click(); });
  await p.fill('#pl_makh', '028LC33021'); await p.fill('#pl_hethan', '01/01/2040');
  await p.fill('#pa_AI', '0988888888'); await p.fill('#tu_AI', '0912345678');
  await p.setInputFiles('#pl_tn', D + 'tn.png'); await p.waitForTimeout(1200);
  await p.click('#pl_check');
  let t = await doi(p, '#pl_checkout');
  ok('chặn làm phụ lục khi hợp đồng hết hạn', /hết hạn/.test(t), t.replace(/\s+/g,' ').slice(0,250));

  await p.reload({waitUntil:'load'}); await p.click('#tab-pl');
  await nap(M + 'khong_doc_ngay.xlsx');
  ok('báo không đọc được ngày hiệu lực', /không đọc được ngày hiệu lực/.test(await p.textContent('#pl_info')), (await p.textContent('#pl_info')).slice(0,200));

  console.log('— Hợp đồng còn hạn: CCCD và bảng giá nhiều bậc');
  await p.reload({waitUntil:'load'}); await p.click('#tab-pl');
  await nap(XL);
  await p.evaluate(() => { document.getElementById('pl_doi').querySelector('input[value="gia"]').click(); });
  await p.waitForTimeout(400);
  await p.fill('#pl_makh', '028LC33021');
  for (const [id, v] of [['s_ten','Nguyen Van A'],['s_msnv','12345'],['s_khu','3'],['s_sdt','0900000000'],
    ['s_bc','028W61'],['s_email','sale.mau@gmail.com']]) { const el = await p.$('#'+id); if (el) await p.fill('#'+id, v); }
  await p.setInputFiles('#pl_tn', D + 'tn.png'); await p.waitForTimeout(1200);
  const co = async id => !!(await p.$('#'+id));
  ok('bảng Từ → Sang có dòng bậc 2', await co('tu_den0') && await co('tu_hcm0') && await co('tu_tinh0'));
  const cu = await p.evaluate(() => ({moc: tu_moc.value, hcm: tu_hcm.value, tinh: tu_tinh.value,
    den0: tu_den0.value, hcm0: tu_hcm0.value, tinh0: tu_tinh0.value, inc: tu_inc.value}));
  console.log('  cột "Đang dùng" web tự điền:', JSON.stringify(cu));
  // cột "Đang dùng": Sale nhập tay đúng như bảng giá hiện tại của khách
  for (const [id, v] of [['tu_moc','2'],['tu_hcm','16000'],['tu_tinh','16000'],['tu_den0','5'],
    ['tu_hcm0','25000'],['tu_tinh0','25000'],['tu_inc','5000']]) await p.fill('#'+id, v);
  await p.fill('#pc_hcm', '17000');            // chỉ đổi giá bậc đầu HCM → HCM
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
  ok('giữ nguyên bậc 2–5kg hai tuyến', (String(au).match(/Trên 2KG-5KG: 25000/g) || []).length === 2, String(au));
  ok('đổi đúng bậc đầu HCM → HCM thành 17000', /HCM - HCM\nW<=2KG: 17000/.test(au));
  ok('giữ nguyên bậc đầu HCM → TỈNH 16000', /HCM - TỈNH\nW<=2KG: 16000/.test(au));
  console.log('— Lỗi JS: ' + (errs.length ? errs.join(' | ') : 'không có'));
  if (errs.length) bad++;
  console.log(bad ? `\n❌ ${bad} mục chưa đạt` : '\n✅ Tất cả mục đạt');
  await b.close(); process.exit(bad ? 1 : 0);
})();
