const { chromium } = require('playwright');
const CU = [
 ['bản cũ nhất: "2KG-5KG" không có chữ Trên, "5KG<W"',
  'HCM - HCM\nW<=2KG: 16.000 VND\n2KG-5KG: 22.000 VND\n5KG<W: mỗi KG tiếp theo +5.000 VND\nHCM - TỈNH\nW<=2KG: 22.000 VND\n2KG-5KG: 28.000 VND\n5KG<W: mỗi KG tiếp theo +5.000 VND',
  {moc:'2', hcm:'16000', tinh:'22000', inc:'5000', bac:[{den:'5',hcm:'22000',tinh:'28000'}]}],
 ['bản cũ 1 mốc, "2<W" không có KG',
  'HCM - HCM\nW<=2KG: 20.000 VND\n2<W: mỗi KG tiếp theo +8.000 VND\nHCM - TỈNH\nW<=2KG: 25.000 VND\n2<W: mỗi KG tiếp theo +8.000 VND',
  {moc:'2', hcm:'20000', tinh:'25000', inc:'8000', bac:[]}],
 ['hồ sơ cũ mốc kg lẻ 2,5kg (giữ nguyên, không làm tròn)',
  'HCM - HCM\nW<=2,5KG: 18.000 VND\n2,5KG-5KG: 24.000 VND\n5KG<W: mỗi KG tiếp theo +6.000 VND\nHCM - TỈNH\nW<=2,5KG: 24.000 VND\n2,5KG-5KG: 30.000 VND\n5KG<W: mỗi KG tiếp theo +6.000 VND',
  {moc:'2.5', hcm:'18000', tinh:'24000', inc:'6000', bac:[{den:'5',hcm:'24000',tinh:'30000'}]}],
 ['bản mới hiện tại (Trên 2KG-5KG)',
  'HCM - HCM\nW<=2KG: 16000 VND\nTrên 2KG-5KG: 25000 VND\n5KG<W: mỗi KG tiếp theo +5000 VND\nHCM - TỈNH\nW<=2KG: 16000 VND\nTrên 2KG-5KG: 25000 VND\n5KG<W: mỗi KG tiếp theo +5000 VND',
  {moc:'2', hcm:'16000', tinh:'16000', inc:'5000', bac:[{den:'5',hcm:'25000',tinh:'25000'}]}],
];
let bad=0;
(async()=>{
  const b=await chromium.launch(); const p=await b.newPage();
  await p.goto('http://127.0.0.1:8731/index.html',{waitUntil:'load',timeout:60000});
  for (const [ten,au,cho] of CU){
    const r=await p.evaluate(x=>docGia(x),au);
    const dung=JSON.stringify(r)===JSON.stringify({bac:cho.bac,moc:cho.moc,hcm:cho.hcm,tinh:cho.tinh,inc:cho.inc})
      || (r.moc===cho.moc&&r.hcm===cho.hcm&&r.tinh===cho.tinh&&r.inc===cho.inc&&JSON.stringify(r.bac)===JSON.stringify(cho.bac));
    if(!dung){bad++;console.log('  ❌ '+ten+' | web đọc ra: '+JSON.stringify(r));}
    else console.log('  ✓ '+ten);
  }
  console.log(bad?`\n❌ ${bad} mục chưa đạt`:'\n✅ Web đọc đúng mọi phiên bản file tạo mã cũ');
  await b.close(); process.exit(bad?1:0);
})();
