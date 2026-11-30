/* Talla service worker, registered by /admin only: shows order alerts sent by the server.
   It does not cache anything and does not touch page requests. */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (x) { d = { body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || 'طلّة', {
    body: d.body || '',
    icon: '/assets/icon-180.png',
    badge: '/assets/badge-96.png',
    tag: d.tag || undefined,
    renotify: !!d.tag,
    dir: 'rtl',
    lang: 'ar',
    data: { url: d.url || '/admin#orders' }
  }));
});

// tapping the alert opens the admin on the right section (or focuses it if it is already open)
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || '/admin#orders', self.location.origin).href;
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
    const open = list.find((c) => new URL(c.url).pathname.startsWith('/admin'));
    if (open) {
      open.postMessage({ go: url });
      return open.focus();
    }
    return self.clients.openWindow(url);
  }));
});
