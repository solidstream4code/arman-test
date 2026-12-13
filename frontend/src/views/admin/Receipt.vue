<script setup>
import { ref, onMounted, nextTick } from "vue";
import { useRoute } from "vue-router";
import api from "@/api";

const route = useRoute();
const data = ref(null);
const loading = ref(true);
const mode = ref("thermal"); // "thermal" (58mm POS) or "standard" (A4)

onMounted(async () => {
  const res = await api.get(`/orders/${route.params.id}/receipt/`);
  data.value = res.data;
  loading.value = false;
});

const money = (v) =>
  "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
const dt = (v) => new Date(v).toLocaleString();

// Inject the correct @page size for the selected mode, then print.
function printReceipt() {
  let styleEl = document.getElementById("print-page-style");
  if (!styleEl) {
    styleEl = document.createElement("style");
    styleEl.id = "print-page-style";
    document.head.appendChild(styleEl);
  }
  styleEl.textContent =
    mode.value === "thermal"
      ? "@media print { @page { size: 58mm auto; margin: 0; } }"
      : "@media print { @page { size: auto; margin: 12mm; } }";
  nextTick(() => window.print());
}
</script>

<template>
  <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

  <div v-else-if="data">
    <div class="no-print between mb wrap" style="gap: 10px">
      <router-link :to="{ name: 'order-detail', params: { id: route.params.id } }" class="btn btn-ghost">← Back</router-link>
      <div class="center" style="gap: 10px">
        <div class="center" style="gap: 4px">
          <button :class="['btn btn-sm', mode === 'thermal' ? '' : 'btn-outline']" @click="mode = 'thermal'">🧾 Thermal 58mm</button>
          <button :class="['btn btn-sm', mode === 'standard' ? '' : 'btn-outline']" @click="mode = 'standard'">📄 Standard</button>
        </div>
        <button class="btn" @click="printReceipt">🖨️ Print</button>
      </div>
    </div>

    <!-- ===================== THERMAL / POS (58mm) ===================== -->
    <div v-if="mode === 'thermal'" class="thermal-wrap">
      <div class="thermal" id="receipt">
        <div class="t-center"><img src="/logo.png" alt="" class="t-logo" /></div>
        <div class="t-center t-bold t-lg">{{ data.store.name }}</div>
        <div class="t-center t-sm">{{ data.store.tagline }}</div>
        <div class="t-center t-sm">{{ data.store.phone }}</div>
        <div class="t-center t-sm">{{ data.store.address }}</div>

        <div class="t-sep"></div>

        <div class="t-line"><span>Receipt</span><span>{{ data.receipt_number }}</span></div>
        <div class="t-line"><span>Order</span><span>{{ data.order.order_number }}</span></div>
        <div class="t-line"><span>Date</span><span>{{ dt(data.generated_at) }}</span></div>
        <div class="t-line"><span>Status</span><span>{{ data.order.status }}</span></div>
        <div class="t-line"><span>Type</span><span>{{ data.order.fulfillment_method }}</span></div>

        <div class="t-sep"></div>

        <div class="t-sm">Customer: {{ data.order.customer_detail?.name }}</div>
        <div class="t-sm">WhatsApp: {{ data.order.customer_detail?.whatsapp_number }}</div>
        <div class="t-sm" v-if="data.order.customer_detail?.email">Email: {{ data.order.customer_detail.email }}</div>
        <div class="t-sm" v-if="data.order.fulfillment_method === 'delivery'">Addr: {{ data.order.delivery_address }}</div>

        <div class="t-sep"></div>

        <div v-for="i in data.order.items" :key="i.id" class="t-item">
          <div class="t-item-name">{{ i.product_name }}</div>
          <div class="t-line">
            <span>{{ i.quantity }} x {{ money(i.unit_price) }}</span>
            <span>{{ money(i.total_price) }}</span>
          </div>
        </div>

        <div class="t-sep"></div>

        <div class="t-line"><span>Subtotal</span><span>{{ money(data.order.total_amount) }}</span></div>
        <div class="t-line t-bold t-md"><span>TOTAL</span><span>{{ money(data.order.total_amount) }}</span></div>

        <div class="t-sep"></div>

        <div class="t-center t-bold">{{ data.store.receipt_footer }}</div>
        <div class="t-center t-sm">{{ data.store.phone }}</div>
        <div class="t-center t-sm">{{ data.store.email }}</div>
        <div class="t-center t-sm" style="margin-top: 6px">. . .</div>
      </div>
    </div>

    <!-- ===================== STANDARD (A4) ===================== -->
    <div v-else class="receipt" id="receipt">
      <div class="r-head" style="flex-direction: column; align-items: center; text-align: center; gap: 8px">
        <img src="/logo.png" alt="Arman Wellness Enterprise" style="height: 78px; width: auto" />
        <div>
          <p class="muted" style="margin: 2px 0; font-size: 0.8rem">{{ data.store.phone }}</p>
          <p class="muted" style="margin: 2px 0; font-size: 0.8rem">{{ data.store.address }}</p>
        </div>
      </div>
      <hr />
      <div class="between" style="font-size: 0.86rem">
        <div>
          <p style="margin: 2px 0"><strong>Receipt:</strong> {{ data.receipt_number }}</p>
          <p style="margin: 2px 0"><strong>Order:</strong> {{ data.order.order_number }}</p>
          <p style="margin: 2px 0"><strong>Date:</strong> {{ dt(data.generated_at) }}</p>
        </div>
        <div style="text-align: right">
          <p style="margin: 2px 0"><strong>Status:</strong> {{ data.order.status }}</p>
          <p style="margin: 2px 0"><strong>Fulfillment:</strong> {{ data.order.fulfillment_method }}</p>
        </div>
      </div>
      <div class="r-customer" style="font-size: 0.86rem">
        <p style="margin: 2px 0"><strong>Customer:</strong> {{ data.order.customer_detail?.name }}</p>
        <p style="margin: 2px 0"><strong>WhatsApp:</strong> {{ data.order.customer_detail?.whatsapp_number }}</p>
        <p style="margin: 2px 0" v-if="data.order.customer_detail?.email"><strong>Email:</strong> {{ data.order.customer_detail.email }}</p>
        <p style="margin: 2px 0" v-if="data.order.fulfillment_method === 'delivery'"><strong>Address:</strong> {{ data.order.delivery_address }}</p>
      </div>
      <table class="r-table">
        <thead><tr><th>Product</th><th class="right">Qty</th><th class="right">Unit price</th><th class="right">Total</th></tr></thead>
        <tbody>
          <tr v-for="i in data.order.items" :key="i.id">
            <td>{{ i.product_name }}</td>
            <td class="right">{{ i.quantity }}</td>
            <td class="right">{{ money(i.unit_price) }}</td>
            <td class="right">{{ money(i.total_price) }}</td>
          </tr>
        </tbody>
        <tfoot>
          <tr><td colspan="3" class="right">Subtotal</td><td class="right">{{ money(data.order.total_amount) }}</td></tr>
          <tr class="grand"><td colspan="3" class="right"><strong>Grand Total</strong></td><td class="right"><strong>{{ money(data.order.total_amount) }}</strong></td></tr>
        </tfoot>
      </table>
      <div class="r-foot">
        <p style="font-weight: 700; font-size: 1.05rem">{{ data.store.receipt_footer }}</p>
        <p class="muted" style="font-size: 0.8rem">Contact: {{ data.store.phone }} · {{ data.store.email }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ---------------- Thermal / POS 58mm ---------------- */
.thermal-wrap { display: flex; justify-content: center; }
.thermal {
  width: 58mm;
  background: #fff;
  color: #000;
  padding: 3mm 3mm 5mm;
  font-family: "Courier New", "Cascadia Mono", monospace;
  font-size: 11px;
  line-height: 1.4;
  /* on-screen: simulate a paper roll */
  border: 1px dashed var(--line);
  box-shadow: var(--shadow);
}
.t-center { text-align: center; }
.t-logo { width: 60%; max-width: 150px; height: auto; margin: 0 auto 4px; display: block; }
.t-bold { font-weight: 700; }
.t-sm { font-size: 10px; }
.t-md { font-size: 13px; }
.t-lg { font-size: 15px; }
.t-sep { border-top: 1px dashed #000; margin: 6px 0; }
.t-line { display: flex; justify-content: space-between; gap: 6px; }
.t-line > span:last-child { white-space: nowrap; }
.t-item { margin: 3px 0; }
.t-item-name { font-weight: 600; word-break: break-word; }

/* ---------------- Standard A4 ---------------- */
.receipt { max-width: 620px; margin: 0 auto; background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 30px; }
.r-head { display: flex; align-items: center; justify-content: space-between; }
.receipt hr { border: none; border-top: 2px dashed var(--line); margin: 16px 0; }
.r-customer { margin: 14px 0; padding: 12px; background: var(--sky-50); border-radius: 8px; }
.r-table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 0.88rem; }
.r-table th { text-align: left; border-bottom: 2px solid var(--ink); padding: 8px 6px; }
.r-table td { padding: 8px 6px; border-bottom: 1px solid var(--line); }
.r-table .right { text-align: right; }
.r-table tfoot td { border-bottom: none; padding-top: 6px; }
.r-table .grand td { border-top: 2px solid var(--ink); font-size: 1.05rem; }
.r-foot { text-align: center; margin-top: 24px; }

/* ---------------- Print ---------------- */
@media print {
  .thermal-wrap { display: block; }
  .thermal {
    width: 100%;
    border: none;
    box-shadow: none;
    padding: 1mm 2mm 4mm;
    font-size: 11px;
  }
  .receipt { border: none; max-width: 100%; border-radius: 0; padding: 0; }
}
</style>
