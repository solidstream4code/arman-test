<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useAuth } from "@/stores/auth";
import { useToast } from "@/stores/toast";
import Logo from "@/components/Logo.vue";

const auth = useAuth();
const router = useRouter();
const toast = useToast();
const open = ref(false);

const links = [
  { to: { name: "dashboard" }, label: "Dashboard", icon: "📊" },
  { to: { name: "admin-products" }, label: "Products", icon: "📦" },
  { to: { name: "categories" }, label: "Categories", icon: "🏷️" },
  { to: { name: "stock" }, label: "Stock", icon: "📈" },
  { to: { name: "orders" }, label: "Orders", icon: "🧾" },
  { to: { name: "record-sale" }, label: "Record Sale", icon: "💵" },
  { to: { name: "customers" }, label: "Customers", icon: "👥" },
  { to: { name: "suppliers" }, label: "Suppliers", icon: "🚚" },
  { to: { name: "visitors" }, label: "Visitors", icon: "🌍" },
];

async function logout() {
  await auth.logout();
  toast.info("Logged out.");
  router.push({ name: "admin-login" });
}
</script>

<template>
  <div class="admin-shell">
    <aside :class="['sidebar', { open }]">
      <div class="sidebar-head">
        <Logo :size="46" />
      </div>
      <nav class="sidebar-nav">
        <router-link
          v-for="l in links"
          :key="l.label"
          :to="l.to"
          class="nav-item"
          active-class="active"
          @click="open = false"
        >
          <span>{{ l.icon }}</span> {{ l.label }}
        </router-link>
      </nav>
      <div class="sidebar-foot">
        <router-link :to="{ name: 'account' }" class="nav-item" active-class="active" @click="open = false">⚙️ Account settings</router-link>
        <a href="/" target="_blank" class="nav-item">🛍️ View store</a>
        <button class="nav-item logout" @click="logout">🚪 Log out</button>
      </div>
    </aside>

    <div class="admin-main">
      <header class="topbar">
        <button class="btn btn-ghost menu-toggle" @click="open = !open">☰</button>
        <div class="spacer"></div>
        <router-link :to="{ name: 'account' }" class="center muted" style="font-size: 0.86rem; text-decoration: none">
          <span>👤 {{ auth.user?.username || "admin" }}</span>
        </router-link>
      </header>
      <div class="admin-content">
        <router-view />
      </div>
    </div>

    <div v-if="open" class="sidebar-overlay" @click="open = false"></div>
  </div>
</template>

<style scoped>
.admin-shell { display: flex; min-height: 100vh; }
.sidebar { width: 240px; background: #fff; border-right: 1px solid var(--line); display: flex; flex-direction: column; position: fixed; top: 0; bottom: 0; left: 0; z-index: 60; }
.sidebar-head { padding: 18px 16px; border-bottom: 1px solid var(--line); }
.sidebar-nav { flex: 1; padding: 12px 10px; display: flex; flex-direction: column; gap: 2px; overflow-y: auto; }
.nav-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 10px; color: var(--ink); font-weight: 600; font-size: 0.9rem; text-decoration: none; border: none; background: none; cursor: pointer; width: 100%; text-align: left; }
.nav-item:hover { background: var(--sky-50); text-decoration: none; }
.nav-item.active { background: var(--sky-100); color: var(--sky-700); }
.sidebar-foot { padding: 10px; border-top: 1px solid var(--line); display: flex; flex-direction: column; gap: 2px; }
.logout { color: var(--red); }
.admin-main { flex: 1; min-width: 0; margin-left: 240px; display: flex; flex-direction: column; }
.topbar { height: 60px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 20px; position: sticky; top: 0; z-index: 40; }
.menu-toggle { display: none; font-size: 1.2rem; }
.admin-content { padding: 24px; max-width: 1280px; width: 100%; }
.sidebar-overlay { display: none; }
@media (max-width: 900px) {
  .sidebar { transform: translateX(-100%); transition: transform 0.2s; }
  .sidebar.open { transform: none; }
  .admin-main { margin-left: 0; }
  .admin-content { padding: 14px; }
  .menu-toggle { display: inline-flex; }
  .sidebar-overlay { display: block; position: fixed; inset: 0; background: rgba(0,0,0,0.3); z-index: 55; }
}
</style>
