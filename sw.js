self.addEventListener("push", event => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch { data = { title: "Cây Thông Ước Nguyện", body: event.data?.text() || "Có một lời nhắn dành cho bạn." }; }
  event.waitUntil(self.registration.showNotification(data.title || "Cây Thông Ước Nguyện", {
    body: data.body || "Một ngày đặc biệt đang chờ bạn.",
    icon: "./icon-192.png",
    badge: "./icon-192.png",
    tag: data.tag || "holiday-wish",
    data: { url: data.url || "./" },
    renotify: false
  }));
});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const target = new URL(event.notification.data?.url || "./", self.location.origin).href;
  event.waitUntil((async () => {
    const windows = await clients.matchAll({ type: "window", includeUncontrolled: true });
    for (const client of windows) {
      if (new URL(client.url).origin === self.location.origin) {
        await client.navigate(target);
        return client.focus();
      }
    }
    return clients.openWindow(target);
  })());
});
