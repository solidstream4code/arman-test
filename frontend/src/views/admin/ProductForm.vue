<script setup>
import { ref, onMounted, computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import api, { mediaUrl } from "@/api";
import { useToast } from "@/stores/toast";
import RichTextEditor from "@/components/RichTextEditor.vue";

const route = useRoute();
const router = useRouter();
const toast = useToast();

const isEdit = computed(() => !!route.params.id);
const loading = ref(false);
const categories = ref([]);
const suppliers = ref([]);
const imageFile = ref(null);
const imagePreview = ref(null);
const existingImage = ref(null);

const form = ref({
  name: "", category: "", supplier: "", description: "",
  quantity: 0, cost_price: 0, selling_price: 0, discount_price: 0, low_stock_level: 5,
});
const visible = ref(true); // show on the customer store

onMounted(async () => {
  const [c, s] = await Promise.all([
    api.get("/categories/", { params: { page_size: 1000 } }),
    api.get("/suppliers/", { params: { page_size: 1000 } }),
  ]);
  categories.value = c.data.results || c.data;
  suppliers.value = s.data.results || s.data;
  if (isEdit.value) {
    const { data } = await api.get(`/products/${route.params.id}/`);
    form.value = {
      name: data.name, category: data.category || "", supplier: data.supplier || "",
      description: data.description, quantity: data.quantity, cost_price: data.cost_price,
      selling_price: data.selling_price, discount_price: data.discount_price || 0,
      low_stock_level: data.low_stock_level,
    };
    visible.value = data.is_visible;
    existingImage.value = data.image;
  }
});

// Pull a readable message out of a DRF error response.
function firstError(data) {
  if (!data) return "Save failed.";
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  const key = Object.keys(data)[0];
  if (!key) return "Save failed.";
  const val = data[key];
  return Array.isArray(val) ? val[0] : String(val);
}

function onFile(e) {
  const f = e.target.files[0];
  if (!f) return;
  imageFile.value = f;
  imagePreview.value = URL.createObjectURL(f);
}

async function submit() {
  loading.value = true;
  try {
    const fd = new FormData();
    Object.entries(form.value).forEach(([k, v]) => {
      // always send discount_price (even 0) so a discount can be cleared
      if (v !== "" && v !== null) fd.append(k, v);
    });
    if (imageFile.value) fd.append("image", imageFile.value);

    let productId = route.params.id;
    if (isEdit.value) {
      await api.patch(`/products/${route.params.id}/`, fd);
    } else {
      const { data } = await api.post("/products/", fd);
      productId = data.id;
    }
    // Visibility is managed via its own endpoint (avoids the multipart bool trap).
    await api.post(`/products/${productId}/visibility/`, { is_visible: visible.value });
    toast.success(isEdit.value ? "Product updated." : "Product created.");
    router.push({ name: "admin-products" });
  } catch (e) {
    toast.error(firstError(e.response?.data));
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div style="max-width: 760px">
    <div class="between mb">
      <h1 class="page-title">{{ isEdit ? "Edit" : "Add" }} Product</h1>
      <router-link :to="{ name: 'admin-products' }" class="btn btn-ghost">← Back</router-link>
    </div>

    <form @submit.prevent="submit" class="card card-pad">
      <div class="field">
        <label>Product name *</label>
        <input v-model="form.name" class="input" required />
      </div>

      <div class="grid r-cols" style="grid-template-columns: 1fr 1fr">
        <div class="field">
          <label>Category</label>
          <select v-model="form.category" class="input">
            <option value="">— None —</option>
            <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </div>
        <div class="field">
          <label>Supplier</label>
          <select v-model="form.supplier" class="input">
            <option value="">— None —</option>
            <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </div>
      </div>

      <div class="field">
        <label>Description</label>
        <RichTextEditor v-model="form.description" placeholder="Describe the product — use bold, headings, lists…" />
        <p class="hint">Formatting (bold, headings, lists, links) is saved and shown on the store.</p>
      </div>

      <div class="grid r-cols-4" style="grid-template-columns: 1fr 1fr 1fr 1fr">
        <div class="field">
          <label>Quantity</label>
          <input v-model.number="form.quantity" type="number" min="0" class="input" />
          <p class="hint" v-if="isEdit">Use Restock to add stock with cost tracking.</p>
        </div>
        <div class="field">
          <label>Cost price (₦)</label>
          <input v-model.number="form.cost_price" type="number" step="0.01" min="0" class="input" />
        </div>
        <div class="field">
          <label>Selling price (₦)</label>
          <input v-model.number="form.selling_price" type="number" step="0.01" min="0" class="input" />
        </div>
        <div class="field">
          <label>Low stock level</label>
          <input v-model.number="form.low_stock_level" type="number" min="0" class="input" />
        </div>
      </div>

      <div class="grid r-cols" style="grid-template-columns: 1fr 1fr; align-items: start">
        <div class="field">
          <label>Discount price (₦) <span class="muted">— optional</span></label>
          <input v-model.number="form.discount_price" type="number" step="0.01" min="0" class="input" />
          <p class="hint" v-if="form.discount_price > 0 && form.discount_price < form.selling_price">
            🏷️ On sale — {{ Math.round((form.selling_price - form.discount_price) / form.selling_price * 100) }}% off.
          </p>
          <p class="hint" v-else>Set below the selling price to put the product on discount. 0 = no discount.</p>
        </div>
        <div class="field">
          <label>Store visibility</label>
          <label class="center" style="gap: 8px; cursor: pointer; padding: 8px 0">
            <input type="checkbox" v-model="visible" style="width: auto" />
            <span :style="{ color: visible ? 'var(--green)' : 'var(--muted)' }">
              {{ visible ? "✅ Shown on store" : "🚫 Hidden from store" }}
            </span>
          </label>
          <p class="hint">Uncheck to keep the product in admin but hide it from customers.</p>
        </div>
      </div>

      <div class="field">
        <label>Product image</label>
        <input type="file" accept="image/*" @change="onFile" class="input" />
        <div class="mt" v-if="imagePreview || existingImage">
          <img :src="imagePreview || mediaUrl(existingImage)" style="width: 120px; height: 120px; border-radius: 10px; object-fit: cover" />
        </div>
      </div>

      <div class="flex" style="gap: 10px; justify-content: flex-end">
        <router-link :to="{ name: 'admin-products' }" class="btn btn-outline">Cancel</router-link>
        <button class="btn" :disabled="loading">{{ loading ? "Saving…" : "Save product" }}</button>
      </div>
    </form>
  </div>
</template>
