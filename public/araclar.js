// Sayı, tarih yardımcıları ve siteden gelen WhatsApp mesajını okuyan işlev.
const r2=n=>Math.round((n+Number.EPSILON)*100)/100;
function sayi(s){
  if(typeof s==="number")return isFinite(s)?s:0;
  s=String(s??"").replace(/[^\d.,-]/g,"");
  if(s.includes(","))s=s.replace(/\./g,"").replace(",",".");
  else if(/^-?\d{1,3}(\.\d{3})+$/.test(s))s=s.replace(/\./g,"");
  const n=parseFloat(s);return isFinite(n)?n:0;
}
const para=n=>new Intl.NumberFormat("tr-TR",{minimumFractionDigits:2,maximumFractionDigits:2}).format(n)+" TL";
const mik=n=>new Intl.NumberFormat("tr-TR",{maximumFractionDigits:2}).format(n);
const gun=s=>s?s.split("-").reverse().join("."):"";
function gunEkle(s,n){const[a,b,c]=s.split("-").map(Number),d=new Date(a,b-1,c+n);return iso(d)}
const iso=d=>[d.getFullYear(),String(d.getMonth()+1).padStart(2,"0"),String(d.getDate()).padStart(2,"0")].join("-");
// Sitedeki teklif formunun WhatsApp mesajını okur (gen/static/site.js içindeki satır biçimi).
// Yabancı dilde etiketler "Full name / Ad Soyad:", sistemler "Conservatory (Kış Bahçesi Sistemleri)" biçimindedir.
const SITE_AD={"Kış Bahçesi Sistemleri":"Kış Bahçesi","Cam Balkon ve Katlanır Kapı Sistemleri":"Cam Balkon ve Katlanır Kapı","Sürme Cam Sistemleri":"Sürme Cam","Cam Korkuluk Sistemleri":"Cam Korkuluk","Rüzgârlık Cam Sistemleri":"Rüzgârlık Cam","Bioklimatik Pergola Sistemleri":"Bioklimatik Pergola","Cam Tavan Sistemleri":"Cam Tavan","Açılır Kapanır Kavisli Cam Çatı (Teleskopik)":"Açılır Kapanır Kavisli Cam Çatı (Teleskopik)","Giyotin Cam Sistemleri":"Giyotin Cam","Tenteli Pergola ve Tente Sistemleri":"Tenteli Pergola ve Tente","Alüminyum Kapı ve Pencere Sistemleri":"Alüminyum Kapı ve Pencere","Otomatik Kapı Sistemleri":"Otomatik Kapı","Alüminyum Panjur Sistemleri":"Alüminyum Panjur","Giydirme Cephe Sistemleri":"Giydirme Cephe","Yalıtımsız (Geleneksel) Alüminyum Sistemler":"Yalıtımsız (Geleneksel) Alüminyum","Ofis Bölme Sistemleri":"Ofis Bölme","Cam Çeşitleri ve Kombinasyonları":"Cam","Mesh (Tel Örgü) Panel Sistemleri":"Mesh (Tel Örgü) Panel","Cam Balkon":"Cam Balkon","Katlanır Kapı":"Katlanır Kapı"};
function talepOku(m){
  m=String(m||"").replace(/\r/g,"").replace(/[\u200e\u200f\u202a-\u202e\u2066-\u2069]/g,"");
  const al=a=>(m.match(new RegExp("^(?:[^\\n]*/ )?"+a+": *(.+)$","m"))||[])[1]?.trim()||"";
  const sis=s=>{if(/yardımcı olun/i.test(s))return{sistem:""};const a=Object.keys(SITE_AD).find(x=>s.includes(x));return a?{sistem:SITE_AD[a]}:{sistem:s,ozel:"1"}};
  const kalemler=[...m.matchAll(/^\d+\) (.+)$/gm)].map(([,x])=>{const p=x.split(" | ");if(p.length<3)return null;const o=p[1].match(/^([\d.,?]+) × ([\d.,?]+) cm$/),d=v=>v&&v!=="?"?v:"";return{...sis(p[0]),en:d(o?.[1]),boy:d(o?.[2]),adet:String(parseInt(p[2])||1)}}).filter(Boolean);
  const tek=al("Sistem");if(!kalemler.length&&tek)kalemler.push(sis(tek));
  const n=m.match(/^(?:[^\n]*\/ )?Mesaj: *([\s\S]+)$/m),t={ad:al("Ad Soyad"),tel:al("Telefon"),adres:al("Montaj yeri"),notu:n?n[1].trim():"",kalemler};
  return t.ad||kalemler.length?t:null;
}
// Ortağın geri gönderdiği listeyi okur: her fiyat kendi koduyla eşleşir ("12A Düz cam = 78.000 TL", "12B 6.500 TL/m²").
function listeOku(m){
  const r={fiyat:[],termin:"",kdv:""};
  for(let s of String(m||"").replace(/[\u200e\u200f*_]/g,"").split(/\r?\n/)){
    s=s.replace(/^\[[^\]]*\]\s*[^:]+:\s*/,"");const k=s.toLocaleLowerCase("tr-TR");
    if(/kdv/.test(k)){const h=/hari[çc]|dahil de[ğg]il|\+\s*kdv/.test(k),d=/dahil(?! de[ğg]il)/.test(k);if(h!==d)r.kdv=h?"haric":"dahil"}
    const g=k.match(/termin\D*(\d+)|(\d+)\s*(iş\s*)?gün/);if(g)r.termin=g[1]||g[2];
    const p=[...s.matchAll(/(?:^|[\s(,;])(\d{1,4}[A-Za-z])(?=[\s).:=-])/g)];
    p.forEach((x,i)=>{const b=s.slice(x.index+x[0].length,p[i+1]?.index),n=[...b.matchAll(/(\d[\d.,]*)\s*(bin(?!\S))?\s*(₺|tl|lira)?\s*\/?\s*(m²|m2|metrekare)?/gi)].map(y=>({v:sayi(y[1].replace(/[.,]+$/,""))*(y[2]?1000:1),bm:!!y[4]})).filter(y=>y.v>=100).at(-1);if(n)r.fiyat.push({kod:x[1].toUpperCase(),...n})});
  }
  return r;
}
