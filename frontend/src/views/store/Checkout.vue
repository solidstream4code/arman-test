<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import api from "@/api";
import { useCart } from "@/stores/cart";
import { useConfig } from "@/stores/config";
import { useToast } from "@/stores/toast";

const router = useRouter();
const cart = useCart();
const config = useConfig();
const toast = useToast();

const form = ref({
  name: "", whatsapp_number: "", email: "", location: "",
  fulfillment_method: "pickup", delivery_address: "", note: "",
});
const proofFile = ref(null);
const proofName = ref("");
const submitting = ref(false);

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });

function onProof(e) {
  const f = e.target.files[0];
  if (!f) return;
  if (f.size > 26214400) {
    toast.error("File too large. Maximum size is 25 MB.");
    e.target.value = "";
    return;
  }
  proofFile.value = f;
  proofName.value = f.name;
}

async function submit() {
  if (!cart.items.length) { toast.error("Your cart is empty."); return; }
  if (form.value.fulfillment_method === "delivery" && !form.value.delivery_address.trim()) {
    toast.error("Delivery address is required for delivery orders.");
    return;
  }
  if (!proofFile.value) {
    toast.error("Please upload your payment proof to place the order.");
    return;
  }
  submitting.value = true;
  try {
    const fd = new FormData();
    Object.entries(form.value).forEach(([k, v]) => fd.append(k, v));
    fd.append("items", JSON.stringify(cart.items.map((i) => ({ product: i.id, quantity: i.quantity }))));
    if (proofFile.value) fd.append("payment_proof", proofFile.value);

    const { data } = await api.post("/checkout/", fd);
    cart.clear();
    toast.success("Order placed successfully!");
    router.push({ name: "order-success", params: { number: data.order_number } });
  } catch (e) {
    const err = e.response?.data || {};
    const pick = (v) => (Array.isArray(v) ? v[0] : v);
    toast.error(
      pick(err.payment_proof) ||
        pick(err.items) ||
        pick(err.delivery_address) ||
        err.detail ||
        "Checkout failed."
    );
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div>
    <h1 class="page-title mb">Checkout</h1>

    <div v-if="!cart.items.length" class="empty">
      <p>Your cart is empty.</p>
      <router-link to="/products" class="btn">Go shopping</router-link>
    </div>

    <form v-else @submit.prevent="submit" class="grid r-cols" style="grid-template-columns: 1fr 340px; align-items: start; gap: 24px">
      <div>
        <!-- Customer details -->
        <div class="card card-pad mb">
          <h3>Your details</h3>
          <div class="field"><label>Full name *</label><input v-model="form.name" class="input" required /></div>
          <div class="grid r-cols" style="grid-template-columns: 1fr 1fr">
            <div class="field"><label>WhatsApp number *</label><input v-model="form.whatsapp_number" class="input" placeholder="+234…" required /></div>
            <div class="field"><label>Email (optional)</label><input v-model="form.email" type="email" class="input" /></div>
          </div>
        </div>

        <!-- Fulfillment selector -->
        <div class="card card-pad mb">
          <h3>Fulfillment method</h3>
          <div class="fulfillment-grid">
            <button
              type="button"
              :class="['fulfillment-opt', { active: form.fulfillment_method === 'pickup' }]"
              @click="form.fulfillment_method = 'pickup'"
            >
              <div class="f-title">🏬 Pickup <span class="badge badge-green">Free</span></div>
              <p class="muted f-note">{{ config.store?.pickup_instruction }} Pickup at: {{ config.store?.pickup_address }}</p>
            </button>
            <button
              type="button"
              :class="['fulfillment-opt', { active: form.fulfillment_method === 'delivery' }]"
              @click="form.fulfillment_method = 'delivery'"
            >
              <div class="f-title">🚚 Delivery <span class="badge badge-blue">Extra fee</span></div>
              <p class="muted f-note">{{ config.store?.delivery_note }}</p>
            </button>
          </div>

          <div v-if="form.fulfillment_method === 'delivery'" class="field mt">
            <label>Delivery address *</label>
            <textarea v-model="form.delivery_address" class="input" placeholder="Street, area, city, landmark…" required></textarea>
          </div>
          <div v-else class="field mt">
            <label>Location / note (optional)</label>
            <input v-model="form.location" class="input" placeholder="Anything we should know" />
          </div>
        </div>

        <!-- Payment -->
        <div class="card card-pad">
          <h3>Payment</h3>
          <p class="muted" style="font-size: 0.88rem">{{ config.store?.payment_instructions }}</p>
          <div class="bank" v-for="(b, i) in config.store?.bank_accounts" :key="i">
            <div class="between">
              <div>
                <strong>{{ b.bank_name }}</strong>
                <div class="muted" style="font-size: 0.84rem">{{ b.account_name }}</div>
              </div>
              <div style="font-size: 1.1rem; font-weight: 800; letter-spacing: 1px">{{ b.account_number }}</div>
            </div>
          </div>

          <div class="field mt">
            <label>Upload payment proof <span style="color: var(--red)">*</span> (JPG, PNG, WEBP or PDF — max 25 MB)</label>
            <input type="file" accept="image/*,application/pdf" @change="onProof" class="input" required />
            <p class="hint" v-if="proofName">Selected: {{ proofName }}</p>
            <p class="hint" v-else style="color: var(--amber)">Required — your order can't be placed without payment proof.</p>
          </div>

          <div class="field">
            <label>Order note (optional)</label>
            <textarea v-model="form.note" class="input" placeholder="Special instructions…"></textarea>
          </div>
        </div>
      </div>

      <!-- Summary -->
      <div class="card card-pad" style="position: sticky; top: 90px">
        <h3>Order Summary</h3>
        <div v-for="i in cart.items" :key="i.id" class="between" style="font-size: 0.88rem; margin: 6px 0">
          <span>{{ i.quantity }} × {{ i.name }}</span>
          <span>{{ money(i.selling_price * i.quantity) }}</span>
        </div>
        <hr style="border: none; border-top: 1px solid var(--line); margin: 12px 0" />
        <div class="between"><strong>Total</strong><strong style="font-size: 1.2rem; color: var(--sky-700)">{{ money(cart.total) }}</strong></div>
        <p class="hint mt">For delivery, the fee is arranged separately — we'll contact you after your order.</p>
        <button class="btn btn-block mt" :disabled="submitting">{{ submitting ? "Placing order…" : "Place order" }}</button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.fulfillment-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.fulfillment-opt { text-align: left; background: #fff; border: 2px solid var(--line); border-radius: 12px; padding: 14px; cursor: pointer; transition: all 0.15s; }
.fulfillment-opt:hover { border-color: var(--sky-300); }
.fulfillment-opt.active { border-color: var(--sky-500); background: var(--sky-50); }
.f-title { font-weight: 700; display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.f-note { font-size: 0.8rem; margin: 0; line-height: 1.4; }
.bank { background: var(--sky-50); border: 1px solid var(--sky-100); border-radius: 10px; padding: 12px; margin-top: 10px; }
@media (max-width: 760px) {
  .fulfillment-grid { grid-template-columns: 1fr; }
}
</style>
