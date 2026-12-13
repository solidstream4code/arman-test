<script setup>
import { ref, onMounted, watch } from "vue";
import api, { mediaUrl } from "@/api";
import { useToast } from "@/stores/toast";

const toast = useToast();
const products = ref([]);
const categories = ref([]);
const loading = ref(true);
const search = ref("");
const category = ref("");
const includeInactive = ref(false);

async function load() {
  loading.value = true;
  try {
    const params = { include_inactive: includeInactive.value ? 1 : "", include_hidden: 1, page_size: 1000 };
    if (search.value) params.search = search.value;
    if (category.value) params.category = category.value;
    const { data } = await api.get("/products/", { params });
    products.value = data.results || data;
  } finally {
    loading.value = false;
  }
}

async function loadCategories() {
  const { data } = await api.get("/categories/", { params: { page_size: 1000 } });
  categories.value = data.results || data;
}

async function remove(p) {
  if (!confirm(`Archive "${p.name}"? It will be hidden from the store but kept in the archive, where you can restore it anytime.`)) return;
  try {
    const { data } = await api.delete(`/products/${p.id}/`);
    toast.success(data?.detail || "Product deleted.");
    load();
  } catch {
    toast.error("Could not delete product.");
  }
}

async function restore(p) {
  try {
    await api.post(`/products/${p.id}/restore/`);
    toast.success(`"${p.name}" restored — it's back in the store.`);
    load();
  } catch {
    toast.error("Could not restore product.");
  }
}

async function toggleVisibility(p) {
  try {
    const { data } = await api.post(`/products/${p.id}/visibility/`, { is_visible: !p.is_visible });
    p.is_visible = data.product.is_visible;
    toast.success(data.detail);
  } catch {
    toast.error("Could not change visibility.");
  }
}

const bulkPercent = ref(0);
const applyingBulk = ref(false);

async function applyBulkDiscount() {
  const pct = Number(bulkPercent.value);
  if (Number.isNaN(pct) || pct < 0 || pct >= 100) {
    toast.error("Enter a percentage between 0 and 99.");
    return;
  }
  const msg = pct === 0
    ? "Remove the discount from ALL products?"
    : `Apply ${pct}% off to ALL products? This overwrites any existing per-product discounts.`;
  if (!confirm(msg)) return;
  applyingBulk.value = true;
  try {
    const { data } = await api.post("/products/bulk-discount/", { percent: pct });
    toast.success(data.detail);
    load();
  } catch (e) {
    toast.error(e.response?.data?.detail || "Could not apply discount.");
  } finally {
    applyingBulk.value = false;
  }
}

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG");

// --- CSV export -----------------------------------------------------------
const downloading = ref(false);

function availabilityOf(p) {
  if (!p.is_active) return "Archived";
  if (!p.is_visible) return "Hidden";
  if (p.is_out_of_stock) return "Out of stock";
  if (p.is_low_stock) return "Low stock";
  return "In stock";
}

function csvCell(v) {
  const s = v == null ? "" : String(v);
  return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

async function exportCsv() {
  downloading.value = true;
  try {
    // Fetch only products live in the store (active + visible) — excludes
    // hidden and archived — following pagination.
    let all = [];
    let url = "/products/";
    let params = { page_size: 1000 };
    while (url) {
      const { data } = await api.get(url, { params });
      all = all.concat(data.results || data);
      url = (data && data.next) || null; // DRF `next` is an absolute URL
      params = undefined;
    }

    const header = ["Name", "Category", "Cost Price", "Selling Price", "Discount Price", "Availability", "Image URL"];
    const rows = all.map((p) => [
      p.name,
      p.category_name || "",
      p.cost_price,
      p.selling_price,
      p.is_on_discount ? p.discount_price : "",
      availabilityOf(p),
      p.image ? mediaUrl(p.image) : "",
    ]);
    const csv = [header, ...rows].map((r) => r.map(csvCell).join(",")).join("\r\n");

    // Prepend a BOM so Excel reads UTF-8 (₦ and accents) correctly.
    const blob = new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8;" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `arman-products-${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
    toast.success(`Exported ${all.length} products to CSV.`);
  } catch (e) {
    toast.error("Could not export products.");
  } finally {
    downloading.value = false;
  }
}

let t;
watch(search, () => { clearTimeout(t); t = setTimeout(load, 300); });
watch([category, includeInactive], load);
onMounted(() => { load(); loadCategories(); });
</script>

<template>
  <div>
    <div class="between mb wrap">
      <h1 class="page-title">Products</h1>
      <div class="center" style="gap: 8px">
        <button class="btn btn-outline" :disabled="downloading" @click="exportCsv">
          {{ downloading ? "Exporting…" : "⬇ Download CSV" }}
        </button>
        <router-link :to="{ name: 'product-new' }" class="btn">+ Add Product</router-link>
      </div>
    </div>

    <div class="card card-pad mb">
      <div class="flex wrap" style="gap: 12px; align-items: center">
        <input v-model="search" class="input" placeholder="Search name, description, code…" style="max-width: 320px" />
        <select v-model="category" class="input" style="max-width: 200px">
          <option value="">All categories</option>
          <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
        </select>
        <label class="center" style="font-size: 0.85rem; gap: 6px">
          <input type="checkbox" v-model="includeInactive" style="width: auto" /> Show archived
        </label>
      </div>
    </div>

    <div class="card card-pad mb">
      <div class="flex wrap" style="gap: 12px; align-items: flex-end">
        <div>
          <div style="font-weight: 600; margin-bottom: 2px">Store-wide discount</div>
          <div class="muted" style="font-size: 0.8rem">Apply one % off to every product at once. Set to 0 to remove all discounts.</div>
        </div>
        <div class="center" style="gap: 8px; margin-left: auto">
          <div class="center" style="gap: 4px">
            <input v-model.number="bulkPercent" type="number" min="0" max="99" class="input" style="width: 90px" />
            <span class="muted">% off</span>
          </div>
          <button class="btn" :disabled="applyingBulk" @click="applyBulkDiscount">
            {{ applyingBulk ? "Applying…" : bulkPercent > 0 ? "Apply to all" : "Clear all discounts" }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

    <div v-else class="card">
      <table class="table">
        <thead>
          <tr><th>Product</th><th>Code</th><th>Category</th><th class="right">Qty</th><th class="right">Cost</th><th class="right">Price</th><th class="right">Profit/unit</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="p in products" :key="p.id">
            <td>
              <div class="center">
                <img v-if="p.image" :src="mediaUrl(p.image)" style="width: 38px; height: 38px; border-radius: 8px; object-fit: cover" />
                <div v-else style="width: 38px; height: 38px; border-radius: 8px; background: var(--sky-100); display: flex; align-items: center; justify-content: center">🧴</div>
                <div>
                  <router-link :to="{ name: 'admin-product', params: { id: p.id } }"><strong>{{ p.name }}</strong></router-link>
                  <span v-if="!p.is_active" class="badge badge-gray" style="margin-left: 6px">Archived</span>
                  <span v-else-if="!p.is_visible" class="badge badge-amber" style="margin-left: 6px">Hidden</span>
                </div>
              </div>
            </td>
            <td class="muted">{{ p.item_code }}</td>
            <td>{{ p.category_name || "—" }}</td>
            <td class="right">
              <span class="badge" :class="p.is_out_of_stock ? 'badge-red' : p.is_low_stock ? 'badge-amber' : 'badge-green'">{{ p.quantity }}</span>
            </td>
            <td class="right">{{ money(p.cost_price) }}</td>
            <td class="right">
              <template v-if="p.is_on_discount">
                <strong>{{ money(p.discount_price) }}</strong>
                <span class="badge badge-red" style="margin-left: 4px">-{{ p.discount_percent }}%</span>
                <div class="muted" style="font-size: 0.72rem"><del>{{ money(p.selling_price) }}</del></div>
              </template>
              <span v-else>{{ money(p.selling_price) }}</span>
            </td>
            <td class="right">{{ money(p.profit_per_unit) }}</td>
            <td class="right">
              <div class="center" style="justify-content: flex-end; gap: 4px">
                <button v-if="p.is_active" class="btn btn-outline btn-sm" @click="toggleVisibility(p)">{{ p.is_visible ? "Hide" : "Show" }}</button>
                <router-link :to="{ name: 'product-edit', params: { id: p.id } }" class="btn btn-outline btn-sm">Edit</router-link>
                <button v-if="!p.is_active" class="btn btn-success btn-sm" @click="restore(p)">Restore</button>
                <button v-else class="btn btn-danger btn-sm" @click="remove(p)">Delete</button>
              </div>
            </td>
          </tr>
          <tr v-if="!products.length"><td colspan="8" class="empty">No products found.</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
