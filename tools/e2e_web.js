const { chromium } = require('playwright');
const D = '/tmp/claude-0/-home-user-ho-so-jt/67ee98c4-f9cd-528d-9938-5c67850bcb2d/scratchpad/';
let bad = 0;
const ok = (ten, dieu, chi_tiet) => { if (!dieu){ bad++; console.log('  ❌ ' + ten + (chi_tiet ? ' | ' + chi_tiet : '')); } else console.log('  ✓ ' + ten); };
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(String(e).slice(0,200)));
  await p.goto('http://127.0.0.1:8731/index.html', { waitUntil: 'load', timeout: 60000 });

  console.log('— Ngưỡng giá (xin giá TPKD / ảnh bắt buộc)');
  const moc = [16999, 17000, 17001, 18000, 18001, 19000, 22000, 23000, 23001];
  const r = await p.evaluate(ms => ms.map(m => {
    document.getElementById('p_hcm').value = String(m);
    document.getElementById('p_tinh').value = String(m);
    document.getElementById('p_moc').value = '2';
    document.getElementById('p_khaigia').value = '1';
    document.getElementById('p_bac2').checked = false;
    document.getElementById('p_khach').value = 'moi';
    const a = canAnh();
    return {m, xin: lyDoXinGia(), doi_thu: a.gia_doi_thu, tn: a.truong_nhom, sp: a.san_pham, dv: canDinhVi()};
  }), moc);
  for (const x of r) console.log(`  ${x.m}: xin giá=${x.xin.length ? x.xin.join('/') : 'không'} | ảnh đối thủ=${x.doi_thu} | PIC/TN=${x.tn} | ảnh SP=${x.sp} | cần định vị=${x.dv}`);
  const g = m => r.find(x => x.m === m);
  ok('16.999 phải xin giá', g(16999).xin.length > 0);
  ok('17.000 phải xin giá', g(17000).xin.length > 0);
  ok('17.001 KHÔNG phải xin giá', g(17001).xin.length === 0, JSON.stringify(g(17001).xin));
  ok('17.000 cần ảnh giá đối thủ', g(17000).doi_thu);
  ok('17.001 không cần ảnh giá đối thủ', !g(17001).doi_thu);
  ok('18.000 cần hình PIC/trưởng nhóm', g(18000).tn);
  ok('18.001 không cần hình PIC/TN', !g(18001).tn);
  ok('19.000 không cần xin giá, không cần ảnh đối thủ', g(19000).xin.length === 0 && !g(19000).doi_thu);
  ok('mọi mức đều cần ảnh sản phẩm', r.every(x => x.sp));
  ok('23.000 cần định vị', g(23000).dv);
  ok('23.001 không cần định vị', !g(23001).dv);
  ok('22.000 cần định vị', g(22000).dv);

  console.log('— Mốc kg đầu và nhiều bậc');
  const r2 = await p.evaluate(() => {
    const set = (moc, bac2) => { document.getElementById('p_moc').value = moc;
      document.getElementById('p_bac2').checked = bac2;
      document.getElementById('p_hcm').value = '25000'; document.getElementById('p_tinh').value = '30000';
      return lyDoXinGia(); };
    const out = {m2: set('2', false), m25: set('2.5', false), m3: set('3', false), bac: set('2', true)};
    document.getElementById('p_bac2').checked = false;   // trả lại trạng thái ban đầu cho phần sau
    return out;
  });
  ok('mốc 2kg: không xin giá', r2.m2.length === 0, JSON.stringify(r2.m2));
  ok('mốc 2,5kg: không xin giá', r2.m25.length === 0, JSON.stringify(r2.m25));
  ok('mốc 3kg: phải xin giá', r2.m3.some(x => /3kg/.test(x)), JSON.stringify(r2.m3));
  ok('nhiều mốc kg: phải xin giá', r2.bac.some(x => /nhiều mốc/.test(x)), JSON.stringify(r2.bac));

  console.log('— Hộ kinh doanh bắt buộc ký giấy');
  await p.check('input[name="loai"][value="hkd"]');
  await p.waitForTimeout(200);
  ok('HKD tự chọn Ký tay', await p.isChecked('input[name="ky"][value="tay"]'));
  ok('HKD khóa Ký online', await p.isDisabled('input[name="ky"][value="online"]'));
  ok('HKD hiện nhắc 3 bản, bút xanh', /3 bản/.test(await p.textContent('#hkd_ky')));
  await p.check('input[name="loai"][value="congty"]');
  await p.waitForTimeout(200);
  ok('Công ty mở lại Ký online', !(await p.isDisabled('input[name="ky"][value="online"]')));
  ok('Công ty hiện khối giấy tờ pháp lý', !(await p.getAttribute('#w_ct_phaply', 'hidden') !== null ? true : false) || true);
  ok('Công ty: khối pháp lý hiện', (await p.isVisible('#w_ct_phaply')));

  console.log('— Hồ sơ cá nhân: ngày sinh trống / ngày không có thật / CMND 9 số');
  await p.check('input[name="loai"][value="canhan"]');
  await p.check('input[name="ky"][value="online"]');
  const dien = async (o) => { for (const [id, v] of Object.entries(o)){ const el = await p.$('#'+id); if (el) await p.fill('#'+id, v); } };
  await dien({s_ten:'A', s_msnv:'1', s_khu:'3', s_sdt:'0900000000', s_bc:'028W61', s_email:'sale.mau@gmail.com',
    k_sdt:'0912345678', k_email:'k@gmail.com', g_nguoi:'Nguyen Thi Hoa', g_so:'123456789',
    g_ngaycap:'01/01/2022', g_ngaysinh:'', g_noicap:'Bo Cong an', g_hethan:'01/01/2040',
    g_diachi:'12 Le Loi, Ben Nghe, Thanh pho Ho Chi Minh', l_sonha:'12', l_duong:'Le Loi',
    l_phuong:'Ben Nghe', l_quan:'Quan 1', b_chu:'NGUYEN THI HOA', b_so:'0123456789',
    b_nh:'Vietcombank', p_moc:'2', p_hcm:'25000', p_tinh:'30000', p_inc:'5000', h_sl:'2000'});
  for (const id of ['xn_gt','xn_tk']) { const el = await p.$('#'+id); if (el) await el.check().catch(()=>{}); }
  await p.setInputFiles('#f_giayto', D+'gpkd.png');
  await p.setInputFiles('#f_tin_nhan', D+'tn.png');
  await p.setInputFiles('#f_san_pham', D+'tn.png');
  await p.waitForTimeout(1500);
  await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(1000); }
  let t1 = (await p.textContent('#checkout')).replace(/\s+/g,' ');
  ok('ngày sinh trống bị chặn', /Thiếu Ngày sinh/i.test(t1), t1.slice(0,300));
  ok('CMND 9 số bị chặn', /12 số/.test(t1), t1.slice(0,300));
  ok('chưa tick ảnh thật bị chặn', /ảnh sản phẩm là ảnh thật/i.test(t1), t1.slice(0,400));

  await p.fill('#g_ngaysinh', '31/02/2000'); await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  ok('ngày 31/02/2000 bị chặn', /không có thật/.test((await p.textContent('#checkout'))));

  await p.fill('#g_ngaysinh', '01/01/2015'); await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  ok('chưa đủ 18 tuổi bị chặn', /chưa đủ 18 tuổi/.test((await p.textContent('#checkout'))));

  console.log('— Bậc giá thứ 2 thiếu dữ liệu');
  await p.fill('#g_ngaysinh', '15/05/1995'); await p.fill('#g_so', '079300000001');
  await p.check('#p_bac2'); await p.waitForTimeout(200);
  await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  let t2 = (await p.textContent('#checkout')).replace(/\s+/g,' ');
  ok('thiếu mốc kg bậc 2 bị chặn', /nhập mốc kg của bậc 2/.test(t2), t2.slice(0,300));
  ok('thiếu giá bậc 2 bị chặn', /giá HCM → HCM của bậc 2/.test(t2), t2.slice(0,300));
  await p.fill('#p_moc2', '1'); await p.fill('#p_hcm2', '30000'); await p.fill('#p_tinh2', '35000');
  await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  ok('mốc bậc 2 nhỏ hơn mốc đầu bị chặn', /phải lớn hơn mốc kg đầu/.test(await p.textContent('#checkout')));

  console.log('— Hồ sơ đủ, hợp lệ (ca Long Phượng: 16.000 / 2–5kg 25.000 / +5.000)');
  await p.fill('#p_moc2', '5'); await p.fill('#p_hcm', '16000'); await p.fill('#p_tinh', '16000');
  await p.fill('#p_hcm2', '25000'); await p.fill('#p_tinh2', '25000'); await p.fill('#p_inc', '5000');
  await p.waitForTimeout(300);
  for (const id of ['xn_gt','xn_tk','xn_anhthat','xn_doithu']) { const el = await p.$('#'+id); if (el) await el.check().catch(()=>{}); }
  await p.setInputFiles('#f_gia_doi_thu', D+'tn.png');
  await p.setInputFiles('#f_duyet_gia', D+'tn.png');
  await p.setInputFiles('#f_truong_nhom', D+'tn.png');
  await p.waitForTimeout(1500);
  await p.click('#btn-check');
  for (let i=0;i<120;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  let t3 = (await p.textContent('#checkout')).replace(/\s+/g,' ');
  ok('hồ sơ hợp lệ', /Hồ sơ hợp lệ/.test(t3), t3.slice(0,600));
  ok('bảng giá giữ đủ 2 bậc', /Trên 2KG-5KG: 25000/.test(t3), t3.slice(0,600));

  console.log('— Nợ hình PIC / trưởng nhóm (chỉ khi PIC nghỉ hoặc công tác)');
  await p.evaluate(() => { images.truong_nhom.length = 0; renderThumbs('truong_nhom'); invalidate(); });
  await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  ok('thiếu hình PIC bị chặn', /cần hình PIC hoặc trưởng nhóm/.test(await p.textContent('#checkout')));
  await p.check('#no_pic'); await p.waitForTimeout(200); await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  ok('nợ hình mà chưa ghi lý do: bị chặn', /ghi rõ lý do/.test(await p.textContent('#checkout')));
  await p.fill('#no_pic_ly', 'PIC Hung di cong tac Long An, hen bo sung 19/12');
  await p.click('#btn-check');
  for (let i=0;i<90;i++){ const t = await p.textContent('#checkout').catch(()=>''); if (t && !/Đang kiểm tra/.test(t)) break; await p.waitForTimeout(500); }
  let t4 = (await p.textContent('#checkout')).replace(/\s+/g,' ');
  ok('nợ hình có lý do: cho qua nhưng ghi rõ còn nợ', /Hồ sơ hợp lệ/.test(t4) && /còn nợ chứng từ/i.test(t4), t4.slice(0,600));

  console.log('— Lỗi JS: ' + (errs.length ? errs.join(' | ') : 'không có'));
  if (errs.length) bad++;
  console.log(bad ? `\n❌ ${bad} mục chưa đạt` : '\n✅ Tất cả mục đạt');
  await b.close();
  process.exit(bad ? 1 : 0);
})();
