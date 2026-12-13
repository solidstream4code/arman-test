<script setup>
import { ref, onMounted } from "vue";
import api from "@/api";
import { useToast } from "@/stores/toast";
import Modal from "@/components/Modal.vue";

const toast = useToast();
const categories = ref([]);
const loading = ref(true);
const showModal = ref(false);
const editing = ref(null);
const form = ref({ name: "", description: "" });
const saving = ref(false);

async function load() {
  loading.value = true;
  const { data } = await api.get("/categories/", { params: { page_size: 1000 } });
  categories.value = data.results || data;
  loading.value = false;
}

function openNew() {
  editing.value = null;
  form.value = { name: "", description: "" };
  showModal.value = true;
}
function openEdit(c) {
  editing.value = c;
  form.value = { name: c.name, description: c.description };
  showModal.value = true;
}

async function save() {
  saving.value = true;
  try {
    if (editing.value) {
      await api.put(`/categories/${editing.value.id}/`, form.value);
      toast.success("Category updated.");
    } else {
      await api.post("/categories/", form.value);
      toast.success("Category created.");
    }
    showModal.value = false;
    load();
  } catch (e) {
    toast.error(e.response?.data ? JSON.stringify(e.response.data) : "Save failed.");
  } finally {
    saving.value = false;
  }
}

async function remove(c) {
  if (!confirm(`Delete category "${c.name}"? Products keep existing but lose this category.`)) return;
  try {
    await api.delete(`/categories/${c.id}/`);
    toast.success("Category deleted.");
    load();
  } catch {
    toast.error("Could not delete category.");
  }
}

onMounted(load);
</script>

<template>
  <div>
    <div class="between mb">
      <h1 class="page-title">Categories</h1>
      <button class="btn" @click="openNew">+ Add Category</button>
    </div>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

    <div v-else class="card">
      <table class="table">
        <thead><tr><th>Name</th><th>Description</th><th class="right">Products</th><th></th></tr></thead>
        <tbody>
          <tr v-for="c in categories" :key="c.id">
            <td><strong>{{ c.name }}</strong></td>
            <td class="muted">{{ c.description || "—" }}</td>
            <td class="right"><span class="badge badge-blue">{{ c.product_count }}</span></td>
            <td class="right">
              <button class="btn btn-outline btn-sm" @click="openEdit(c)">Edit</button>
              <button class="btn btn-danger btn-sm" @click="remove(c)" style="margin-left: 4px">Delete</button>
            </td>
          </tr>
          <tr v-if="!categories.length"><td colspan="4" class="empty">No categories yet.</td></tr>
        </tbody>
      </table>
    </div>

    <Modal v-if="showModal" :title="editing ? 'Edit Category' : 'Add Category'" @close="showModal = false">
      <div class="field"><label>Name *</label><input v-model="form.name" class="input" required /></div>
      <div class="field"><label>Description</label><textarea v-model="form.description" class="input"></textarea></div>
      <template #footer>
        <button class="btn btn-outline" @click="showModal = false">Cancel</button>
        <button class="btn" :disabled="saving" @click="save">{{ saving ? "Saving…" : "Save" }}</button>
      </template>
    </Modal>
  </div>
</template>
