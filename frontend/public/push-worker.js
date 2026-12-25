self.addEventListener('push', (event) => {
  if (!event.data) return;
  const message = event.data.json();
  event.waitUntil(self.registration.showNotification(message.title || 'Class started', {
    body: message.body,
    icon: '/favicon.svg',
    data: { url: '/student/attendance' },
  }));
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil((async () => {
    const windows = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
    const existing = windows.find((client) => new URL(client.url).origin === self.location.origin);
    if (existing) {
      await existing.navigate('/student/attendance');
      return existing.focus();
    }
    return self.clients.openWindow('/student/attendance');
  })());
});
