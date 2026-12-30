// Yeni talep bildirimi. Bildirimin içinde müşteri bilgisi taşınmaz; ayrıntı girişten sonra uygulamada görünür.
self.addEventListener("push",e=>e.waitUntil(self.registration.showNotification("Yeni müşteri talebi",{body:"Reklam formundan bir talep geldi. Açmak için dokunun.",icon:"/simge-192.png",tag:"talep",renotify:true})));
self.addEventListener("notificationclick",e=>{e.notification.close();e.waitUntil(clients.matchAll({type:"window"}).then(l=>l[0]?l[0].focus():clients.openWindow("/")))});
