<script setup>
import { ref, onMounted } from "vue";
import api from "@/api";
import StatusBadge from "@/components/StatusBadge.vue";
import DateRangePicker from "@/components/DateRangePicker.vue";

const data = ref(null);
const loading = ref(true);
let params = { range: "month" };

async function load(p) {
  params = p || params;
  loading.value = true;
  try {
    const res = await api.get("/dashboard/summary/", { params });
    data.value = res.data;
  } finally {
    loading.value = false;
  }
}

onMounted(() => load(params));

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
</script>

<template>
  <div>
    <div class="between mb wrap">
      <div>
        <h1 class="page-title" style="margin: 0">Dashboard</h1>
        <p v-if="data" class="muted" style="margin: 2px 0 0; font-size: 0.85rem">
          Showing: <strong>{{ data.range.label }}</strong>
        </p>
      </div>
    </div>

    <DateRangePicker initial="month" @change="load" />

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

    <div v-else-if="data">
      <!-- Performance (selected period) -->
      <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(175px, 1fr))">
        <div class="stat"><div class="label">Sales</div><div class="value sky">{{ money(data.total_sales) }}</div></div>
        <div class="stat"><div class="label">Profit</div><div class="value green">{{ money(data.total_profit) }}</div></div>
        <div class="stat"><div class="label">Cost of Goods Sold</div><div class="value">{{ money(data.total_cost_of_goods) }}</div></div>
        <div class="stat"><div class="label">Items Sold</div><div class="value">{{ data.items_sold }}</div></div>
        <div class="stat"><div class="label">Orders</div><div class="value">{{ data.orders_total }}</div></div>
        <div class="stat"><div class="label">New Customers</div><div class="value">{{ data.new_customers }}</div></div>
      </div>

      <div class="grid mt" style="grid-template-columns: repeat(auto-fit, minmax(150px, 1fr))">
        <div class="stat"><div class="label">Pending Orders</div><div class="value" style="color: var(--amber)">{{ data.pending_orders }}</div></div>
        <div class="stat"><div class="label">Confirmed</div><div class="value">{{ data.confirmed_orders }}</div></div>
        <div class="stat"><div class="label">Satisfied</div><div class="value green">{{ data.satisfied_orders }}</div></div>
        <div class="stat"><div class="label">Cancelled</div><div class="value" style="color: var(--red)">{{ data.cancelled_orders }}</div></div>
        <div class="stat"><div class="label">Refunded</div><div class="value" style="color: var(--red)">{{ data.refunded_orders }}</div></div>
      </div>

      <!-- Current inventory snapshot (always "now") -->
      <h3 class="mt" style="margin-bottom: 10px">Current Inventory <span class="muted" style="font-weight: 400; font-size: 0.85rem">(live, not affected by the date filter)</span></h3>
      <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(150px, 1fr))">
        <div class="stat"><div class="label">Stock Value (Selling)</div><div class="value sky">{{ money(data.total_stock_retail_value) }}</div></div>
        <div class="stat"><div class="label">Total Products</div><div class="value">{{ data.total_products }}</div></div>
        <div class="stat"><div class="label">Items In Stock</div><div class="value">{{ data.total_quantity }}</div></div>
        <div class="stat"><div class="label">Low Stock</div><div class="value" style="color: var(--amber)">{{ data.low_stock_count }}</div></div>
      </div>

      <div class="grid mt r-cols" style="grid-template-columns: 1fr 1fr; align-items: start">
        <!-- Recent orders -->
        <div class="card">
          <div class="card-pad between">
            <h3 style="margin: 0">Recent Orders</h3>
            <router-link :to="{ name: 'orders' }" class="btn btn-outline btn-sm">View all</router-link>
          </div>
          <table class="table">
            <thead><tr><th>Order</th><th>Customer</th><th>Status</th><th class="right">Total</th></tr></thead>
            <tbody>
              <tr v-for="o in data.recent_orders" :key="o.id" @click="$router.push({ name: 'order-detail', params: { id: o.id } })" style="cursor: pointer">
                <td><strong>{{ o.order_number }}</strong></td>
                <td>{{ o.customer_detail?.name }}</td>
                <td><StatusBadge :status="o.status" /></td>
                <td class="right">{{ money(o.total_amount) }}</td>
              </tr>
              <tr v-if="!data.recent_orders.length"><td colspan="4" class="empty">No orders in this period</td></tr>
            </tbody>
          </table>
        </div>

        <!-- Low stock -->
        <div class="card">
          <div class="card-pad between">
            <h3 style="margin: 0">Low Stock Alerts</h3>
            <router-link :to="{ name: 'stock' }" class="btn btn-outline btn-sm">Stock</router-link>
          </div>
          <table class="table">
            <thead><tr><th>Product</th><th>Code</th><th class="right">Qty</th></tr></thead>
            <tbody>
              <tr v-for="p in data.low_stock_products" :key="p.id" @click="$router.push({ name: 'admin-product', params: { id: p.id } })" style="cursor: pointer">
                <td>{{ p.name }}</td>
                <td class="muted">{{ p.item_code }}</td>
                <td class="right"><span class="badge" :class="p.quantity === 0 ? 'badge-red' : 'badge-amber'">{{ p.quantity }}</span></td>
              </tr>
              <tr v-if="!data.low_stock_products.length"><td colspan="3" class="empty">All stock levels healthy ✅</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Recent sales activity -->
      <div class="card mt">
        <div class="card-pad"><h3 style="margin: 0">Sales Activity ({{ data.range.label }})</h3></div>
        <table class="table">
          <thead><tr><th>Order</th><th>Customer</th><th>Items</th><th class="right">Amount</th><th>Date</th></tr></thead>
          <tbody>
            <tr v-for="o in data.recent_sales" :key="o.id">
              <td><strong>{{ o.order_number }}</strong></td>
              <td>{{ o.customer_detail?.name }}</td>
              <td class="muted">{{ o.items.length }} item(s)</td>
              <td class="right">{{ money(o.total_amount) }}</td>
              <td class="muted">{{ new Date(o.created_at).toLocaleDateString() }}</td>
            </tr>
            <tr v-if="!data.recent_sales.length"><td colspan="5" class="empty">No sales in this period</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
