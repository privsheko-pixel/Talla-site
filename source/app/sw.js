/* Talla service worker: shows the alerts the server sends. Registered by /admin (new orders, for the team) and by
   /dashboard (guest replies, for the hosts), each under its own scope.
   It does not cache anything and does not touch page requests. */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

self.addEventListener('push', (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (x) { d = { body: e.data ? e.data.text() : '' }; }
  const en = d.lang === 'en';
  e.waitUntil(self.registration.showNotification(d.title || 'طلّة', {
    body: d.body || '',
    icon: '/assets/icon-180.png',
    badge: '/assets/badge-96.png',
    tag: d.tag || undefined,
    renotify: !!d.tag && !d.quiet,
    silent: !!d.quiet,
    dir: en ? 'ltr' : 'rtl',
    lang: en ? 'en' : 'ar',
    data: { url: d.url || '/admin#orders' }
  }));
});

// tapping the alert opens its page (/admin or /dashboard) on the right section, or focuses it if it is already open
self.addEventListener('notificationclick', (e) => {
  e.notification.close();
  const url = new URL((e.notification.data && e.notification.data.url) || '/admin#orders', self.location.origin);
  const home = url.pathname.startsWith('/dashboard') ? '/dashboard' : '/admin';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((list) => {
    const open = list.find((c) => new URL(c.url).pathname.startsWith(home));
    if (open) {
      open.postMessage({ go: url.href });
      return open.focus();
    }
    return self.clients.openWindow(url.href);
  }));
});
