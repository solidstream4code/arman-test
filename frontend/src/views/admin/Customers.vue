<script setup>
import { ref, onMounted, watch } from "vue";
import api from "@/api";
import DateRangePicker from "@/components/DateRangePicker.vue";

const customers = ref([]);
const loading = ref(true);
const search = ref("");
let rangeParams = { range: "all" };

async function load() {
  loading.value = true;
  const params = { ...rangeParams, page_size: 1000 };
  if (search.value) params.search = search.value;
  const { data } = await api.get("/customers/", { params });
  customers.value = data.results || data;
  loading.value = false;
}

function onRange(p) { rangeParams = p; load(); }
const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG");
let t;
watch(search, () => { clearTimeout(t); t = setTimeout(load, 300); });
onMounted(load);
</script>

<template>
  <div>
    <div class="between mb wrap">
      <h1 class="page-title" style="margin: 0">Customers</h1>
      <span class="muted" style="font-size: 0.85rem">Filtered by date added</span>
    </div>
    <DateRangePicker initial="all" @change="onRange" />
    <div class="card card-pad mb">
      <input v-model="search" class="input" placeholder="Search by name, email or WhatsApp number…" style="max-width: 380px" />
    </div>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>
    <div v-else class="card">
      <table class="table">
        <thead><tr><th>Name</th><th>WhatsApp</th><th>Email</th><th class="right">Orders</th><th class="right">Total spent</th><th>Last purchase</th></tr></thead>
        <tbody>
          <tr v-for="c in customers" :key="c.id" @click="$router.push({ name: 'customer-detail', params: { id: c.id } })" style="cursor: pointer">
            <td><strong>{{ c.name }}</strong></td>
            <td>{{ c.whatsapp_number }}</td>
            <td class="muted">{{ c.email || "—" }}</td>
            <td class="right">{{ c.total_orders }}</td>
            <td class="right">{{ money(c.total_spent) }}</td>
            <td class="muted">{{ c.last_purchase_date ? new Date(c.last_purchase_date).toLocaleDateString() : "—" }}</td>
          </tr>
          <tr v-if="!customers.length"><td colspan="6" class="empty">No customers yet.</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
