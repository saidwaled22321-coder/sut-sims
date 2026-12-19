// Service worker بسيط: شرط من كروم علشان يظهر زرار التثبيت.
// مش بيخزّن حاجة، كل الطلبات بتروح للإنترنت عادي.
self.addEventListener("install", function () {
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", function (event) {
  event.respondWith(
    fetch(event.request).catch(function () {
      return new Response("You are offline. Please check your internet connection.", {
        status: 503,
        headers: { "Content-Type": "text/plain" },
      });
    })
  );
});
