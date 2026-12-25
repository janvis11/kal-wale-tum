// Shows the incoming call even when the tab is closed.
self.addEventListener("push", event => {
  event.waitUntil(clients.matchAll({ type: "window", includeUncontrolled: true }).then(open => {
    open.forEach(page => page.postMessage("push")); // an open tab rings in your own voice
    return self.registration.showNotification("📞 Tum (31 Dec) is calling", {
      body: "Tumne nahi kiya, toh yahan bhugatna pad raha hai. Tap to answer.",
      tag: "kal-wale-tum", renotify: true, requireInteraction: true, vibrate: [400, 200, 400, 200, 800],
    });
  }));
});

self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(clients.matchAll({ type: "window", includeUncontrolled: true }).then(open => {
    if (open.length) { open[0].postMessage("click"); return open[0].focus(); }
    return clients.openWindow("/?ring=1");
  }));
});
