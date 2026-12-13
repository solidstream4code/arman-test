<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import api from "@/api";
import StatusBadge from "@/components/StatusBadge.vue";

const route = useRoute();
const customer = ref(null);
const orders = ref([]);
const loading = ref(true);

onMounted(async () => {
  const [c, o] = await Promise.all([
    api.get(`/customers/${route.params.id}/`),
    api.get(`/customers/${route.params.id}/orders/`),
  ]);
  customer.value = c.data;
  orders.value = o.data;
  loading.value = false;
});

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
</script>

<template>
  <div v-if="loading" class="loading-box"><div class="spinner"></div></div>
  <div v-else-if="customer">
    <div class="between mb">
      <h1 class="page-title">{{ customer.name }}</h1>
      <router-link :to="{ name: 'customers' }" class="btn btn-ghost">← Back</router-link>
    </div>

    <div class="grid mb" style="grid-template-columns: repeat(auto-fit, minmax(170px, 1fr))">
      <div class="stat"><div class="label">Total Orders</div><div class="value">{{ customer.total_orders }}</div></div>
      <div class="stat"><div class="label">Total Spent</div><div class="value green">{{ money(customer.total_spent) }}</div></div>
      <div class="stat"><div class="label">WhatsApp</div><div class="value" style="font-size: 1rem">{{ customer.whatsapp_number }}</div></div>
      <div class="stat"><div class="label">Last Purchase</div><div class="value" style="font-size: 1rem">{{ customer.last_purchase_date ? new Date(customer.last_purchase_date).toLocaleDateString() : "—" }}</div></div>
    </div>

    <div class="card card-pad mb">
      <p class="muted" style="margin: 4px 0" v-if="customer.email">✉️ {{ customer.email }}</p>
      <p class="muted" style="margin: 4px 0" v-if="customer.location">📍 {{ customer.location }}</p>
    </div>

    <div class="card">
      <div class="card-pad"><h3 style="margin: 0">Purchase History</h3></div>
      <table class="table">
        <thead><tr><th>Order</th><th>Items</th><th>Status</th><th class="right">Total</th><th>Date</th></tr></thead>
        <tbody>
          <tr v-for="o in orders" :key="o.id" @click="$router.push({ name: 'order-detail', params: { id: o.id } })" style="cursor: pointer">
            <td><strong>{{ o.order_number }}</strong></td>
            <td class="muted">{{ o.items.map(i => `${i.quantity}× ${i.product_name}`).join(", ") }}</td>
            <td><StatusBadge :status="o.status" /></td>
            <td class="right">{{ money(o.total_amount) }}</td>
            <td class="muted">{{ new Date(o.created_at).toLocaleDateString() }}</td>
          </tr>
          <tr v-if="!orders.length"><td colspan="5" class="empty">No orders.</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
