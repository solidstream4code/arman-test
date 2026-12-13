<script setup>
import { useRouter } from "vue-router";
import { useCart } from "@/stores/cart";
import { useToast } from "@/stores/toast";
import ProductImage from "@/components/ProductImage.vue";

const props = defineProps({ product: Object });
const router = useRouter();
const cart = useCart();
const toast = useToast();

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG");

function open() {
  router.push({ name: "product", params: { id: props.product.id } });
}
function addToCart() {
  if (props.product.is_out_of_stock) return;
  cart.add(props.product, 1);
  toast.success(`${props.product.name} added to cart.`);
}
</script>

<template>
  <div class="card product-card">
    <div @click="open" style="cursor: pointer; position: relative">
      <span v-if="product.is_on_discount" class="discount-tag">-{{ product.discount_percent }}%</span>
      <ProductImage :src="product.image" :alt="product.name" height="170px" />
    </div>
    <div class="card-pad pc-body" style="padding: 14px">
      <div class="muted" style="font-size: 0.74rem">{{ product.category_name || "Uncategorized" }}</div>
      <h4 @click="open" class="pc-name">{{ product.name }}</h4>
      <div class="between" style="margin-top: 8px">
        <div class="center" style="gap: 6px; flex-wrap: wrap">
          <strong style="color: var(--sky-700); font-size: 1.05rem">{{ money(product.current_price) }}</strong>
          <del v-if="product.is_on_discount" class="muted" style="font-size: 0.82rem">{{ money(product.selling_price) }}</del>
        </div>
        <span v-if="product.is_out_of_stock" class="badge badge-red">Out of stock</span>
        <span v-else-if="product.is_low_stock" class="badge badge-amber">Low stock</span>
        <span v-else class="badge badge-green">In stock</span>
      </div>
      <button class="btn btn-block pc-cart" :disabled="product.is_out_of_stock" @click="addToCart">
        {{ product.is_out_of_stock ? "Unavailable" : "Add to cart" }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.product-card { overflow: hidden; transition: transform 0.15s, box-shadow 0.15s; display: flex; flex-direction: column; height: 100%; }
.product-card:hover { transform: translateY(-3px); box-shadow: var(--shadow-lg); }
.product-card :deep(.img-cover) { border-radius: 0; }
/* Body grows to fill the card so the cart button always sits at the bottom. */
.pc-body { flex: 1; display: flex; flex-direction: column; }
/* Reserve two lines for the name so cards stay equal height and buttons align;
   longer names are clamped to two lines. */
.pc-name {
  cursor: pointer; margin: 4px 0; font-size: 0.98rem; line-height: 1.3;
  min-height: 2.6em;
  display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2;
  -webkit-box-orient: vertical; overflow: hidden;
}
.pc-cart { margin-top: auto; }
.discount-tag {
  position: absolute; top: 8px; left: 8px; z-index: 2;
  background: var(--red); color: #fff; font-size: 0.72rem; font-weight: 700;
  padding: 3px 8px; border-radius: 999px;
}
</style>
