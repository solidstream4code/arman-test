<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import api, { mediaUrl } from "@/api";
import { useToast } from "@/stores/toast";
import Modal from "@/components/Modal.vue";

const route = useRoute();
const toast = useToast();
const product = ref(null);
const suppliers = ref([]);
const loading = ref(true);
const showRestock = ref(false);
const saving = ref(false);

const restock = ref({ quantity_added: 1, cost_price: 0, selling_price: 0, supplier: "", note: "" });

async function load() {
  loading.value = true;
  const { data } = await api.get(`/products/${route.params.id}/`);
  product.value = data;
  restock.value.cost_price = data.cost_price;
  restock.value.selling_price = data.selling_price;
  restock.value.supplier = data.supplier || "";
  loading.value = false;
}

async function loadSuppliers() {
  const { data } = await api.get("/suppliers/");
  suppliers.value = data.results || data;
}

async function submitRestock() {
  saving.value = true;
  try {
    await api.post(`/products/${route.params.id}/restock/`, { ...restock.value });
    toast.success("Restock recorded. Selling price updated for all units.");
    showRestock.value = false;
    load();
  } catch (e) {
    toast.error(e.response?.data?.detail || "Restock failed.");
  } finally {
    saving.value = false;
  }
}

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
onMounted(() => { load(); loadSuppliers(); });
</script>

<template>
  <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

  <div v-else-if="product">
    <div class="between mb wrap">
      <h1 class="page-title">{{ product.name }}</h1>
      <div class="center" style="gap: 8px">
        <button class="btn btn-success" @click="showRestock = true">📦 Restock</button>
        <router-link :to="{ name: 'product-edit', params: { id: product.id } }" class="btn btn-outline">Edit</router-link>
        <router-link :to="{ name: 'admin-products' }" class="btn btn-ghost">← Back</router-link>
      </div>
    </div>

    <div class="grid r-cols" style="grid-template-columns: 320px 1fr; align-items: start">
      <div class="card card-pad">
        <img v-if="product.image" :src="mediaUrl(product.image)" style="width: 100%; border-radius: 10px; object-fit: contain; aspect-ratio: 1; background: #fff; padding: 8px" />
        <div v-else style="aspect-ratio: 1; background: var(--sky-100); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 3rem">🧴</div>
        <div class="mt">
          <span class="badge badge-blue">{{ product.item_code }}</span>
          <span v-if="product.category_name" class="badge badge-gray" style="margin-left: 6px">{{ product.category_name }}</span>
        </div>
        <div v-if="product.description" class="mt product-desc" v-html="product.description"></div>
        <p v-else class="mt muted">No description.</p>
        <table style="width: 100%; font-size: 0.9rem; margin-top: 8px">
          <tr><td class="muted" style="padding: 4px 0">Available</td><td class="right"><span class="badge" :class="product.is_out_of_stock ? 'badge-red' : product.is_low_stock ? 'badge-amber' : 'badge-green'">{{ product.quantity }}</span></td></tr>
          <tr><td class="muted" style="padding: 4px 0">Low stock level</td><td class="right">{{ product.low_stock_level }}</td></tr>
          <tr><td class="muted" style="padding: 4px 0">Supplier</td><td class="right">{{ product.supplier_name || "—" }}</td></tr>
        </table>
      </div>

      <div>
        <!-- Accounting metrics -->
        <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(150px, 1fr))">
          <div class="stat"><div class="label">Cost price</div><div class="value">{{ money(product.cost_price) }}</div></div>
          <div class="stat"><div class="label">Selling price</div><div class="value sky">{{ money(product.selling_price) }}</div></div>
          <div class="stat"><div class="label">Profit / unit</div><div class="value green">{{ money(product.profit_per_unit) }}</div></div>
          <div class="stat"><div class="label">Units sold</div><div class="value">{{ product.total_units_sold }}</div></div>
          <div class="stat"><div class="label">Total revenue</div><div class="value">{{ money(product.total_revenue) }}</div></div>
          <div class="stat"><div class="label">Total profit</div><div class="value green">{{ money(product.total_profit) }}</div></div>
          <div class="stat"><div class="label">Inventory value</div><div class="value">{{ money(product.total_cost_value) }}</div></div>
          <div class="stat"><div class="label">Expenses</div><div class="value">{{ money(product.total_expenses) }}</div></div>
        </div>

        <!-- Restock history -->
        <div class="card mt">
          <div class="card-pad"><h3 style="margin: 0">Restock History</h3></div>
          <table class="table">
            <thead><tr><th>Date</th><th class="right">Qty</th><th class="right">Cost</th><th class="right">Selling</th><th class="right">Batch total</th><th>Supplier</th></tr></thead>
            <tbody>
              <tr v-for="r in product.restock_history" :key="r.id">
                <td class="muted">{{ new Date(r.created_at).toLocaleDateString() }}</td>
                <td class="right">+{{ r.quantity_added }}</td>
                <td class="right">{{ money(r.cost_price) }}</td>
                <td class="right">{{ money(r.selling_price) }}</td>
                <td class="right">{{ money(r.total_cost) }}</td>
                <td>{{ r.supplier_name || "—" }}</td>
              </tr>
              <tr v-if="!product.restock_history.length"><td colspan="6" class="empty">No restocks yet.</td></tr>
            </tbody>
          </table>
        </div>

        <!-- Sales history -->
        <div class="card mt">
          <div class="card-pad"><h3 style="margin: 0">Sales History</h3></div>
          <table class="table">
            <thead><tr><th>Order</th><th class="right">Qty</th><th class="right">Unit</th><th class="right">Total</th><th class="right">Profit</th><th>Date</th></tr></thead>
            <tbody>
              <tr v-for="(s, i) in product.sales_history" :key="i">
                <td><strong>{{ s.order_number }}</strong></td>
                <td class="right">{{ s.quantity }}</td>
                <td class="right">{{ money(s.unit_price) }}</td>
                <td class="right">{{ money(s.total_price) }}</td>
                <td class="right">{{ money(s.profit) }}</td>
                <td class="muted">{{ new Date(s.date).toLocaleDateString() }}</td>
              </tr>
              <tr v-if="!product.sales_history.length"><td colspan="6" class="empty">No sales yet.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Restock modal -->
    <Modal v-if="showRestock" title="Restock Product" @close="showRestock = false">
      <p class="muted" style="margin-top: 0">
        Adds quantity and updates the selling price for <strong>all units</strong> of this product.
        The batch cost is recorded as an inventory expense; existing stock cost is unchanged.
      </p>
      <div class="field">
        <label>Quantity to add *</label>
        <input v-model.number="restock.quantity_added" type="number" min="1" class="input" />
      </div>
      <div class="grid r-cols" style="grid-template-columns: 1fr 1fr">
        <div class="field">
          <label>Batch cost price (₦) *</label>
          <input v-model.number="restock.cost_price" type="number" step="0.01" min="0" class="input" />
        </div>
        <div class="field">
          <label>New selling price (₦) *</label>
          <input v-model.number="restock.selling_price" type="number" step="0.01" min="0" class="input" />
        </div>
      </div>
      <div class="field">
        <label>Supplier (optional)</label>
        <select v-model="restock.supplier" class="input">
          <option value="">— None —</option>
          <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select>
      </div>
      <div class="field">
        <label>Note (optional)</label>
        <textarea v-model="restock.note" class="input"></textarea>
      </div>
      <template #footer>
        <button class="btn btn-outline" @click="showRestock = false">Cancel</button>
        <button class="btn btn-success" :disabled="saving" @click="submitRestock">{{ saving ? "Saving…" : "Confirm restock" }}</button>
      </template>
    </Modal>
  </div>
</template>
