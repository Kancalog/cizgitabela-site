// Branşlar ve seçenekler: cizgiyapisistemleri.com ürün sayfalarındaki teknik tablolardan alındı.
// o: ölçü biçimi (cephe = en × yükseklik, cati = en × derinlik). s: [başlık, seçenekler, çoklu seçim mi]. r: cam rengi sorulur mu.
// Seçenekler bir işlevse seçime göre değişir; 4. öğe varsa başlık yalnızca o koşulda görünür.
const KAL=["Cam kalınlığı",s=>s.Cam==="Isıcam"?["4+12+4","5+10+5"]:["6 mm","8 mm","10 mm"]];
const ESIK=["Eşik",["Eşikli","Eşiksiz"]],TOPLA=["Toplanma",["Sağa","Sola","İki yana"]],RAY=["2 raylı","3 raylı","4 raylı","5 raylı"];
const SURGULU="Sürgülü (sürme)",SURGUSUZ="Sürgüsüz (katlanır)";
const CAMRENK=["Düz cam","Renkli cam","Füme","Bronz","Buzlu"];
const RAL=["9016 Trafik Beyazı","9010 Saf Beyaz","1013 İnci Beyazı","7035 Açık Gri","9006 Beyaz Alüminyum","9007 Gri Alüminyum","7039 Kuvars Gri","7022 Umbra Gri","7016 Antrasit Gri","7021 Siyah Gri","9005 Simsiyah","8003 Kil Kahve","8014 Sepya Kahve","8017 Çikolata Kahve","6005 Yosun Yeşili","5010 Gentiyan Mavisi"];
const GRUP={
"Teras ve balkon":{
 "Kış Bahçesi":{o:"cati",r:1,s:[["Yan cepheler",["Sürgülü","Katlanır","Giyotin","Sabit"],1],["Cam",["Isıcam","Lamine","Temperli"]],["Cam özelliği",["Isı kontrollü","Güneş kontrollü"],1],["Ek",["Motorlu çatı penceresi","Stor veya perde","Yağmur sensörü","Aydınlatma"],1]]},
 "Cam Balkon":{o:"cephe",r:1,ip:"L veya U balkonda her kenarı ayrı ölçü olarak ekleyin.",s:[["Açılım",[SURGULU,SURGUSUZ,"Sabit"]],["Ray",RAY,0,s=>s["Açılım"]===SURGULU],["Balkon şekli",["Düz","L","U"]],["Cam",["Temperli","Lamine","Isıcam"]],KAL,[...ESIK,0,s=>s["Açılım"]!=="Sabit"],[...TOPLA,0,s=>s["Açılım"]!=="Sabit"],["Ek",["Kilit","Sineklik","Cam içi jaluzi"],1]]},
 "Katlanır Kapı":{o:"cephe",r:1,s:[["Profil",["Isı yalıtımlı","Yalıtımsız"]],["Kanat sayısı",["2","3","4","5","6","7 ve üzeri"]],["Açılış yönü",["İçe","Dışa"]],TOPLA,["Cam",["Isıcam","Temperli","Lamine"]],KAL,ESIK,["Ek",["Kilit","Sineklik"],1]]},
 "Sürme Cam":{o:"cephe",r:1,s:[["Sistem",["Isı yalıtımlı","Yalıtımsız","Çerçevesiz"]],["Hareket",["Normal sürme","Kaldırmalı sürme"]],["Ray",RAY],["Cam",["Temperli","Lamine","Isıcam"]],KAL,ESIK,TOPLA,["Ek",["Kilit","Sineklik"],1]]},
 "Cam Korkuluk":{o:"cephe",mt:1,r:1,s:[["Bağlantı",["Alt profilli (gömme)","Kelepçeli","Nokta bağlantılı"]],["Küpeşte",["Paslanmaz","Alüminyum","Küpeştesiz"]],["Yüzey",["Fırçalı","Parlak","Boyalı alüminyum"]]]},
 "Rüzgârlık Cam":{o:"cephe",r:1,s:[["Hareket",["Sabit","Sürme","Katlanır","Taşınabilir"]],["Bağlantı",["Zemine ayaklı","Gömme profil","Duvara bağlı"]],KAL]}},
"Pergola ve çatı":{
 "Bioklimatik Pergola":{o:"cati",s:[["Yapı",["Duvara bitişik","Bağımsız (4 kolon)"]],["Yan kapama",["Yan perde","Yan cam"],1],["Ek",["Sensör","LED","Isıtıcı","Akıllı kumanda"],1]]},
 "Cam Tavan":{o:"cati",r:1,s:[["Hareket",["Sabit","Motorlu kayar"]],["Cam",["Lamine temperli","Isıcam"]],["Cam özelliği",["Güneş kontrollü"],1],["Ek",["Stor veya perde","Yağmur sensörü","Aydınlatma"],1]]},
 "Açılır Kapanır Kavisli Cam Çatı (Teleskopik)":{k:"Teleskopik Cam Çatı",o:"cati",r:1,s:[["Modül",["2 modül","3 modül","4 modül ve üzeri"]],["Çalışma",["Elle","Motorlu"]],["Ray",["Zemin üstü","Zemine gömme"]],["Cam",["Lamine temperli","Isıcam"]],["Uç kapı",["Menteşeli","Sürme"]],["Ek",["Rüzgâr sensörü","Yağmur sensörü"],1]]},
 "Giyotin Cam":{o:"cephe",r:1,s:[["Panel",["2 katlı","3 katlı"]],["Cam",["Lamine temperli","Isıcam"]],["Kumanda",["Uzaktan kumanda","Duvar anahtarı","Otomasyon"]]]},
 "Tenteli Pergola ve Tente":{o:"cati",s:[["Yapı",["Duvara bitişik","Bağımsız pergola"]],["Kumaş",["Akrilik","PVC kaplı"]],["Açılma",["Motorlu","Manuel"]],["Ek",["LED","Yan zip perde","Isıtıcı","Rüzgâr sensörü","Güneş sensörü"],1]]}},
"Kapı, pencere, cephe":{
 "Alüminyum Kapı ve Pencere":{o:"cephe",r:1,s:[["Tip",["Açılır-devrilir","Sürme","Sabit","Tek kanatlı kapı","Çift kanatlı kapı"]],["Profil",["Isı yalıtımlı","Yalıtımsız"]],["Cam",["Isıcam","Lamine"]],["Ek",["Çok noktalı kilit","Sineklik","Panjur uyumu"],1]]},
 "Otomatik Kapı":{o:"cephe",r:1,s:[["Kanat",["Tek kanat","Çift kanat"]],["Cam",["Temperli","Isıcam","Lamine"]],["Giriş",["Hareket veya radar sensörü","Çıkış butonu","Kartlı geçiş"],1],["Güvenlik",["Kaçış panelli","Akülü acil açılma"],1]]},
 "Alüminyum Panjur":{o:"cephe",s:[["Lamel",["Aralıklı","Tam kapalı"]],["Kasa",["Monoblok","Sıva altı","Sıva üstü"]],["Kumanda",["Manuel","Kumandalı motor","Güneş sensörü","Akıllı bina"]]]},
 "Giydirme Cephe":{o:"cephe",r:1,s:[["Sistem",["Kapaklı","Yarı strüktürel"]],["Cam",["Isıcam","Güneş kontrollü","Lamine"]],["Dolgu",["Kompozit panel","Alüminyum dolgu"],1],["Ek",["Açılır pencere","Havalandırma paneli","Gölgelik"],1]]},
 "Yalıtımsız (Geleneksel) Alüminyum":{k:"Yalıtımsız Alüminyum",o:"cephe",r:1,s:[["Cam",["Tek cam","Temperli","Lamine","Isıcam"]],["Yüzey",["Statik toz boya","Eloksal"]],["Ek",["Kilit","Kapı kapatıcı"],1]]}},
"Ofis ve diğer":{
 "Ofis Bölme":{o:"cephe",r:1,s:[["Sistem",["Alüminyum çerçeveli","Çerçevesiz"]],["Cam",["Temperli tek cam","Çift cam","Çift cam, içi jaluzili"]],["Kapı",["Menteşeli","Sürme","Kapısız"]],["Kurulum",["Demonte","Kalıcı"]],["Gizlilik",["Buzlu bant","Folyo","Sandblast"],1]]},
 "Cam":{k:"Yalnız Cam",o:"cephe",r:1,s:[["Cam",["Temperli","Lamine","Isıcam"]],KAL,["Kaplama",["Isı kontrollü","Güneş kontrollü","Yansıtıcı"],1],["Ek işlem",["Baskı","Sandblast","Folyo"],1]]},
 "Mesh (Tel Örgü) Panel":{k:"Mesh Panel",o:"cephe",s:[["Malzeme",["Alüminyum tel","Çelik tel","Genişletilmiş sac"]],["Yüzey",["Statik toz boya","Paslanmaz"]],["Çerçeve",["Alüminyum çerçeveli"]]]}}};
const BR=Object.assign({},...Object.values(GRUP));
const bas=k=>(BR[k.brans]?.s||[]).filter(g=>!g[3]||g[3](k.sec)),secenekler=(g,k)=>typeof g[1]==="function"?g[1](k.sec):g[1];
// Seçim değişince artık geçerli olmayan seçenekleri siler (ör. sürgüsüzde ray sayısı).
function ayikla(k){const g=new Map(bas(k).map(g=>[g[0],secenekler(g,k)]));for(const a of Object.keys(k.sec)){const v=[].concat(k.sec[a]||[]).filter(z=>g.get(a)?.includes(z));if(!v.length)delete k.sec[a];else k.sec[a]=Array.isArray(k.sec[a])?v:v[0]}return k}
// Eski birleşik "Cam Balkon ve Katlanır Kapı" kayıtlarını ayrı branşlara çevirir.
function cevir(k){if(k.brans!=="Cam Balkon ve Katlanır Kapı")return k;const s=k.sec||(k.sec={}),kapi=/kapı/.test(s.Sistem||"");k.brans=kapi?"Katlanır Kapı":"Cam Balkon";if([].concat(s.Ek||[]).includes("Alt eşik"))s["Eşik"]="Eşikli";return ayikla(k)}
