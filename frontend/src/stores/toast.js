import { defineStore } from "pinia";

let nextId = 1;

export const useToast = defineStore("toast", {
  state: () => ({ items: [] }),
  actions: {
    push(message, type = "info", ms = 3200) {
      const id = nextId++;
      this.items.push({ id, message, type });
      setTimeout(() => this.dismiss(id), ms);
    },
    success(m) { this.push(m, "success"); },
    error(m) { this.push(m, "error", 4500); },
    info(m) { this.push(m, "info"); },
    dismiss(id) { this.items = this.items.filter((t) => t.id !== id); },
  },
});
