<script setup>
import { ref, onMounted, watch, computed } from "vue";
import { useRoute } from "vue-router";
import api from "@/api";
import ProductCard from "@/components/ProductCard.vue";

const PAGE_SIZE = 24;

const route = useRoute();
const products = ref([]);
const categories = ref([]);
const loading = ref(true);
const loadingMore = ref(false);
const count = ref(0);
const page = ref(1);
const hasMore = ref(false);
const search = ref(route.query.search || "");
const activeCategory = ref(route.params.id || "");

function buildParams() {
  const params = { page: page.value, page_size: PAGE_SIZE };
  if (search.value) params.search = search.value;
  if (activeCategory.value) params.category = activeCategory.value;
  return params;
}

async function load(reset = true) {
  if (reset) {
    page.value = 1;
    loading.value = true;
  } else {
    loadingMore.value = true;
  }
  try {
    const { data } = await api.get("/products/", { params: buildParams() });
    const results = data.results || data;
    products.value = reset ? results : [...products.value, ...results];
    count.value = data.count ?? results.length;
    hasMore.value = !!data.next;
  } finally {
    loading.value = false;
    loadingMore.value = false;
  }
}

function loadMore() {
  page.value += 1;
  load(false);
}

const title = computed(() => {
  if (activeCategory.value) {
    const c = categories.value.find((x) => String(x.id) === String(activeCategory.value));
    return c ? c.name : "Products";
  }
  return search.value ? `Search: "${search.value}"` : "All Products";
});

onMounted(async () => {
  const { data } = await api.get("/categories/", { params: { page_size: 1000 } });
  categories.value = data.results || data;
  load();
});

let t;
watch(() => route.query.search, (v) => { search.value = v || ""; load(); });
watch(() => route.params.id, (v) => { activeCategory.value = v || ""; load(); });
watch(search, () => { clearTimeout(t); t = setTimeout(() => load(), 300); });
watch(activeCategory, () => load());
</script>

<template>
  <div>
    <div class="between mb wrap">
      <h1 class="page-title" style="margin: 0">{{ title }}</h1>
      <span v-if="!loading && count" class="muted" style="font-size: 0.88rem">
        Showing {{ products.length }} of {{ count }}
      </span>
    </div>

    <div class="flex wrap mb" style="gap: 12px; align-items: center">
      <input v-model="search" class="input" placeholder="Search products…" style="max-width: 320px" />
      <select v-model="activeCategory" class="input" style="max-width: 220px">
        <option value="">All categories</option>
        <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
    </div>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>
    <div v-else-if="!products.length" class="empty">No products found.</div>
    <template v-else>
      <div class="grid" style="grid-template-columns: repeat(auto-fill, minmax(220px, 1fr))">
        <ProductCard v-for="p in products" :key="p.id" :product="p" />
      </div>
      <div v-if="hasMore" style="text-align: center; margin-top: 24px">
        <button class="btn btn-outline" :disabled="loadingMore" @click="loadMore">
          {{ loadingMore ? "Loading…" : "Load more products" }}
        </button>
      </div>
    </template>
  </div>
</template>
