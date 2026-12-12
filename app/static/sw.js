// minimal service worker so Android lets us "install" the app
// and show Satark in the share menu. No offline cache, the check needs the server.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", () => {});
