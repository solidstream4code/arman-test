<script setup>
import { ref, onMounted } from "vue";
import api from "@/api";
import { useToast } from "@/stores/toast";
import Modal from "@/components/Modal.vue";

const toast = useToast();
const suppliers = ref([]);
const loading = ref(true);
const showModal = ref(false);
const editing = ref(null);
const saving = ref(false);
const form = ref({ name: "", contact_person: "", phone: "", email: "", address: "" });

// Ledger (amount owed) state
const showLedger = ref(false);
const ledgerSupplier = ref(null);
const ledger = ref(null);
const ledgerForm = ref({ amount: "", note: "" });
const ledgerSaving = ref(false);

const money = (v) => "₦" + Number(v || 0).toLocaleString("en-NG", { minimumFractionDigits: 2 });

// Balance > 0  → you owe the supplier; < 0 → supplier owes you; 0 → settled.
const balLabel = (v) => {
  const n = Number(v);
  return n > 0 ? "You owe this supplier" : n < 0 ? "Supplier owes you" : "Settled up";
};
const balShort = (v) => {
  const n = Number(v);
  return n > 0 ? "you owe" : n < 0 ? "owes you" : "settled";
};
const balColor = (v) => {
  const n = Number(v);
  return n > 0 ? "var(--red)" : n < 0 ? "var(--green)" : "var(--muted)";
};
const balClass = (v) => {
  const n = Number(v);
  return n > 0 ? "badge-red" : n < 0 ? "badge-green" : "badge-gray";
};

async function load() {
  loading.value = true;
  const { data } = await api.get("/suppliers/", { params: { page_size: 1000 } });
  suppliers.value = data.results || data;
  loading.value = false;
}

function openNew() {
  editing.value = null;
  form.value = { name: "", contact_person: "", phone: "", email: "", address: "" };
  showModal.value = true;
}
function openEdit(s) {
  editing.value = s;
  form.value = { name: s.name, contact_person: s.contact_person, phone: s.phone, email: s.email, address: s.address };
  showModal.value = true;
}

async function save() {
  saving.value = true;
  try {
    if (editing.value) await api.put(`/suppliers/${editing.value.id}/`, form.value);
    else await api.post("/suppliers/", form.value);
    toast.success("Supplier saved.");
    showModal.value = false;
    load();
  } catch (e) {
    toast.error(e.response?.data ? JSON.stringify(e.response.data) : "Save failed.");
  } finally {
    saving.value = false;
  }
}

async function remove(s) {
  if (!confirm(`Delete supplier "${s.name}"?`)) return;
  try {
    await api.delete(`/suppliers/${s.id}/`);
    toast.success("Supplier deleted.");
    load();
  } catch {
    toast.error("Could not delete supplier.");
  }
}

async function openLedger(s) {
  ledgerSupplier.value = s;
  ledger.value = null;
  ledgerForm.value = { amount: "", note: "" };
  showLedger.value = true;
  const { data } = await api.get(`/suppliers/${s.id}/ledger/`);
  ledger.value = data;
}

async function addEntry(entry_type) {
  const amt = Number(ledgerForm.value.amount);
  if (!amt || amt <= 0) {
    toast.error("Enter an amount greater than zero.");
    return;
  }
  ledgerSaving.value = true;
  try {
    const { data } = await api.post(`/suppliers/${ledgerSupplier.value.id}/ledger/`, {
      entry_type,
      amount: amt,
      note: ledgerForm.value.note,
    });
    ledger.value = data;
    ledgerForm.value = { amount: "", note: "" };
    toast.success(entry_type === "debt" ? "Debt recorded." : "Payment recorded.");
    load(); // refresh the Owed column in the list
  } catch (e) {
    toast.error(e.response?.data?.detail || "Could not save entry.");
  } finally {
    ledgerSaving.value = false;
  }
}

onMounted(load);
</script>

<template>
  <div>
    <div class="between mb">
      <h1 class="page-title">Suppliers</h1>
      <button class="btn" @click="openNew">+ Add Supplier</button>
    </div>

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>
    <div v-else class="card">
      <table class="table">
        <thead><tr><th>Name</th><th>Contact</th><th>Phone</th><th class="right">Products</th><th class="right">Balance</th><th></th></tr></thead>
        <tbody>
          <tr v-for="s in suppliers" :key="s.id">
            <td><strong>{{ s.name }}</strong><div class="muted" style="font-size: 0.8rem">{{ s.email || s.address }}</div></td>
            <td>{{ s.contact_person || "—" }}</td>
            <td>{{ s.phone || "—" }}</td>
            <td class="right"><span class="badge badge-blue">{{ s.product_count }}</span></td>
            <td class="right">
              <span class="badge" :class="balClass(s.amount_owed)">{{ money(Math.abs(s.amount_owed)) }}</span>
              <div class="muted" style="font-size: 0.7rem">{{ balShort(s.amount_owed) }}</div>
            </td>
            <td class="right">
              <div class="center" style="justify-content: flex-end; gap: 4px">
                <button class="btn btn-outline btn-sm" @click="openLedger(s)">💰 Ledger</button>
                <button class="btn btn-outline btn-sm" @click="openEdit(s)">Edit</button>
                <button class="btn btn-danger btn-sm" @click="remove(s)">Delete</button>
              </div>
            </td>
          </tr>
          <tr v-if="!suppliers.length"><td colspan="6" class="empty">No suppliers yet.</td></tr>
        </tbody>
      </table>
    </div>

    <!-- Add / Edit supplier -->
    <Modal v-if="showModal" :title="editing ? 'Edit Supplier' : 'Add Supplier'" @close="showModal = false">
      <div class="field"><label>Name *</label><input v-model="form.name" class="input" required /></div>
      <div class="grid r-cols" style="grid-template-columns: 1fr 1fr">
        <div class="field"><label>Contact person</label><input v-model="form.contact_person" class="input" /></div>
        <div class="field"><label>Phone</label><input v-model="form.phone" class="input" /></div>
      </div>
      <div class="field"><label>Email</label><input v-model="form.email" type="email" class="input" /></div>
      <div class="field"><label>Address</label><textarea v-model="form.address" class="input"></textarea></div>
      <template #footer>
        <button class="btn btn-outline" @click="showModal = false">Cancel</button>
        <button class="btn" :disabled="saving" @click="save">{{ saving ? "Saving…" : "Save" }}</button>
      </template>
    </Modal>

    <!-- Supplier ledger / amount owed -->
    <Modal v-if="showLedger" :title="`${ledgerSupplier?.name} — Account`" @close="showLedger = false">
      <div v-if="!ledger" class="loading-box"><div class="spinner"></div></div>
      <template v-else>
        <div class="owed-box">
          <div class="muted" style="font-size: 0.8rem">Balance</div>
          <div class="owed-amount" :style="{ color: balColor(ledger.amount_owed) }">
            {{ money(Math.abs(ledger.amount_owed)) }}
          </div>
          <div class="muted" style="font-size: 0.82rem">{{ balLabel(ledger.amount_owed) }}</div>
        </div>

        <div class="grid r-cols" style="grid-template-columns: 1fr 1.4fr">
          <div class="field" style="margin-bottom: 8px"><label>Amount (₦)</label><input v-model="ledgerForm.amount" type="number" min="0" step="0.01" class="input" /></div>
          <div class="field" style="margin-bottom: 8px"><label>Note (optional)</label><input v-model="ledgerForm.note" class="input" placeholder="e.g. restock batch / part payment" /></div>
        </div>
        <div class="flex wrap" style="gap: 8px; margin-bottom: 16px">
          <button class="btn btn-danger btn-sm" :disabled="ledgerSaving" @click="addEntry('debt')">+ Add debt (I owe more)</button>
          <button class="btn btn-success btn-sm" :disabled="ledgerSaving" @click="addEntry('payment')">− Record payment</button>
        </div>

        <h4 style="margin: 0 0 6px">History</h4>
        <table class="table" style="font-size: 0.85rem">
          <tbody>
            <tr v-for="e in ledger.entries" :key="e.id">
              <td><span class="badge" :class="e.entry_type === 'debt' ? 'badge-red' : 'badge-green'">{{ e.entry_type === 'debt' ? 'Debt' : 'Payment' }}</span></td>
              <td>{{ e.note || "—" }}</td>
              <td class="right">{{ money(e.amount) }}</td>
              <td class="muted">{{ new Date(e.created_at).toLocaleDateString() }}</td>
            </tr>
            <tr v-if="!ledger.entries.length"><td colspan="4" class="empty">No entries yet.</td></tr>
          </tbody>
        </table>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.owed-box { background: var(--sky-50); border-radius: 10px; text-align: center; padding: 14px; margin-bottom: 16px; }
.owed-amount { font-size: 1.7rem; font-weight: 800; }
</style>
