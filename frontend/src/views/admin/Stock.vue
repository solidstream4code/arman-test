<script setup>
import { ref, onMounted, computed } from "vue";
import api from "@/api";
import DateRangePicker from "@/components/DateRangePicker.vue";

const products = ref([]);
const movement = ref(null);
const loading = ref(true);
const tab = ref("all");
const search = ref("");
let rangeParams = { range: "month" };

async function loadProducts() {
  const { data } = await api.get("/products/", { params: { include_inactive: 1, include_hidden: 1, page_size: 500 } });
  products.value = (data.results || data).filter((p) => p.is_active);
}
async function loadMovement() {
  const { data } = await api.get("/dashboard/stock-movement/", { params: rangeParams });
  movement.value = data;
}
async function load() {
  loading.value = true;
  try {
    await Promise.all([loadProducts(), loadMovement()]);
  } finally {
    loading.value = false;
  }
}
// Only stock movement is period-based; current inventory doesn't change with date.
function onRange(p) {
  rangeParams = p;
  loadMovement();
}

onMounted(load);

const filtered = computed(() => {
  let list = products.value;
  if (tab.value === "low") list = list.filter((p) => p.is_low_stock && !p.is_out_of_stock);
  else if (tab.value === "out") list = list.filter((p) => p.is_out_of_stock);
  const q = search.value.trim().toLowerCase();
  if (q) {
    list = list.filter(
      (p) => p.name.toLowerCase().includes(q) || (p.item_code || "").toLowerCase().includes(q)
    );
  }
  return list;
});

const totals = computed(() => ({
  all: products.value.length,
  low: products.value.filter((p) => p.is_low_stock && !p.is_out_of_stock).length,
  out: products.value.filter((p) => p.is_out_of_stock).length,
  value: products.value.reduce((s, p) => s + p.quantity * Number(p.cost_price), 0),
  units: products.value.reduce((s, p) => s + p.quantity, 0),
}));

const perProduct = computed(() => movement.value?.per_product || {});
const soldFor = (id) => perProduct.value[String(id)]?.sold || 0;
const restockedFor = (id) => perProduct.value[String(id)]?.restocked || 0;

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG");
</script>

<template>
  <div>
    <h1 class="page-title mb">Stock Management</h1>

    <DateRangePicker initial="month" @change="onRange" />

    <!-- Movement (selected period) -->
    <div class="grid mb" style="grid-template-columns: repeat(auto-fit, minmax(170px, 1fr))" v-if="movement">
      <div class="stat"><div class="label">Units Sold</div><div class="value sky">{{ movement.units_sold }}</div><div class="stat-sub">{{ movement.range.label }}</div></div>
      <div class="stat"><div class="label">Units Restocked</div><div class="value green">{{ movement.units_restocked }}</div><div class="stat-sub">{{ movement.range.label }}</div></div>
      <div class="stat"><div class="label">Restock Cost</div><div class="value">{{ money(movement.restock_cost) }}</div><div class="stat-sub">{{ movement.range.label }}</div></div>
    </div>

    <!-- Current inventory snapshot -->
    <h3 style="margin-bottom: 10px">Current Inventory <span class="muted" style="font-weight: 400; font-size: 0.85rem">(live)</span></h3>
    <div class="grid mb" style="grid-template-columns: repeat(auto-fit, minmax(160px, 1fr))">
      <div :class="['stat stat-clickable', { active: tab === 'all' }]" @click="tab = 'all'">
        <div class="label">Total Products</div><div class="value">{{ totals.all }}</div>
        <div class="stat-hint">View all</div>
      </div>
      <div class="stat"><div class="label">Units In Stock</div><div class="value sky">{{ totals.units }}</div></div>
      <div class="stat"><div class="label">Inventory Value</div><div class="value">{{ money(totals.value) }}</div></div>
      <div :class="['stat stat-clickable', { active: tab === 'low' }]" @click="tab = 'low'">
        <div class="label">Low Stock</div><div class="value" style="color: var(--amber)">{{ totals.low }}</div>
        <div class="stat-hint">Filter low stock</div>
      </div>
      <div :class="['stat stat-clickable', { active: tab === 'out' }]" @click="tab = 'out'">
        <div class="label">Out of Stock</div><div class="value" style="color: var(--red)">{{ totals.out }}</div>
        <div class="stat-hint">Filter out of stock</div>
      </div>
    </div>

    <div class="card">
      <div class="card-pad" style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px; border-bottom: 1px solid var(--line)">
        <button :class="['btn btn-sm', tab === 'all' ? '' : 'btn-outline']" @click="tab = 'all'">All ({{ totals.all }})</button>
        <button :class="['btn btn-sm', tab === 'low' ? '' : 'btn-outline']" @click="tab = 'low'">Low ({{ totals.low }})</button>
        <button :class="['btn btn-sm', tab === 'out' ? '' : 'btn-outline']" @click="tab = 'out'">Out ({{ totals.out }})</button>
        <input v-model="search" class="input" placeholder="Search products by name or code…" style="margin-left: auto; max-width: 280px; min-width: 160px" />
      </div>

      <div v-if="loading" class="loading-box"><div class="spinner"></div></div>
      <table v-else class="table">
        <thead>
          <tr><th>Product</th><th>Code</th><th class="right">Qty</th><th class="right">Sold</th><th class="right">Restocked</th><th class="right">Cost</th><th class="right">Price</th><th class="right">Stock value</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="p in filtered" :key="p.id">
            <td><router-link :to="{ name: 'admin-product', params: { id: p.id } }"><strong>{{ p.name }}</strong></router-link></td>
            <td class="muted">{{ p.item_code }}</td>
            <td class="right"><span class="badge" :class="p.is_out_of_stock ? 'badge-red' : p.is_low_stock ? 'badge-amber' : 'badge-green'">{{ p.quantity }}</span></td>
            <td class="right">{{ soldFor(p.id) }}</td>
            <td class="right" style="color: var(--green)">{{ restockedFor(p.id) ? "+" + restockedFor(p.id) : "—" }}</td>
            <td class="right">{{ money(p.cost_price) }}</td>
            <td class="right">{{ money(p.selling_price) }}</td>
            <td class="right">{{ money(p.quantity * p.cost_price) }}</td>
            <td class="right"><router-link :to="{ name: 'admin-product', params: { id: p.id } }" class="btn btn-outline btn-sm">Restock</router-link></td>
          </tr>
          <tr v-if="!filtered.length"><td colspan="9" class="empty">No products in this view.</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.stat-clickable {
  cursor: pointer;
  position: relative;
  transition: transform 0.12s, box-shadow 0.12s, border-color 0.12s;
}
.stat-clickable:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-lg);
  border-color: var(--sky-300);
}
.stat-clickable.active {
  border-color: var(--sky-500);
  box-shadow: 0 0 0 3px var(--sky-100);
}
.stat-hint {
  font-size: 0.72rem;
  color: var(--sky-600);
  font-weight: 600;
  margin-top: 8px;
}
.stat-sub {
  font-size: 0.72rem;
  color: var(--muted);
  margin-top: 4px;
}
</style>
