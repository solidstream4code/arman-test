<script setup>
import { useRoute } from "vue-router";
import { useConfig } from "@/stores/config";

const route = useRoute();
const config = useConfig();
</script>

<template>
  <div class="success-wrap">
    <div class="card card-pad" style="max-width: 520px; text-align: center">
      <div style="font-size: 3rem">✅</div>
      <h1 style="margin: 10px 0">Order placed!</h1>
      <p class="muted">Thank you for shopping with {{ config.store?.name }}.</p>
      <div class="order-num">Order number: <strong>{{ route.params.number }}</strong></div>
      <p style="font-size: 0.92rem">
        We've received your order and payment proof. Our team will review it and confirm shortly.
        For delivery orders, we'll contact you on WhatsApp to arrange the delivery fee.
      </p>
      <p class="muted" style="font-size: 0.86rem">Questions? Call {{ config.store?.phone }}</p>
      <div class="center" style="justify-content: center; gap: 10px; margin-top: 16px">
        <router-link to="/products" class="btn">Continue shopping</router-link>
        <router-link to="/" class="btn btn-outline">Home</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.success-wrap { display: flex; justify-content: center; padding: 40px 0; }
.order-num { background: var(--sky-50); border-radius: 10px; padding: 12px; margin: 16px 0; font-size: 1.05rem; }
</style>
