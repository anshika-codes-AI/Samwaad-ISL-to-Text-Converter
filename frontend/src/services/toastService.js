// Tiny toast bus: call toast("Saved") from anywhere; <Toaster /> renders them.

const listeners = new Set();
let nextId = 1;

export function toast(message, { type = "info", duration = 3200 } = {}) {
  const item = { id: nextId++, message, type, duration };
  listeners.forEach((listener) => listener(item));
}

toast.success = (message, options) => toast(message, { ...options, type: "success" });
toast.error = (message, options) => toast(message, { ...options, type: "error" });

export function subscribeToasts(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
