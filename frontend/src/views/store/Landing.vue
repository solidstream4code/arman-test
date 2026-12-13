<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import api from "@/api";
import { useConfig } from "@/stores/config";
import ProductCard from "@/components/ProductCard.vue";

const config = useConfig();
const router = useRouter();
const homeSearch = ref("");

function goSearch() {
  router.push({
    name: "store-products",
    query: homeSearch.value ? { search: homeSearch.value } : {},
  });
}

const suggestions = ["Skincare", "Supplements", "Medication", "Vitamins"];
function quickSearch(term) {
  homeSearch.value = term;
  goSearch();
}

// Pick an icon for a category by matching keywords in its name (case-insensitive),
// so new categories still get a sensible icon without any extra setup.
const CATEGORY_ICONS = [
  { keys: ["medication", "medicine", "drug", "pharma", "tablet", "capsule", "antibiotic", "pain", "prescription"], icon: "💊" },
  { keys: ["supplement", "vitamin", "mineral", "protein", "herbal", "omega", "immune"], icon: "🌿" },
  { keys: ["skincare", "skin", "cream", "serum", "lotion", "moistur", "facial", "face", "glow"], icon: "🧴" },
  { keys: ["hair", "shampoo", "scalp", "conditioner"], icon: "💆" },
  { keys: ["soap", "hygiene", "wash", "cleanser", "sanitiz", "clean"], icon: "🧼" },
  { keys: ["makeup", "cosmetic", "beauty", "lip", "foundation"], icon: "💄" },
  { keys: ["fragrance", "perfume", "scent", "cologne"], icon: "🌸" },
  { keys: ["baby", "infant", "child", "kids"], icon: "🍼" },
  { keys: ["dental", "tooth", "teeth", "oral"], icon: "🦷" },
  { keys: ["eye", "optical", "vision", "lens"], icon: "👁️" },
  { keys: ["first aid", "bandage", "wound", "injury", "plaster"], icon: "🩹" },
  { keys: ["fitness", "wellness", "health", "body", "muscle"], icon: "💪" },
  { keys: ["food", "nutrition", "drink", "tea", "diet"], icon: "🍵" },
  { keys: ["device", "equipment", "monitor", "thermometer", "test"], icon: "🩺" },
];
function categoryIcon(name) {
  const n = (name || "").toLowerCase();
  for (const g of CATEGORY_ICONS) {
    if (g.keys.some((k) => n.includes(k))) return g.icon;
  }
  return "🛍️"; // fallback for anything unmatched
}
const recent = ref([]);
const featured = ref([]);
const categories = ref([]);
const loading = ref(true);

const features = [
  { title: "100% Authentic", text: "Genuine wellness & skincare products", icon: "shield" },
  { title: "Free Store Pickup", text: "Collect from our Minna store anytime", icon: "store" },
  { title: "Fast Delivery", text: "Nationwide delivery, arranged for you", icon: "truck" },
  { title: "Easy Payment", text: "Bank transfer with proof upload", icon: "card" },
];

onMounted(async () => {
  const [p, c] = await Promise.all([
    api.get("/products/", { params: { page_size: 60 } }),
    api.get("/categories/", { params: { page_size: 1000 } }),
  ]);
  const products = p.data.results || p.data;
  recent.value = products.slice(0, 8);
  featured.value = products.slice(0, 4);
  categories.value = c.data.results || c.data;
  loading.value = false;
});

// soft accent gradients cycled across category tiles
const tints = [
  "linear-gradient(135deg,#e0f2fe,#bae6fd)",
  "linear-gradient(135deg,#ede9fe,#ddd6fe)",
  "linear-gradient(135deg,#dcfce7,#bbf7d0)",
  "linear-gradient(135deg,#fef3c7,#fde68a)",
  "linear-gradient(135deg,#ffe4e6,#fecdd3)",
  "linear-gradient(135deg,#cffafe,#a5f3fc)",
];
</script>

<template>
  <div class="landing">
    <!-- ───────────── Hero ───────────── -->
    <section class="hero">
      <div class="hero-copy">
        <span class="eyebrow">Wellness · Skincare · Self-care</span>
        <h1>Glow from the inside out.</h1>
        <p class="lead">
          Curated wellness and skincare essentials, hand-picked for healthy skin and a
          healthier you — delivered across Nigeria or ready for free pickup in Minna.
        </p>
        <div class="hero-cta">
          <router-link to="/products" class="btn">Shop the collection</router-link>
          <router-link to="/assistant" class="btn btn-ai">💬 Chat AI Assistant</router-link>
          <a :href="`tel:${config.store?.phone}`" class="btn btn-outline">Talk to us</a>
        </div>
        <div class="hero-trust">
          <span class="stars">★★★★★</span>
          <span class="muted">Trusted by customers across Niger State</span>
        </div>
      </div>

      <!-- decorative brand visual (no photo dependency) -->
      <div class="hero-visual" aria-hidden="true">
        <div class="logo-stage">
          <img src="/logo.png" alt="Arman Wellness Enterprise" class="hero-logo" />
        </div>
        <div class="chip chip-1">💊 Medication</div>
        <div class="chip chip-2">🌿 Supplement</div>
        <div class="chip chip-3">🧴 Skincare</div>
      </div>
    </section>

    <!-- ───────────── Trust strip ───────────── -->
    <section class="features">
      <div v-for="f in features" :key="f.title" class="feature">
        <span class="feature-ic">
          <svg v-if="f.icon === 'shield'" viewBox="0 0 24 24"><path d="M12 2l8 3v6c0 5-3.5 8.5-8 11-4.5-2.5-8-6-8-11V5l8-3z"/></svg>
          <svg v-else-if="f.icon === 'store'" viewBox="0 0 24 24"><path d="M4 4h16l1 5a3 3 0 01-6 0 3 3 0 01-6 0 3 3 0 01-6 0l1-5zM5 12v8h14v-8"/></svg>
          <svg v-else-if="f.icon === 'truck'" viewBox="0 0 24 24"><path d="M3 6h11v9H3zM14 9h4l3 3v3h-7zM7 19a2 2 0 100-4 2 2 0 000 4zM18 19a2 2 0 100-4 2 2 0 000 4z"/></svg>
          <svg v-else viewBox="0 0 24 24"><path d="M2 6h20v12H2zM2 10h20"/></svg>
        </span>
        <div>
          <div class="feature-title">{{ f.title }}</div>
          <div class="feature-text">{{ f.text }}</div>
        </div>
      </div>
    </section>

    <!-- ───────────── Search ───────────── -->
    <section class="home-search">
      <span class="hs-blob hs-blob-1" aria-hidden="true"></span>
      <span class="hs-blob hs-blob-2" aria-hidden="true"></span>
      <div class="home-search-inner">
        <span class="hs-badge">🔎 Search the store</span>
        <h2>What are you looking for?</h2>
        <p>Find any product across our full range — by name, description or item code.</p>
        <form class="hs-bar" @submit.prevent="goSearch">
          <span class="hs-ic" aria-hidden="true">
            <svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><line x1="16.5" y1="16.5" x2="21" y2="21"/></svg>
          </span>
          <input
            v-model="homeSearch"
            placeholder="e.g. vitamin C serum, paracetamol…"
            aria-label="Search products"
          />
          <button type="submit">Search</button>
        </form>
        <div class="hs-tags">
          <span class="hs-tags-label">Popular:</span>
          <button
            v-for="s in suggestions"
            :key="s"
            type="button"
            class="hs-tag"
            @click="quickSearch(s)"
          >{{ s }}</button>
        </div>
      </div>
    </section>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

    <template v-else>
      <!-- ───────────── Categories ───────────── -->
      <section class="block" v-if="categories.length">
        <div class="block-head">
          <div>
            <span class="kicker">Browse</span>
            <h2>Shop by category</h2>
          </div>
          <router-link to="/products" class="see-all">All products →</router-link>
        </div>
        <div class="cat-grid">
          <router-link
            v-for="(c, i) in categories"
            :key="c.id"
            :to="{ name: 'category', params: { id: c.id } }"
            class="cat-tile"
            :style="{ background: tints[i % tints.length] }"
          >
            <span class="cat-watermark" aria-hidden="true">{{ categoryIcon(c.name) }}</span>
            <span class="cat-ic">{{ categoryIcon(c.name) }}</span>
            <div class="cat-name">{{ c.name }}</div>
            <div class="cat-count">{{ c.product_count }} item{{ c.product_count === 1 ? "" : "s" }}</div>
            <span class="cat-arrow">→</span>
          </router-link>
        </div>
      </section>

      <!-- ───────────── Featured ───────────── -->
      <section class="block">
        <div class="block-head">
          <div>
            <span class="kicker">Loved by customers</span>
            <h2>Featured picks</h2>
          </div>
          <router-link to="/products" class="see-all">View all →</router-link>
        </div>
        <div class="product-grid">
          <ProductCard v-for="p in featured" :key="p.id" :product="p" />
        </div>
      </section>

      <!-- ───────────── Promo banner ───────────── -->
      <section class="promo">
        <div class="promo-text">
          <span class="kicker light">Member benefit</span>
          <h2>Wellness that works — without the guesswork.</h2>
          <p>Order online, pay by transfer, and pick up free in-store or have it delivered to your door.</p>
          <router-link to="/products" class="btn btn-light">Start shopping</router-link>
        </div>
      </section>

      <!-- ───────────── New arrivals ───────────── -->
      <section class="block">
        <div class="block-head">
          <div>
            <span class="kicker">Fresh in</span>
            <h2>New arrivals</h2>
          </div>
          <router-link to="/products" class="see-all">View all →</router-link>
        </div>
        <div class="product-grid">
          <ProductCard v-for="p in recent" :key="p.id" :product="p" />
        </div>
      </section>

      <!-- ───────────── Visit us ───────────── -->
      <section class="visit">
        <div>
          <span class="kicker">Visit us</span>
          <h2>Come say hello</h2>
          <p class="muted">{{ config.store?.address }}</p>
        </div>
        <div class="visit-actions">
          <a :href="`tel:${config.store?.phone}`" class="btn btn-outline">📞 {{ config.store?.phone }}</a>
          <a :href="`mailto:${config.store?.email}`" class="btn btn-outline">✉️ Email us</a>
          <a href="https://linktr.ee/Armanwellness" target="_blank" rel="noopener" class="btn">🔗 Linktree</a>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.landing { display: flex; flex-direction: column; gap: 56px; }
.kicker { display: inline-block; font-family: var(--font-head); font-size: 0.72rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: var(--sky-600); margin-bottom: 6px; }
.kicker.light { color: rgba(255, 255, 255, 0.85); }

/* Hero */
.hero {
  display: grid; grid-template-columns: 1.1fr 0.9fr; gap: 32px; align-items: center;
  background:
    radial-gradient(120% 120% at 0% 0%, #f0f9ff 0%, #ffffff 45%),
    linear-gradient(135deg, #f8fafc, #eff6ff);
  border: 1px solid var(--line); border-radius: 24px; padding: 48px 44px; overflow: hidden;
}
.eyebrow { display: inline-block; font-family: var(--font-head); font-size: 0.74rem; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; color: var(--sky-600); background: var(--sky-100); padding: 5px 12px; border-radius: 999px; margin-bottom: 16px; }
.hero h1 { font-size: 2.4rem; line-height: 1.08; margin: 0 0 14px; color: var(--ink); }
.lead { font-size: 1rem; color: var(--muted); max-width: 460px; margin: 0 0 24px; }
.hero-cta { display: flex; gap: 12px; flex-wrap: wrap; }
.btn-ai { background: linear-gradient(135deg, #7c3aed, #4f46e5); border: none; color: #fff; box-shadow: 0 8px 20px rgba(79, 70, 229, 0.28); }
.btn-ai:hover { filter: brightness(1.06); transform: translateY(-1px); }
.hero-trust { display: flex; align-items: center; gap: 10px; margin-top: 22px; font-size: 0.86rem; }
.stars { color: #f59e0b; letter-spacing: 1px; }

.hero-visual { position: relative; height: 280px; display: flex; align-items: center; justify-content: center; }
.logo-stage { background: #fff; border-radius: 24px; padding: 28px 34px; box-shadow: 0 24px 60px rgba(2, 132, 199, 0.18); border: 1px solid var(--sky-100); }
.hero-logo { width: 300px; max-width: 60vw; height: auto; display: block; }
.chip { position: absolute; background: #fff; border: 1px solid var(--line); border-radius: 999px; padding: 8px 14px; font-size: 0.82rem; font-weight: 600; box-shadow: var(--shadow-lg); }
.chip-1 { top: 18px; left: 6%; }
.chip-2 { bottom: 30px; right: 0; }
.chip-3 { bottom: 6px; left: 18%; }

/* Features */
.features { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
.feature { display: flex; gap: 12px; align-items: center; background: #fff; border: 1px solid var(--line); border-radius: 14px; padding: 16px 18px; box-shadow: var(--shadow); }
.feature-ic { flex-shrink: 0; width: 42px; height: 42px; border-radius: 12px; background: var(--sky-50); display: flex; align-items: center; justify-content: center; }
.feature-ic svg { width: 22px; height: 22px; fill: none; stroke: var(--sky-600); stroke-width: 1.8; stroke-linejoin: round; stroke-linecap: round; }
.feature-title { font-family: var(--font-head); font-weight: 700; font-size: 0.92rem; }
.feature-text { font-size: 0.8rem; color: var(--muted); }

/* Home search — modern gradient hero */
.home-search {
  position: relative; overflow: hidden; border-radius: 28px; padding: 56px 32px; text-align: center; color: #fff;
  background:
    radial-gradient(80% 120% at 12% 8%, rgba(56, 189, 248, 0.55), transparent 55%),
    radial-gradient(90% 130% at 88% 18%, rgba(129, 140, 248, 0.45), transparent 55%),
    linear-gradient(135deg, var(--sky-600), #075985);
  box-shadow: 0 30px 70px rgba(3, 105, 161, 0.28);
}
.hs-blob { position: absolute; border-radius: 50%; filter: blur(2px); pointer-events: none; }
.hs-blob-1 { width: 240px; height: 240px; background: rgba(255, 255, 255, 0.08); top: -90px; right: -60px; }
.hs-blob-2 { width: 180px; height: 180px; background: rgba(255, 255, 255, 0.06); bottom: -80px; left: -50px; }
.home-search-inner { position: relative; z-index: 1; max-width: 620px; margin: 0 auto; }
.hs-badge { display: inline-block; font-family: var(--font-head); font-size: 0.72rem; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; background: rgba(255, 255, 255, 0.15); border: 1px solid rgba(255, 255, 255, 0.28); padding: 6px 14px; border-radius: 999px; margin-bottom: 16px; backdrop-filter: blur(6px); }
.home-search h2 { color: #fff; font-size: 1.9rem; line-height: 1.15; margin: 0 0 8px; }
.home-search p { color: rgba(255, 255, 255, 0.85); margin: 0 0 26px; font-size: 0.96rem; }

.hs-bar { display: flex; align-items: center; gap: 8px; background: #fff; border-radius: 999px; padding: 7px 7px 7px 18px; max-width: 560px; margin: 0 auto; box-shadow: 0 22px 50px rgba(2, 30, 60, 0.28); }
.hs-ic { display: flex; flex-shrink: 0; color: var(--sky-500); }
.hs-ic svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }
.hs-bar input { flex: 1; min-width: 0; border: none; outline: none; background: transparent; font-size: 1rem; padding: 11px 4px; color: var(--ink); }
.hs-bar input::placeholder { color: #94a3b8; }
.hs-bar button { flex-shrink: 0; border: none; border-radius: 999px; background: linear-gradient(135deg, var(--sky-500), var(--sky-700)); color: #fff; font-family: var(--font-head); font-weight: 700; font-size: 0.92rem; padding: 12px 26px; cursor: pointer; transition: transform 0.12s, box-shadow 0.12s, filter 0.12s; }
.hs-bar button:hover { transform: translateY(-1px); filter: brightness(1.05); box-shadow: 0 8px 20px rgba(2, 132, 199, 0.45); }

.hs-tags { margin-top: 20px; display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; align-items: center; }
.hs-tags-label { font-size: 0.82rem; color: rgba(255, 255, 255, 0.7); }
.hs-tag { background: rgba(255, 255, 255, 0.12); border: 1px solid rgba(255, 255, 255, 0.24); color: #fff; padding: 6px 14px; border-radius: 999px; font-size: 0.85rem; cursor: pointer; transition: background 0.12s, transform 0.12s; }
.hs-tag:hover { background: rgba(255, 255, 255, 0.26); transform: translateY(-1px); }

@media (max-width: 560px) {
  .home-search { padding: 40px 20px; }
  .home-search h2 { font-size: 1.55rem; }
  .hs-bar button { padding: 12px 18px; }
}

/* Section blocks */
.block-head { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 20px; gap: 16px; }
.block-head h2 { font-size: 1.5rem; margin: 0; }
.see-all { font-weight: 600; font-size: 0.9rem; white-space: nowrap; }
.product-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 18px; }

/* Category tiles */
/* auto-fit makes the tiles stretch to fill the full width (no trailing empty
   tracks), and minmax(250px) yields four across on desktop. */
.cat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 18px; }
.cat-tile { position: relative; border-radius: 18px; padding: 22px; min-height: 160px; display: flex; flex-direction: column; justify-content: flex-end; color: var(--ink); overflow: hidden; transition: transform 0.18s ease, box-shadow 0.18s ease; box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.45); }
.cat-tile:hover { transform: translateY(-5px); box-shadow: var(--shadow-lg); text-decoration: none; }
.cat-watermark { position: absolute; right: -6px; bottom: -18px; font-size: 5.2rem; line-height: 1; opacity: 0.16; transform: rotate(-8deg); transition: transform 0.3s ease, opacity 0.3s ease; pointer-events: none; }
.cat-tile:hover .cat-watermark { transform: rotate(-3deg) scale(1.12); opacity: 0.28; }
.cat-ic { position: absolute; top: 16px; left: 18px; width: 48px; height: 48px; border-radius: 14px; background: rgba(255, 255, 255, 0.7); display: flex; align-items: center; justify-content: center; font-size: 1.6rem; box-shadow: 0 6px 14px rgba(15, 23, 42, 0.1); backdrop-filter: blur(4px); transition: transform 0.25s ease; }
.cat-tile:hover .cat-ic { transform: scale(1.08) rotate(-4deg); }
.cat-name { position: relative; font-family: var(--font-head); font-weight: 800; font-size: 1.15rem; }
.cat-count { position: relative; font-size: 0.82rem; opacity: 0.7; }
.cat-arrow { position: absolute; top: 18px; right: 18px; font-size: 1.2rem; opacity: 0.55; transition: transform 0.2s ease, opacity 0.2s ease; }
.cat-tile:hover .cat-arrow { transform: translateX(4px); opacity: 0.85; }

/* Promo */
.promo { background: linear-gradient(135deg, var(--sky-500), var(--sky-700)); border-radius: 24px; padding: 48px 44px; color: #fff; position: relative; overflow: hidden; }
.promo::after { content: ""; position: absolute; right: -60px; top: -60px; width: 280px; height: 280px; border-radius: 50%; background: rgba(255, 255, 255, 0.08); }
.promo-text { position: relative; max-width: 540px; }
.promo h2 { color: #fff; font-size: 1.7rem; margin: 0 0 10px; }
.promo p { opacity: 0.92; margin: 0 0 22px; }
.btn-light { background: #fff; color: var(--sky-700); }
.btn-light:hover { background: #f1f5f9; }

/* Visit */
.visit { display: flex; align-items: center; justify-content: space-between; gap: 24px; background: #fff; border: 1px solid var(--line); border-radius: 20px; padding: 32px 36px; box-shadow: var(--shadow); flex-wrap: wrap; }
.visit h2 { font-size: 1.4rem; margin: 0 0 6px; }
.visit-actions { display: flex; gap: 12px; flex-wrap: wrap; }

@media (max-width: 900px) {
  .features { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 760px) {
  .hero { grid-template-columns: 1fr; padding: 36px 26px; text-align: center; }
  .hero .lead { margin-left: auto; margin-right: auto; }
  .hero-cta, .hero-trust { justify-content: center; }
  .hero-visual { height: 220px; margin-top: 8px; }
  .hero h1 { font-size: 2rem; }
  .promo, .visit { padding: 32px 24px; }
  .promo h2 { font-size: 1.4rem; }
}
</style>
