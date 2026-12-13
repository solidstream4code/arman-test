<script setup>
import { ref, onMounted, watch } from "vue";
import api from "@/api";
import StatusBadge from "@/components/StatusBadge.vue";
import DateRangePicker from "@/components/DateRangePicker.vue";

const orders = ref([]);
const loading = ref(true);
const search = ref("");
const filter = ref("all");

const filters = [
  { key: "all", label: "All" },
  { key: "pending", label: "Pending" },
  { key: "payment_uploaded", label: "Payment Uploaded" },
  { key: "confirmed", label: "Confirmed" },
  { key: "satisfied", label: "Satisfied" },
  { key: "online", label: "Online" },
  { key: "in_store", label: "In-store" },
  { key: "pickup", label: "Pickup" },
  { key: "delivery", label: "Delivery" },
  { key: "cancelled", label: "Cancelled" },
  { key: "refunded", label: "Refunded" },
];

async function load() {
  loading.value = true;
  const params = { ...rangeParams, page_size: 1000 };
  if (["online", "in_store"].includes(filter.value)) params.source = filter.value;
  else if (["pickup", "delivery"].includes(filter.value)) params.fulfillment_method = filter.value;
  else if (filter.value !== "all") params.status = filter.value;
  if (search.value) params.search = search.value;
  const { data } = await api.get("/orders/", { params });
  orders.value = data.results || data;
  loading.value = false;
}

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG");
let rangeParams = { range: "all" };
function onRange(p) { rangeParams = p; load(); }
let t;
watch(search, () => { clearTimeout(t); t = setTimeout(load, 300); });
watch(filter, load);
onMounted(load);
</script>

<template>
  <div>
    <h1 class="page-title mb">Orders</h1>

    <DateRangePicker initial="all" @change="onRange" />

    <div class="card card-pad mb">
      <input v-model="search" class="input mb" placeholder="Search order number, customer name or WhatsApp…" style="max-width: 380px" />
      <div class="flex wrap" style="gap: 6px">
        <button v-for="f in filters" :key="f.key" :class="['btn btn-sm', filter === f.key ? '' : 'btn-outline']" @click="filter = f.key">{{ f.label }}</button>
      </div>
    </div>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>
    <div v-else class="card">
      <table class="table">
        <thead><tr><th>Order</th><th>Source</th><th>Customer</th><th>Fulfillment</th><th>Status</th><th class="right">Total</th><th>Date</th></tr></thead>
        <tbody>
          <tr v-for="o in orders" :key="o.id" @click="$router.push({ name: 'order-detail', params: { id: o.id } })" style="cursor: pointer">
            <td><strong>{{ o.order_number }}</strong></td>
            <td><span class="badge" :class="o.source === 'in_store' ? 'badge-amber' : 'badge-blue'">{{ o.source === 'in_store' ? 'In-store' : 'Online' }}</span></td>
            <td>{{ o.customer_detail?.name }}<br /><span class="muted" style="font-size: 0.8rem">{{ o.customer_detail?.whatsapp_number }}</span></td>
            <td><span class="badge" :class="o.fulfillment_method === 'delivery' ? 'badge-blue' : 'badge-gray'">{{ o.fulfillment_method }}</span></td>
            <td><StatusBadge :status="o.status" /></td>
            <td class="right">{{ money(o.total_amount) }}</td>
            <td class="muted">{{ new Date(o.created_at).toLocaleString() }}</td>
          </tr>
          <tr v-if="!orders.length"><td colspan="7" class="empty">No orders found.</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
