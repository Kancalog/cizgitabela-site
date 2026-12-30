// Meta pikselleri (Çizgi Piksel - 1; Cizgi Yapi Sistemleri Web: form reklamlarının hesabı). Yalnızca ziyaretçi izin verirse yüklenir; ad, telefon gibi form bilgileri gönderilmez.
{
const PIKSEL=["3153454414856208","1632729931941242"],kutu=document.getElementById("izin"),oku=()=>{try{return localStorage.getItem("olcum-izni")}catch{return null}};
let bekleyen=null,acik=false;
function ac(){if(acik)return;acik=true;
const n=window.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};window._fbq=n;n.push=n;n.loaded=true;n.version="2.0";n.queue=[];
// autoConfig kapalı: piksel form alanlarını ve düğmeleri kendiliğinden okumaz
for(const p of PIKSEL){fbq("set","autoConfig",false,p);fbq("init",p)}fbq("track","PageView");if(bekleyen)fbq("track","Lead",{},{eventID:bekleyen});
const s=document.createElement("script");s.async=true;s.src="https://connect.facebook.net/tr_TR/fbevents.js";document.head.append(s)}
window.olcumLead=id=>{if(acik)fbq("track","Lead",{},{eventID:id});else bekleyen=id};
const goster=g=>{kutu.hidden=!g;document.body.classList.toggle("sor",g)};
if(oku()==="evet")ac();else if(oku()!=="hayir")goster(true);
kutu.onclick=e=>{const v=e.target.dataset?.izin;if(!v)return;try{localStorage.setItem("olcum-izni",v)}catch{}goster(false);if(v==="evet")ac()};
}
