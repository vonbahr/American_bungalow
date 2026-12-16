// Kill-switch: rensar den gamla PWA-cachen och avregistrerar sig själv,
// sa houseboxx.com alltid visar nya sajten.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.map((k) => caches.delete(k)));
    await self.clients.claim();
    await self.registration.unregister();
    const all = await self.clients.matchAll({ type: "window" });
    all.forEach((c) => { try { c.navigate(c.url); } catch (err) {} });
  })());
});
