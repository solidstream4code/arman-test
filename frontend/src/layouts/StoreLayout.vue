<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useCart } from "@/stores/cart";
import { useConfig } from "@/stores/config";
import Logo from "@/components/Logo.vue";

const cart = useCart();
const config = useConfig();
const router = useRouter();
const search = ref("");

function doSearch() {
  router.push({ name: "store-products", query: search.value ? { search: search.value } : {} });
}
</script>

<template>
  <div>
    <div class="announce-bar">
      <span>✦ Authentic wellness &amp; skincare</span>
      <span class="dot">•</span>
      <span>Free store pickup in Minna</span>
      <span class="dot">•</span>
      <span>Pay on transfer &amp; upload proof</span>
    </div>
    <header class="store-header">
      <div class="store-header-inner">
        <router-link to="/" style="text-decoration: none"><Logo :size="48" /></router-link>

        <form class="store-search" @submit.prevent="doSearch">
          <input
            v-model="search"
            class="input"
            placeholder="Search products by name, description or item code…"
          />
          <button class="btn" type="submit">Search</button>
        </form>

        <nav class="center" style="gap: 16px">
          <router-link to="/products" class="store-nav-link">Store</router-link>
          <router-link to="/cart" class="cart-btn">
            🛒
            <span v-if="cart.count" class="cart-count">{{ cart.count }}</span>
          </router-link>
        </nav>
      </div>
    </header>

    <main class="store-main">
      <router-view />
    </main>

    <footer class="store-footer">
      <div class="store-footer-inner">
        <div>
          <Logo :size="56" />
          <p class="muted" style="margin-top: 12px; max-width: 320px; font-size: 0.88rem">
            {{ config.store?.address }}
          </p>
        </div>
        <div>
          <h4>Contact</h4>
          <p class="muted" style="font-size: 0.88rem; margin: 4px 0">📞 {{ config.store?.phone }}</p>
          <p class="muted" style="font-size: 0.88rem; margin: 4px 0">✉️ {{ config.store?.email }}</p>
          <p style="font-size: 0.88rem; margin: 4px 0">
            <a href="https://linktr.ee/Armanwellness" target="_blank" rel="noopener">🔗 Linktree</a>
          </p>
        </div>
        <div>
          <h4>Shop</h4>
          <p style="margin: 4px 0"><router-link to="/products">All products</router-link></p>
          <p style="margin: 4px 0"><router-link to="/cart">Cart</router-link></p>
          <p style="margin: 4px 0"><router-link to="/admin/login">Admin</router-link></p>
        </div>
      </div>
      <div class="store-copyright muted">
        © 2026 {{ config.store?.name }}. {{ config.store?.tagline }}
      </div>
    </footer>
  </div>
</template>

<style scoped>
.announce-bar { background: var(--ink); color: #e2e8f0; font-size: 0.78rem; display: flex; align-items: center; justify-content: center; gap: 12px; padding: 7px 16px; letter-spacing: 0.01em; flex-wrap: wrap; }
.announce-bar .dot { opacity: 0.4; }
.store-header { position: sticky; top: 0; z-index: 50; background: rgba(255,255,255,0.9); backdrop-filter: saturate(180%) blur(10px); border-bottom: 1px solid var(--line); }
@media (max-width: 640px) { .announce-bar .dot:nth-of-type(2), .announce-bar span:nth-of-type(3), .announce-bar span:last-child { display: none; } }
.store-header-inner { max-width: 1180px; margin: 0 auto; padding: 12px 20px; display: flex; align-items: center; gap: 20px; }
.store-search { flex: 1; display: flex; gap: 8px; max-width: 560px; }
.store-search .input { flex: 1; }
.store-nav-link { color: var(--ink); font-weight: 600; font-size: 0.9rem; }
.cart-btn { position: relative; font-size: 1.4rem; text-decoration: none; }
.cart-count { position: absolute; top: -6px; right: -10px; background: var(--sky-500); color: #fff; font-size: 0.66rem; font-weight: 700; padding: 1px 6px; border-radius: 999px; }
.store-main { max-width: 1180px; margin: 0 auto; padding: 24px 20px 60px; min-height: 60vh; }
.store-footer { background: #fff; border-top: 1px solid var(--line); margin-top: 40px; }
.store-footer-inner { max-width: 1180px; margin: 0 auto; padding: 36px 20px; display: grid; grid-template-columns: 2fr 1fr 1fr; gap: 30px; }
.store-footer h4 { font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }
.store-copyright { text-align: center; padding: 18px; border-top: 1px solid var(--line); font-size: 0.82rem; }
@media (max-width: 800px) {
  .store-header-inner { flex-wrap: wrap; }
  .store-search { order: 3; width: 100%; max-width: none; }
  .store-footer-inner { grid-template-columns: 1fr; }
}
</style>
