<script setup>
import { ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useAuth } from "@/stores/auth";
import { useToast } from "@/stores/toast";
import Logo from "@/components/Logo.vue";

const auth = useAuth();
const router = useRouter();
const route = useRoute();
const toast = useToast();

const username = ref("");
const password = ref("");
const loading = ref(false);

async function submit() {
  loading.value = true;
  try {
    await auth.login(username.value, password.value);
    toast.success("Welcome back!");
    router.push(route.query.next || { name: "dashboard" });
  } catch (e) {
    toast.error(e.response?.data?.detail || "Login failed.");
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="login-wrap">
    <div class="card card-pad login-card">
      <div style="text-align: center; margin-bottom: 20px">
        <Logo :size="84" :show-text="false" />
        <h2 style="margin-top: 14px">Admin Portal</h2>
        <p class="muted" style="font-size: 0.88rem">Sign in to manage your store</p>
      </div>
      <form @submit.prevent="submit">
        <div class="field">
          <label>Username</label>
          <input v-model="username" class="input" autocomplete="username" required />
        </div>
        <div class="field">
          <label>Password</label>
          <input v-model="password" type="password" class="input" autocomplete="current-password" required />
        </div>
        <button class="btn btn-block" :disabled="loading">
          {{ loading ? "Signing in…" : "Sign in" }}
        </button>
      </form>
      <p style="text-align: center; margin-top: 16px"><router-link to="/">← Back to store</router-link></p>
    </div>
  </div>
</template>

<style scoped>
.login-wrap { min-height: 100vh; display: flex; align-items: center; justify-content: center; padding: 20px; background: linear-gradient(135deg, var(--sky-100), var(--bg)); }
.login-card { width: 100%; max-width: 380px; }
</style>
