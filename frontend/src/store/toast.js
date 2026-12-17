import { reactive } from "vue";

let nextId = 1;
const timers = new Map();

export const toastStore = reactive({
  items: [],
  announcement: "",

  push(message, variant = "success", duration = 4500) {
    if (!message) return null;
    const id = nextId++;
    const item = {
      id,
      message,
      variant,
      duration,
      paused: false,
    };
    this.items.push(item);

    this.announcement = "";
    setTimeout(() => {
      this.announcement = message;
    }, 50);

    if (duration > 0) {
      this._scheduleDismiss(id, duration);
    }
    return id;
  },

  _scheduleDismiss(id, duration) {
    this._clearTimer(id);
    const handle = setTimeout(() => {
      const target = this.items.find((t) => t.id === id);
      if (target && !target.paused) {
        this.dismiss(id);
      }
    }, duration);
    timers.set(id, handle);
  },

  _clearTimer(id) {
    const existing = timers.get(id);
    if (existing) {
      clearTimeout(existing);
      timers.delete(id);
    }
  },

  pause(id) {
    const item = this.items.find((t) => t.id === id);
    if (item) {
      item.paused = true;
      this._clearTimer(id);
    }
  },

  resume(id) {
    const item = this.items.find((t) => t.id === id);
    if (item) {
      item.paused = false;
      if (item.duration > 0) {
        this._scheduleDismiss(id, 2500);
      }
    }
  },

  dismiss(id) {
    this._clearTimer(id);
    const idx = this.items.findIndex((t) => t.id === id);
    if (idx !== -1) {
      this.items.splice(idx, 1);
    }
  },

  success(message, duration = 4000) {
    return this.push(message, "success", duration);
  },

  error(message, duration = 5500) {
    return this.push(message, "danger", duration);
  },

  info(message, duration = 4500) {
    return this.push(message, "info", duration);
  },

  warning(message, duration = 5000) {
    return this.push(message, "warning", duration);
  },
});

export default toastStore;
