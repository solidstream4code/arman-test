import { defineStore } from "pinia";

export const useCart = defineStore("cart", {
  state: () => ({
    items: JSON.parse(localStorage.getItem("cart") || "[]"),
  }),
  getters: {
    count: (s) => s.items.reduce((n, i) => n + i.quantity, 0),
    total: (s) => s.items.reduce((sum, i) => sum + i.quantity * Number(i.selling_price), 0),
  },
  actions: {
    persist() {
      localStorage.setItem("cart", JSON.stringify(this.items));
    },
    add(product, qty = 1) {
      const existing = this.items.find((i) => i.id === product.id);
      const max = product.quantity;
      // Out of stock: never add a 0-quantity line (checkout would reject it).
      if (!(max > 0)) return;
      if (existing) {
        existing.quantity = Math.min(existing.quantity + qty, max);
      } else {
        this.items.push({
          id: product.id,
          name: product.name,
          // charge the discounted price when the product is on sale
          selling_price: product.current_price ?? product.selling_price,
          image: product.image,
          item_code: product.item_code,
          stock: max,
          quantity: Math.min(qty, max),
        });
      }
      this.persist();
    },
    setQty(id, qty) {
      const item = this.items.find((i) => i.id === id);
      if (!item) return;
      item.quantity = Math.max(1, Math.min(qty, item.stock));
      this.persist();
    },
    remove(id) {
      this.items = this.items.filter((i) => i.id !== id);
      this.persist();
    },
    clear() {
      this.items = [];
      this.persist();
    },
  },
});
