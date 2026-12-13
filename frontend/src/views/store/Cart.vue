<script setup>
import { useRouter } from "vue-router";
import { useCart } from "@/stores/cart";
import { mediaUrl } from "@/api";

const cart = useCart();
const router = useRouter();
const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
</script>

<template>
  <div>
    <h1 class="page-title mb">Your Cart</h1>

    <div v-if="!cart.items.length" class="empty">
      <p>Your cart is empty.</p>
      <router-link to="/products" class="btn">Continue shopping</router-link>
    </div>

    <div v-else class="grid r-cols" style="grid-template-columns: 1fr 320px; align-items: start; gap: 24px">
      <div class="card">
        <table class="table">
          <thead><tr><th>Product</th><th class="right">Price</th><th>Qty</th><th class="right">Total</th><th></th></tr></thead>
          <tbody>
            <tr v-for="i in cart.items" :key="i.id">
              <td>
                <div class="center">
                  <img v-if="i.image" :src="mediaUrl(i.image)" style="width: 44px; height: 44px; border-radius: 8px; object-fit: cover" />
                  <div v-else style="width: 44px; height: 44px; border-radius: 8px; background: var(--sky-100); display: flex; align-items: center; justify-content: center">🧴</div>
                  <div><strong>{{ i.name }}</strong><div class="muted" style="font-size: 0.78rem">{{ i.item_code }}</div></div>
                </div>
              </td>
              <td class="right">{{ money(i.selling_price) }}</td>
              <td>
                <div class="center" style="gap: 4px">
                  <button class="btn btn-outline btn-sm" @click="cart.setQty(i.id, i.quantity - 1)">−</button>
                  <span style="min-width: 24px; text-align: center">{{ i.quantity }}</span>
                  <button class="btn btn-outline btn-sm" :disabled="i.quantity >= i.stock" @click="cart.setQty(i.id, i.quantity + 1)">+</button>
                </div>
                <div v-if="i.quantity >= i.stock" class="hint" style="color: var(--amber)">Max stock</div>
              </td>
              <td class="right"><strong>{{ money(i.selling_price * i.quantity) }}</strong></td>
              <td class="right"><button class="btn btn-danger btn-sm" @click="cart.remove(i.id)">✕</button></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card card-pad">
        <h3>Order Summary</h3>
        <div class="between mt"><span class="muted">Items</span><span>{{ cart.count }}</span></div>
        <div class="between mt"><span class="muted">Subtotal</span><strong style="font-size: 1.2rem">{{ money(cart.total) }}</strong></div>
        <p class="hint mt">Delivery fee (if any) is arranged separately after your order.</p>
        <button class="btn btn-block mt" @click="router.push({ name: 'checkout' })">Proceed to checkout →</button>
        <router-link to="/products" class="btn btn-outline btn-block" style="margin-top: 8px">Continue shopping</router-link>
      </div>
    </div>
  </div>
</template>
