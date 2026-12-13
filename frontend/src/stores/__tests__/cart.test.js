// Unit tests for the shopping cart (src/stores/cart.js).
// The basket total the customer pays is computed HERE, in the browser.
import { beforeEach, describe, expect, it } from "vitest";
import { createPinia, setActivePinia } from "pinia";
import { useCart } from "../cart";

// A product as the API returns it (prices arrive as strings).
const product = (overrides = {}) => ({
  id: 1,
  name: "Shea butter",
  selling_price: "5000.00",
  current_price: "5000.00",
  quantity: 10, // stock
  image: null,
  item_code: "AWE-ABC234",
  ...overrides,
});

let cart;

beforeEach(() => {
  localStorage.clear(); // every test starts with an empty browser
  setActivePinia(createPinia()); // ...and a fresh store
  cart = useCart();
});

describe("totals", () => {
  it("starts empty", () => {
    expect(cart.count).toBe(0);
    expect(cart.total).toBe(0);
  });

  it("adds up count and total across items (string prices)", () => {
    cart.add(product(), 2);
    cart.add(product({ id: 2, selling_price: "1500.50", current_price: "1500.50" }), 1);
    expect(cart.count).toBe(3);
    expect(cart.total).toBe(11500.5);
  });

  it("charges the discount price when a product is on sale", () => {
    cart.add(product({ current_price: "4000.00" }), 2);
    expect(cart.total).toBe(8000);
  });

  it("falls back to selling_price when current_price is missing", () => {
    cart.add(product({ current_price: undefined }), 1);
    expect(cart.total).toBe(5000);
  });
});

describe("add", () => {
  it("merges the same product into one line", () => {
    cart.add(product(), 1);
    cart.add(product(), 2);
    expect(cart.items).toHaveLength(1);
    expect(cart.items[0].quantity).toBe(3);
  });

  it("never exceeds the stock", () => {
    cart.add(product({ quantity: 10 }), 15);
    expect(cart.items[0].quantity).toBe(10);
    cart.add(product({ quantity: 10 }), 5);
    expect(cart.items[0].quantity).toBe(10);
  });

  it("does not put an out-of-stock product in the cart", () => {
    cart.add(product({ quantity: 0 }), 1);
    expect(cart.items).toHaveLength(0);
    expect(cart.count).toBe(0);
  });
});

describe("setQty", () => {
  beforeEach(() => cart.add(product({ quantity: 10 }), 3));

  it.each([
    [5, 5],
    [0, 1], // never below 1 (use remove() to delete a line)
    [-4, 1],
    [99, 10], // never above stock
  ])("setQty(%i) gives %i", (asked, expected) => {
    cart.setQty(1, asked);
    expect(cart.items[0].quantity).toBe(expected);
  });

  it("ignores unknown ids", () => {
    cart.setQty(999, 5);
    expect(cart.items[0].quantity).toBe(3);
  });
});

describe("remove and clear", () => {
  beforeEach(() => {
    cart.add(product(), 1);
    cart.add(product({ id: 2 }), 1);
  });

  it("removes one line", () => {
    cart.remove(1);
    expect(cart.items.map((i) => i.id)).toEqual([2]);
  });

  it("clears everything", () => {
    cart.clear();
    expect(cart.items).toEqual([]);
  });
});

describe("persistence", () => {
  it("survives a page reload (saved in localStorage)", () => {
    cart.add(product(), 2);

    // Simulate a reload: a brand-new Pinia reads the cart back from localStorage.
    setActivePinia(createPinia());
    const reloaded = useCart();

    expect(reloaded.count).toBe(2);
    expect(reloaded.items[0].name).toBe("Shea butter");
  });

  it("is emptied in localStorage too when cleared", () => {
    cart.add(product(), 2);
    cart.clear();
    expect(JSON.parse(localStorage.getItem("cart"))).toEqual([]);
  });
});
