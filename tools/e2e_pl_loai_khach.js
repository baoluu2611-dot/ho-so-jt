// Phụ lục theo loại khách: CCCD chỉ hỏi cá nhân; chủ TK mới không cần trùng tên hợp đồng.
const { chromium } = require('playwright');
const fs = require('fs');
if (!process.env.JT_FIXTURES) throw new Error('Thiếu JT_FIXTURES');
const D = process.env.JT_FIXTURES + '/';
let bad = 0;
const ok = (t, c, ct) => { if (!c) bad++; console.log((c ? '  ✓ ' : '  ❌ ') + t + (!c && ct ? ' | ' + ct : '')); };
const doi = async (p, sel) => { for (let i = 0; i < 240; i++){ const t = await p.textContent(sel).catch(() => ''); if (t && !/Đang/.test(t)) return t.replace(/\s+/g, ' '); await p.waitForTimeout(250); } return ''; };
async function chay(b, thu, ten, caNhan){
  const p = await b.newPage(), errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.clock.setFixedTime(new Date('2026-12-18T02:00:00Z'));
  await p.route(/https?:\/\/script\.google(?:usercontent)?\.com\//, r => r.abort());
  await p.goto('http://127.0.0.1:8731/index.html', {waitUntil: 'load'}); await p.click('#tab-pl');
  const f = fs.readdirSync(D + thu), xl = f.find(x => /^FILE TAO MA/.test(x)), hd = f.find(x => /^171226.*\.docx$/.test(x));
  await p.setInputFiles('#pl_xlsx', D + thu + '/' + xl); await doi(p, '#pl_xlsxmsg');
  await p.setInputFiles('#pl_hd', D + thu + '/' + hd); await doi(p, '#pl_hdmsg');
  await p.evaluate(() => document.querySelector('#pl_doi input[value="bank"]').click());
  for (const [id, v] of [['s_ten','Nguyen Van A'],['s_msnv','12345'],['s_khu','3'],['s_sdt','0900000000'],['s_bc','028W61'],['s_email','sale.mau@gmail.com']])
    await p.evaluate(([i, x]) => { const e = document.getElementById(i); if (e) e.value = x; }, [id, v]);
  await p.fill('#pl_makh', '028LC33021');
  for (const k of ['AJ', 'AK', 'AL']) await p.fill('#tu_' + k, String(await p.evaluate(x => PL.hien_tai[x], k)));   // cột Đang dùng
  await p.fill('#pa_AJ', 'CT TNHH TRANALI'); await p.fill('#pa_AK', '123456789'); await p.fill('#pa_AL', 'Vietcombank - Chi nhanh Dong Sai Gon');
  await p.check('#xn_pltk'); await p.setInputFiles('#pl_tn', D + 'tn.png'); await p.waitForTimeout(1000);
  const kiem = async () => { await p.click('#pl_check'); await p.waitForTimeout(100); return doi(p, '#pl_checkout'); };
  let t = await kiem();
  ok(ten + ': ô CCCD ' + (caNhan ? 'hiện' : 'ẩn'), (await p.isVisible('#pl_hethan')) === caNhan);
  if (caNhan){
    ok(ten + ': thiếu CCCD bị chặn', /có giá trị đến/.test(t), t.slice(0, 300));
    await p.fill('#pl_hethan', '01/01/2020'); t = await kiem();
    ok(ten + ': CCCD hết hạn bị chặn', /đã hết hạn/.test(t), t.slice(0, 300));
    await p.fill('#pl_hethan', '01/01/2040'); t = await kiem();
  }
  ok(ten + ': không còn đòi CCCD', !/CCCD/.test(t), t.slice(0, 300));
  const con = t.replace(/Chưa kiểm tra được các phụ lục đã gửi cho mã KH này[^]*?Kiểm tra lại/, '').replace('Cần sửa trước khi gửi:', '').trim();
  ok(ten + ': chủ TK khác tên hợp đồng vẫn qua, không còn lỗi nào khác', !!t && (con === '' || /hợp lệ/i.test(t)), con.slice(0, 300));
  ok(ten + ': không hiện ô tick khác tên', !(await p.isVisible('#w_plkhacten')));
  ok(ten + ': không lỗi JS', !errs.length, errs.join(' | '));
}
(async () => {
  const b = await chromium.launch();
  await Promise.all([chay(b, 'mau', 'Công ty', false), chay(b, 'hkd', 'Hộ kinh doanh', false), chay(b, 'canhan', 'Cá nhân', true)]);
  await b.close(); console.log(bad ? `\n❌ ${bad} mục chưa đạt` : '\n✅ Tất cả mục đạt'); process.exit(bad ? 1 : 0);
})().catch(e => { console.log('❌ ' + e); process.exit(1); });
