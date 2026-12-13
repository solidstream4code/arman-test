<script setup>
import { ref, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import api from "@/api";
import { useToast } from "@/stores/toast";

const router = useRouter();
const toast = useToast();

const products = ref([]);
const loading = ref(true);
const submitting = ref(false);

const selectedId = ref("");
const qty = ref(1);
const cart = ref([]);

// Searchable product picker state
const search = ref("");
const open = ref(false);

const customer = ref({ name: "", whatsapp: "", note: "" });

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });

onMounted(async () => {
  try {
    // Fetch every product by following pagination — not just the first page,
    // so shops with more than one page of products can still be sold from here.
    const all = [];
    let page = 1;
    for (;;) {
      const { data } = await api.get("/products/", {
        params: { include_hidden: 1, page_size: 500, page },
      });
      const batch = data.results || data;
      all.push(...batch);
      // Stop when the response isn't paginated, or there's no next page.
      if (!Array.isArray(data.results) || !data.next) break;
      page += 1;
    }
    // Archived products are intentionally excluded — restore them to sell.
    products.value = all.filter((p) => p.is_active);
  } finally {
    loading.value = false;
  }
});

const selectedProduct = computed(() =>
  products.value.find((p) => String(p.id) === String(selectedId.value))
);

// Products matching what the admin typed (by name or item code).
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase();
  let list = products.value;
  if (q) {
    list = list.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        (p.item_code || "").toLowerCase().includes(q)
    );
  }
  return list.slice(0, 60);
});

function pick(p) {
  if (availableFor(p.id) < 1) return;
  selectedId.value = p.id;
  search.value = p.name;
  open.value = false;
}

function onInput() {
  open.value = true;
  // If the typed text no longer matches the picked product, clear the selection.
  if (!selectedProduct.value || selectedProduct.value.name !== search.value) {
    selectedId.value = "";
  }
}

function onBlur() {
  // delay so a click on an option registers before the list closes
  setTimeout(() => {
    open.value = false;
  }, 150);
}

// How many of a product are still available given what's already in the cart.
function availableFor(productId) {
  const p = products.value.find((x) => x.id === productId);
  if (!p) return 0;
  const inCart = cart.value.find((c) => c.id === productId)?.quantity || 0;
  return p.quantity - inCart;
}

function addToCart() {
  const p = selectedProduct.value;
  if (!p) {
    toast.error("Select a product first.");
    return;
  }
  const want = Number(qty.value) || 0;
  if (want < 1) return;
  if (want > availableFor(p.id)) {
    toast.error(`Only ${availableFor(p.id)} of ${p.name} available.`);
    return;
  }
  const existing = cart.value.find((c) => c.id === p.id);
  if (existing) {
    existing.quantity += want;
  } else {
    cart.value.push({
      id: p.id,
      name: p.name,
      selling_price: Number(p.current_price ?? p.selling_price),
      quantity: want,
    });
  }
  selectedId.value = "";
  search.value = "";
  qty.value = 1;
}

function removeItem(id) {
  cart.value = cart.value.filter((c) => c.id !== id);
}

const total = computed(() =>
  cart.value.reduce((s, i) => s + i.selling_price * i.quantity, 0)
);

async function completeSale() {
  if (!cart.value.length) {
    toast.error("Add at least one product.");
    return;
  }
  submitting.value = true;
  try {
    const { data } = await api.post("/orders/admin-sale/", {
      items: cart.value.map((i) => ({ product: i.id, quantity: i.quantity })),
      customer_name: customer.value.name,
      customer_whatsapp: customer.value.whatsapp,
      note: customer.value.note,
    });
    toast.success(`Sale ${data.order_number} recorded.`);
    // Go straight to the printable receipt.
    router.push({ name: "receipt", params: { id: data.id } });
  } catch (e) {
    toast.error(e.response?.data?.detail || "Could not record sale.");
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div>
    <h1 class="page-title mb">Record Sale</h1>
    <p class="muted mb" style="margin-top: -8px">
      Register an in-store / offline sale. Stock is reduced and a printable receipt is generated.
    </p>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

    <div v-else class="grid r-cols" style="grid-template-columns: 1fr 340px; align-items: start">
      <!-- Builder -->
      <div>
        <div class="card card-pad mb" style="overflow: visible">
          <h3>Add products</h3>
          <div class="field ps-field">
            <label>Product</label>
            <input
              v-model="search"
              class="input"
              placeholder="Type to search a product by name or code…"
              autocomplete="off"
              @focus="open = true; $event.target.select()"
              @input="onInput"
              @blur="onBlur"
            />
            <div v-if="open" class="ps-dropdown">
              <button
                v-for="p in filtered"
                :key="p.id"
                type="button"
                class="ps-option"
                :class="{ active: p.id === selectedId }"
                :disabled="availableFor(p.id) < 1"
                @mousedown.prevent="pick(p)"
              >
                <span class="ps-name">{{ p.name }}</span>
                <span class="muted ps-meta">{{ money(p.current_price ?? p.selling_price) }} · {{ availableFor(p.id) }} left</span>
              </button>
              <div v-if="!filtered.length" class="ps-empty">No products match “{{ search }}”.</div>
            </div>
          </div>
          <div class="flex" style="gap: 10px; align-items: flex-end">
            <div class="field" style="width: 100px; margin-bottom: 0">
              <label>Qty</label>
              <input v-model.number="qty" type="number" min="1" class="input" />
            </div>
            <button class="btn" style="flex: 1; max-width: 200px" @click="addToCart">+ Add to sale</button>
          </div>
        </div>

        <div class="card">
          <div class="card-pad"><h3 style="margin: 0">Sale items</h3></div>
          <table class="table">
            <thead><tr><th>Product</th><th class="right">Unit</th><th class="right">Qty</th><th class="right">Total</th><th></th></tr></thead>
            <tbody>
              <tr v-for="i in cart" :key="i.id">
                <td>{{ i.name }}</td>
                <td class="right">{{ money(i.selling_price) }}</td>
                <td class="right">{{ i.quantity }}</td>
                <td class="right">{{ money(i.selling_price * i.quantity) }}</td>
                <td class="right"><button class="btn btn-danger btn-sm" @click="removeItem(i.id)">✕</button></td>
              </tr>
              <tr v-if="!cart.length"><td colspan="5" class="empty">No items yet — add products above.</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary -->
      <div class="card card-pad">
        <h3>Sale summary</h3>
        <div class="field">
          <label>Customer name <span class="muted">(optional)</span></label>
          <input v-model="customer.name" class="input" placeholder="Walk-in customer" />
        </div>
        <div class="field">
          <label>Customer phone <span class="muted">(optional)</span></label>
          <input v-model="customer.whatsapp" class="input" placeholder="+234…" />
          <p class="hint">If given, the sale is linked to this customer's history.</p>
        </div>
        <div class="field">
          <label>Note <span class="muted">(optional)</span></label>
          <input v-model="customer.note" class="input" placeholder="e.g. cash payment" />
        </div>

        <hr style="border: none; border-top: 1px solid var(--line); margin: 12px 0" />
        <div class="between" style="margin-bottom: 12px">
          <strong>Total</strong>
          <strong style="font-size: 1.25rem; color: var(--sky-700)">{{ money(total) }}</strong>
        </div>
        <button class="btn btn-success btn-block" :disabled="submitting || !cart.length" @click="completeSale">
          {{ submitting ? "Recording…" : "Complete sale & print receipt" }}
        </button>
        <p class="hint mt">This marks the sale as completed and opens the receipt to print.</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ps-field { position: relative; }
.ps-dropdown {
  position: absolute;
  left: 0;
  right: 0;
  top: 100%;
  z-index: 40;
  margin-top: 4px;
  background: #fff;
  border: 1px solid var(--line);
  border-radius: 10px;
  box-shadow: var(--shadow-lg);
  max-height: 300px;
  overflow-y: auto;
}
.ps-option {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  text-align: left;
  padding: 10px 12px;
  border: none;
  border-bottom: 1px solid var(--line);
  background: none;
  cursor: pointer;
  font-size: 0.9rem;
}
.ps-option:last-child { border-bottom: none; }
.ps-option:hover:not(:disabled),
.ps-option.active { background: var(--sky-50); }
.ps-option:disabled { opacity: 0.45; cursor: not-allowed; }
.ps-name { font-weight: 600; }
.ps-meta { white-space: nowrap; font-size: 0.8rem; }
.ps-empty { padding: 12px; color: var(--muted); font-size: 0.88rem; }
</style>
