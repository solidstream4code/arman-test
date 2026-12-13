<script setup>
import { ref, onMounted, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import api, { mediaUrl } from "@/api";
import { useToast } from "@/stores/toast";
import { useConfig } from "@/stores/config";
import StatusBadge from "@/components/StatusBadge.vue";

const route = useRoute();
const router = useRouter();
const toast = useToast();
const config = useConfig();

const order = ref(null);
const loading = ref(true);
const updating = ref(false);

async function load() {
  loading.value = true;
  const { data } = await api.get(`/orders/${route.params.id}/`);
  order.value = data;
  loading.value = false;
}

async function setStatus(status) {
  updating.value = true;
  try {
    const { data } = await api.patch(`/orders/${route.params.id}/status/`, { status });
    order.value = { ...order.value, ...data };
    toast.success(`Order marked ${status}.`);
  } catch (e) {
    toast.error(e.response?.data?.detail || "Update failed.");
  } finally {
    updating.value = false;
  }
}

async function generateReceipt() {
  try {
    await api.patch(`/orders/${route.params.id}/generate-receipt/`);
    router.push({ name: "receipt", params: { id: route.params.id } });
  } catch (e) {
    toast.error(e.response?.data?.detail || "Could not generate receipt.");
  }
}

// Dashboard → WhatsApp notification: a click-to-chat link to the admin number
// with the order summary prefilled (no paid API needed).
const whatsappLink = computed(() => {
  if (!order.value || !config.store) return "#";
  const o = order.value;
  const lines = [
    `*New order ${o.order_number}* — ${config.store.name}`,
    `Customer: ${o.customer_detail?.name} (${o.customer_detail?.whatsapp_number})`,
    `Fulfillment: ${o.fulfillment_method}`,
    o.fulfillment_method === "delivery" ? `Address: ${o.delivery_address}` : "",
    `Items:`,
    ...o.items.map((i) => `- ${i.quantity} x ${i.product_name} = ₦${Number(i.total_price).toLocaleString()}`),
    `Total: ₦${Number(o.total_amount).toLocaleString()}`,
    `Status: ${o.status}`,
  ].filter(Boolean);
  const num = config.store.admin_whatsapp.replace(/[^0-9]/g, "");
  return `https://wa.me/${num}?text=${encodeURIComponent(lines.join("\n"))}`;
});

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
const isImage = (url) => /\.(jpg|jpeg|png|webp|gif)$/i.test(url || "");
onMounted(load);
</script>

<template>
  <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

  <div v-else-if="order">
    <div class="between mb wrap">
      <div class="center" style="gap: 12px">
        <h1 class="page-title" style="margin: 0">{{ order.order_number }}</h1>
        <StatusBadge :status="order.status" />
        <span class="badge" :class="order.source === 'in_store' ? 'badge-amber' : 'badge-blue'">{{ order.source === 'in_store' ? 'In-store' : 'Online' }}</span>
      </div>
      <router-link :to="{ name: 'orders' }" class="btn btn-ghost">← Back to orders</router-link>
    </div>

    <div class="grid r-cols" style="grid-template-columns: 1fr 340px; align-items: start">
      <!-- Left: items + customer -->
      <div>
        <div class="card">
          <div class="card-pad"><h3 style="margin: 0">Items</h3></div>
          <table class="table">
            <thead><tr><th>Product</th><th class="right">Qty</th><th class="right">Unit</th><th class="right">Total</th></tr></thead>
            <tbody>
              <tr v-for="i in order.items" :key="i.id">
                <td>{{ i.product_name }} <span class="muted">({{ i.item_code }})</span></td>
                <td class="right">{{ i.quantity }}</td>
                <td class="right">{{ money(i.unit_price) }}</td>
                <td class="right">{{ money(i.total_price) }}</td>
              </tr>
            </tbody>
            <tfoot>
              <tr><td colspan="3" class="right"><strong>Grand total</strong></td><td class="right"><strong>{{ money(order.total_amount) }}</strong></td></tr>
            </tfoot>
          </table>
        </div>

        <div class="card mt card-pad">
          <h3>Customer</h3>
          <p style="margin: 4px 0"><strong>{{ order.customer_detail?.name }}</strong></p>
          <p class="muted" style="margin: 4px 0">📱 {{ order.customer_detail?.whatsapp_number }}</p>
          <p class="muted" style="margin: 4px 0" v-if="order.customer_detail?.email">✉️ {{ order.customer_detail.email }}</p>
          <p class="muted" style="margin: 4px 0">
            Method: {{ order.fulfillment_method === "delivery" ? "Delivery" : "Pickup" }}
            <span v-if="order.fulfillment_method === 'delivery'"> &rarr; {{ order.delivery_address }}</span>
          </p>
          <p class="muted" style="margin: 4px 0" v-if="order.note">📝 {{ order.note }}</p>
          <router-link :to="{ name: 'customer-detail', params: { id: order.customer } }" class="btn btn-outline btn-sm mt">View customer</router-link>
        </div>

        <div class="card mt card-pad">
          <h3>Payment Proof</h3>
          <div v-if="order.payment_proof">
            <a v-if="!isImage(order.payment_proof)" :href="mediaUrl(order.payment_proof)" target="_blank" class="btn btn-outline">📄 Open uploaded file</a>
            <a v-else :href="mediaUrl(order.payment_proof)" target="_blank">
              <img :src="mediaUrl(order.payment_proof)" style="max-width: 320px; border-radius: 10px; border: 1px solid var(--line)" />
            </a>
          </div>
          <p v-else class="muted">No payment proof uploaded.</p>
        </div>
      </div>

      <!-- Right: actions -->
      <div class="card card-pad">
        <h3>Order Actions</h3>
        <p class="muted" style="font-size: 0.84rem">Stock is reduced when you confirm payment, and restored if you cancel/refund afterward.</p>

        <div class="grid" style="gap: 8px; margin-top: 12px">
          <button class="btn" :disabled="updating || order.status === 'confirmed'" @click="setStatus('confirmed')">✅ Confirm payment (reduce stock)</button>
          <button class="btn btn-success" :disabled="updating || order.status === 'satisfied'" @click="setStatus('satisfied')">🎉 Mark satisfied / completed</button>
          <button class="btn btn-outline" :disabled="updating" @click="setStatus('payment_uploaded')">↩︎ Set payment uploaded</button>
          <button class="btn btn-danger" :disabled="updating || order.status === 'cancelled'" @click="setStatus('cancelled')">✖ Cancel order</button>
          <button class="btn btn-danger" :disabled="updating || order.status === 'refunded'" @click="setStatus('refunded')">💸 Refund order</button>
        </div>

        <hr style="border: none; border-top: 1px solid var(--line); margin: 16px 0" />

        <a :href="whatsappLink" target="_blank" class="btn btn-outline btn-block mb">💬 Notify on WhatsApp</a>

        <button v-if="['confirmed', 'satisfied'].includes(order.status)" class="btn btn-block" @click="generateReceipt">🧾 {{ order.has_receipt ? "View / Regenerate receipt" : "Generate receipt" }}</button>
        <p v-else class="hint">Receipt becomes available once payment is confirmed.</p>
      </div>
    </div>
  </div>
</template>
