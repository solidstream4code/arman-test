<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import api from "@/api";
import { useCart } from "@/stores/cart";
import { useToast } from "@/stores/toast";
import ProductImage from "@/components/ProductImage.vue";
import { setPageMeta, plainText } from "@/seo";
import { mediaUrl } from "@/api";

const route = useRoute();
const cart = useCart();
const toast = useToast();
const product = ref(null);
const loading = ref(true);
const qty = ref(1);

async function load() {
  loading.value = true;
  const { data } = await api.get(`/products/${route.params.id}/`);
  product.value = data;
  loading.value = false;
  // Per-product SEO metadata.
  const desc =
    plainText(data.description) ||
    `${data.name} — available at Arman Wellness Enterprise, Minna. ₦${Number(data.selling_price).toLocaleString()}.`;
  setPageMeta({
    title: data.name,
    description: desc,
    path: `/product/${data.id}`,
    image: data.image ? mediaUrl(data.image) : undefined,
  });
}

function addToCart() {
  cart.add(product.value, qty.value);
  toast.success(`${qty.value} × ${product.value.name} added to cart.`);
}

function shareLink() {
  const url = window.location.href;
  navigator.clipboard.writeText(url).then(
    () => toast.success("Product link copied! Share it anywhere."),
    () => toast.error("Could not copy link.")
  );
}

function shareWhatsApp() {
  const url = window.location.href;
  const text = `Check out ${product.value.name} at Arman Wellness Enterprise: ${url}`;
  window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank");
}

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });
onMounted(load);
</script>

<template>
  <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

  <div v-else-if="product">
    <router-link to="/products" class="btn btn-ghost mb">← Back to store</router-link>

    <div class="grid r-cols" style="grid-template-columns: 1fr 1fr; align-items: start; gap: 30px">
      <ProductImage :src="product.image" :alt="product.name" height="380px" />

      <div>
        <div class="muted">{{ product.category_name || "Uncategorized" }} · {{ product.item_code }}</div>
        <h1 style="margin: 6px 0">{{ product.name }}</h1>
        <div class="center wrap" style="gap: 12px; margin: 10px 0">
          <strong style="font-size: 1.6rem; color: var(--sky-700)">{{ money(product.current_price) }}</strong>
          <del v-if="product.is_on_discount" class="muted" style="font-size: 1.05rem">{{ money(product.selling_price) }}</del>
          <span v-if="product.is_on_discount" class="badge badge-red">-{{ product.discount_percent }}% off</span>
          <span v-if="product.is_out_of_stock" class="badge badge-red">Out of stock</span>
          <span v-else-if="product.is_low_stock" class="badge badge-amber">Only {{ product.quantity }} left</span>
          <span v-else class="badge badge-green">In stock ({{ product.quantity }})</span>
        </div>

        <div v-if="!product.is_out_of_stock" class="center mt" style="gap: 12px">
          <div class="center" style="gap: 4px">
            <button class="btn btn-outline btn-sm" @click="qty = Math.max(1, qty - 1)">−</button>
            <input v-model.number="qty" type="number" min="1" :max="product.quantity" class="input" style="width: 64px; text-align: center" />
            <button class="btn btn-outline btn-sm" @click="qty = Math.min(product.quantity, qty + 1)">+</button>
          </div>
          <button class="btn" @click="addToCart">🛒 Add to cart</button>
        </div>

        <div class="flex wrap mt" style="gap: 8px">
          <button class="btn btn-outline btn-sm" @click="shareLink">🔗 Copy link</button>
          <button class="btn btn-outline btn-sm" @click="shareWhatsApp">💬 Share on WhatsApp</button>
        </div>

        <div v-if="product.description" class="product-desc mt" v-html="product.description" style="margin-top: 22px"></div>
        <p v-else class="muted mt">No description available.</p>
      </div>
    </div>
  </div>
</template>
