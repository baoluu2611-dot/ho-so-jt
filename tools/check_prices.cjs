// Offline, chạy bằng node tools/check_prices.cjs. Lấy hàm trực tiếp từ trang.
const fs=require('node:fs'), assert=require('node:assert/strict');
const html=fs.readFileSync(__dirname+'/../index.html','utf8').split('<script>')[1].split('</script>')[0];
new Function(html);
function block(a,b){
 const start=html.indexOf(a), end=html.indexOf(b,start+1);
 assert(start>=0 && end>start,a);
 return html.slice(start,end);
}
const cases=fs.readFileSync(__dirname+'/e2e_gia_cu.js','utf8').split('const CU = ')[1].split('let bad')[0];
const src=[block('const nguyenDuong','const fmtDate'), block('function docGia','const DOI_PL'),
 block('const so =','function vePLG'),block('function loiBangGia','function plLocal'),
 block('function congThang','function veThongTin'),block('function soSanh','function lev(')].join('\n');
const tests = function(){
 const $=()=>null, doiChon=()=>['gia'], pctTxt=()=>'', unacc=x=>x;
 for (const [name,au,want] of CU){
   assert.deepEqual(docGia(au),want,name);
 }
 let PL={hien_tai:{AU:CU[0][1]},hd_no:'010323/HDCPN'}, plHD=null;
 plgNap();
 assert.match(loiBangGia().join(' '),/y hệt/);
 PLG.bac[0].hcm='26000';
 assert.deepEqual(loiBangGia(),[]);
 assert.equal(docGia(plgAU()).bac[0].tinh,'28000');
 plgNap(); PLG.inc='6000'; assert.deepEqual(loiBangGia(),[]);
 PLG.moc='2,5'; assert.ok(loiBangGia().length);
 PL.hien_tai.AU=CU[2][1]; plgNap(); PLG.inc='7000'; assert.deepEqual(loiBangGia(),[]);
 assert.ok(docGia(CU[0][1].replace('+5.000','+6.000')).loi);
 assert.ok(docGia(CU[0][1].replace('2KG-5KG','3KG-5KG')).loi);
 const bc=[['Dưới hoặc bằng 2Kg',16000],['Trên 2Kg đến 3Kg',17000],['Trên 3Kg, mỗi 1Kg tiếp theo',5000]].map(([nhan,p])=>({nhan,noi_tinh:p,lien_mien:p}));
 const original=tuAI({bang_cuoc:bc});
 assert.equal(docGia(original.hien_tai.AU).bac[0].hcm,'17000');
 assert.ok(!tuAI({bang_cuoc:bc.slice(0,2)}).hien_tai.AU);
 assert.equal(soSanh(original,original).length,0);
 bc[1].noi_tinh=18000;
 assert.ok(soSanh(original,tuAI({bang_cuoc:bc})).length);
 let today='2024-02-29';const todayISO=()=>today;
 assert.equal(plHan().het,false);today='2024-03-01';assert.equal(plHan().het,true);
 plHD={data:{ngay_tren_hd:'02/03/2023'}};assert.ok(plHan().lech);
 console.log('OK: giá cũ, PLC, OCR giả lập, lệch bậc giữa, ngày nhuận');
};
const body=tests.toString();
new Function('assert','CU',src+'\n'+body.slice(body.indexOf('{')+1,body.lastIndexOf('}')))(
  assert,new Function('return '+cases)());
