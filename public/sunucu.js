// Arayüzü kendi sunucumuza bağlar: giriş, kayıt okuma/yazma, hesap penceresi, dosya kaydetme.
{
const el=(t,o={},...c)=>{const e=Object.assign(document.createElement(t),o);e.append(...c);return e};
let girisOk,ben=null,rev="",son=null;const girildi=new Promise(r=>girisOk=r),dinle=new Set();
async function api(m,u,b){let r;try{r=await fetch(u,{method:m,headers:{"x-cizgi":"1",...(b?{"content-type":"application/json"}:{})},body:b?JSON.stringify(b):undefined})}catch{throw new Error("Sunucuya ulaşılamadı. Bağlantınızı kontrol edin.")}
const j=await r.json().catch(()=>({}));if(r.status===401&&!/login|setup/.test(u)){girisAc();throw new Error("Oturum kapandı. Giriş yapıp yeniden deneyin.")}
if(!r.ok){if(r.status===409&&/musteri/.test(u)){rev="";yenile()}throw new Error(j.error||"Sunucu hatası.")}return j}
async function yenile(){const s=await api("GET","/api/state?rev="+rev);if(s.musteri){rev=s.rev;son=s;dinle.forEach(f=>f())}}
const snap=d=>({exists:!!d,data:()=>d}),db={doc:p=>{const[k,i]=p.split("/");return{
set:async d=>{const r=await api("PUT",k==="musteri"?"/api/musteri/"+i:"/api/ayar",d);yenile().catch(()=>{});return r},
delete:async()=>{await api("DELETE","/api/musteri/"+i);await yenile()},
onSnapshot:f=>{const g=()=>son&&f(snap(son.ayar));dinle.add(g);g()}}},
collection:()=>({onSnapshot:(f,h)=>{const g=()=>son&&f({docs:son.musteri.map(snap),metadata:{fromCache:false}});dinle.add(g);son?g():yenile().catch(h)}})};
const dl={save:async({filename,data})=>{const a=el("a",{href:URL.createObjectURL(data),download:filename});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000)}};
// Yarım kalan talep, sayfa yenilenirse aynı sekmede geri gelir.
let cek=null;const sakla=()=>{try{const d=cek?.();d?.F?sessionStorage.setItem("taslak",JSON.stringify(d)):sessionStorage.removeItem("taslak")}catch{}};addEventListener("pagehide",sakla);addEventListener("visibilitychange",()=>{if(document.hidden)sakla();else if(ben)yenile().catch(()=>{})});
window.claude={use:n=>girildi.then(()=>n==="db"?db:n==="downloads"?dl:null),hot:{snapshot:f=>{cek=f},ready:f=>girildi.then(()=>{let d;try{d=JSON.parse(sessionStorage.getItem("taslak"));sessionStorage.removeItem("taslak")}catch{}f(d||{})})}};
setInterval(()=>{if(ben&&!document.hidden)yenile().catch(()=>{})},15000);

const alan=(l,o)=>el("label",{textContent:l},el("input",o)),uy=()=>el("p",{className:"uy",role:"alert"});
const g=el("dialog",{id:"d-giris"});g.addEventListener("cancel",e=>e.preventDefault());g.addEventListener("keydown",e=>{if(e.key==="Escape")e.preventDefault()});
async function girisAc(){if(g.open)return;let kur=false;try{kur=(await api("GET","/api/setup-needed")).needed}catch{}
const h=uy(),f=el("form",{className:"p"}),kod=(location.hash.match(/^#kurulum-(\w+)$/)||[])[1]||"";
f.append(el("h2",{textContent:kur?"İlk kurulum":"Çizgi Yapı müşteri takibi"}),el("p",{className:"kucuk",textContent:kur?"Yönetici hesabınızı oluşturun. Parolayı yalnızca siz bilirsiniz.":"Devam etmek için giriş yapın."}));
if(kur)f.append(alan("Kurulum kodu",{id:"g-kod",value:kod,required:true,autocomplete:"off"}),alan("Adınız",{id:"g-ad",required:true,autocomplete:"name"}));
f.append(alan("Kullanıcı adı",{id:"g-kul",required:true,autocomplete:"username",autocapitalize:"none"}),alan("Parola"+(kur?" (en az 8 karakter)":""),{id:"g-par",type:"password",required:true,autocomplete:kur?"new-password":"current-password"}));
if(kur)f.append(alan("Parola tekrar",{id:"g-par2",type:"password",required:true,autocomplete:"new-password"}));
f.append(h,el("button",{className:"ana",textContent:kur?"Hesabı oluştur":"Giriş yap"}));const v=i=>f.querySelector("#g-"+i).value;
f.onsubmit=async e=>{e.preventDefault();h.textContent="";if(kur&&v("par")!==v("par2")){h.textContent="Parolalar aynı değil.";return}
try{await api("POST",kur?"/api/setup":"/api/login",{username:v("kul"),password:v("par"),...(kur?{code:v("kod").trim(),name:v("ad")}:{})});if(location.hash)history.replaceState(null,"","/");await basla();g.close()}catch(e){h.textContent=e.message}};
g.replaceChildren(f);if(!g.isConnected)document.body.append(g);g.showModal()}
async function basla(){ben=await api("GET","/api/me");document.getElementById("hesap").hidden=false;document.body.classList.toggle("kullanici",ben.role!=="admin");await yenile();girisOk()}

const hs=el("dialog",{id:"d-hesap"});
async function hesapAc(){const h=uy(),p=el("div",{className:"p"}),yap=async(f,t)=>{h.textContent="";try{await f();h.textContent=t}catch(e){h.textContent=e.message}};
const par=alan("Yeni parolanız (en az 8 karakter)",{type:"password",autocomplete:"new-password"});
p.append(el("h2",{textContent:ben.name}),h,par,el("button",{textContent:"Parolamı değiştir",onclick:()=>yap(async()=>{const i=par.querySelector("input");await api("PUT",`/api/users/${ben.id}/password`,{password:i.value});i.value=""},"Parolanız değişti.")}));
p.append(el("h2",{textContent:"Bildirim"}),el("p",{className:"kucuk",textContent:"Reklam formundan talep gelince bu cihaza haber verir. iPhone’da önce Paylaş > Ana Ekrana Ekle deyip uygulamayı oradan açın."}),el("button",{textContent:"Bu cihazda bildirimleri aç",onclick:()=>yap(async()=>{
if(!("serviceWorker"in navigator)||!("PushManager"in window))throw new Error("Bu tarayıcı bildirimi desteklemiyor. iPhone’da ana ekrana ekleyip oradan açın.");if(await Notification.requestPermission()!=="granted")throw new Error("Bildirim izni verilmedi. Tarayıcı ayarlarından izin verin.");
const k=(await api("GET","/api/push")).anahtar,s=await navigator.serviceWorker.register("/sw.js");await navigator.serviceWorker.ready;const a=await s.pushManager.getSubscription()||await s.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:k});
if(!(await api("POST","/api/push",{endpoint:a.endpoint})).gitti)throw new Error("Kaydedildi ama deneme bildirimi gönderilemedi.")},"Açıldı. Şimdi bir deneme bildirimi gelmeli.")}));
if(ben.role==="admin"){const l=el("div"),ciz=async()=>{l.replaceChildren(...(await api("GET","/api/users")).map(u=>{const s=el("button",{textContent:"Sil",hidden:u.id===ben.id,onclick:()=>{if(!s.dataset.emin){s.dataset.emin=1;s.textContent="Emin misiniz?";return}yap(async()=>{await api("DELETE","/api/users/"+u.id);await ciz()},"Kullanıcı silindi.")}});return el("div",{className:"oz"},el("span",{textContent:`${u.name} (${u.username})${u.role==="admin"?", yönetici":""}`}),s)}))};
const a=alan("Adı",{autocomplete:"off"}),k=alan("Kullanıcı adı",{autocomplete:"off",autocapitalize:"none"}),r=alan("İlk parolası (en az 8 karakter)",{type:"password",autocomplete:"new-password"}),d=x=>x.querySelector("input");
p.append(el("h2",{textContent:"Kullanıcılar"}),el("p",{className:"kucuk",textContent:"Eklediğiniz kişi kayıtları görür ve fiyat yazar; kayıt silemez."}),l,a,k,r,el("button",{textContent:"Kullanıcı ekle",onclick:()=>yap(async()=>{await api("POST","/api/users",{name:d(a).value,username:d(k).value,password:d(r).value});for(const x of[a,k,r])d(x).value="";await ciz()},"Kullanıcı eklendi.")}),el("h2",{textContent:"Yedek"}),el("a",{className:"d",href:"/api/yedek",textContent:"Yedeği indir"}));ciz().catch(()=>{})}
p.append(el("div",{className:"sat"},el("button",{textContent:"Çıkış yap",onclick:async()=>{try{await api("POST","/api/logout")}catch{}cek=null;sessionStorage.clear();location.reload()}}),el("button",{className:"ana",textContent:"Kapat",onclick:()=>hs.close()})));hs.replaceChildren(p);if(!hs.isConnected)document.body.append(hs);hs.showModal()}
document.head.append(el("style",{textContent:"#d-giris,#d-hesap{max-width:460px}#d-giris .p,#d-hesap .p{display:grid;gap:12px}#d-giris::backdrop{background:var(--bg)}#d-hesap h2:not(:first-child){margin-top:14px}#hesap{margin-left:auto}.kullanici [data-sil]{display:none}@media(max-width:860px){#d-giris,#d-hesap{max-width:none}}"}));
document.querySelector(".ust").append(el("button",{id:"hesap",textContent:"Hesap",hidden:true,onclick:hesapAc}));
basla().catch(()=>girisAc());
}
