<script setup>
import { ref } from "vue";
import api from "@/api";
import { useAuth } from "@/stores/auth";
import { useToast } from "@/stores/toast";

const auth = useAuth();
const toast = useToast();

const profile = ref({
  username: auth.user?.username || "",
  email: auth.user?.email || "",
  current_password: "",
});
const pwd = ref({ new_password: "", confirm: "", current_password: "" });
const savingProfile = ref(false);
const savingPwd = ref(false);

function firstError(data, fallback) {
  if (!data) return fallback;
  if (typeof data === "string") return data;
  const key = Object.keys(data)[0];
  if (!key) return fallback;
  const v = data[key];
  return Array.isArray(v) ? v[0] : String(v);
}

async function saveProfile() {
  if (!profile.value.current_password) {
    toast.error("Enter your current password to save changes.");
    return;
  }
  savingProfile.value = true;
  try {
    const { data } = await api.patch("/auth/account/", {
      username: profile.value.username,
      email: profile.value.email,
      current_password: profile.value.current_password,
    });
    auth.setUser({ id: data.id, username: data.username, email: data.email });
    profile.value.current_password = "";
    toast.success("Profile updated.");
  } catch (e) {
    toast.error(firstError(e.response?.data, "Could not update profile."));
  } finally {
    savingProfile.value = false;
  }
}

async function savePassword() {
  if (!pwd.value.current_password) {
    toast.error("Enter your current password.");
    return;
  }
  if (pwd.value.new_password.length < 8) {
    toast.error("New password must be at least 8 characters.");
    return;
  }
  if (pwd.value.new_password !== pwd.value.confirm) {
    toast.error("New passwords do not match.");
    return;
  }
  savingPwd.value = true;
  try {
    await api.patch("/auth/account/", {
      new_password: pwd.value.new_password,
      current_password: pwd.value.current_password,
    });
    pwd.value = { new_password: "", confirm: "", current_password: "" };
    toast.success("Password changed.");
  } catch (e) {
    toast.error(firstError(e.response?.data, "Could not change password."));
  } finally {
    savingPwd.value = false;
  }
}
</script>

<template>
  <div style="max-width: 560px">
    <h1 class="page-title mb">Account Settings</h1>

    <!-- Profile -->
    <form class="card card-pad mb" @submit.prevent="saveProfile">
      <h3>Profile</h3>
      <p class="muted" style="font-size: 0.86rem; margin-top: 0">
        Update your login username and email.
      </p>
      <div class="field">
        <label>Username</label>
        <input v-model="profile.username" class="input" autocomplete="username" required />
      </div>
      <div class="field">
        <label>Email</label>
        <input v-model="profile.email" type="email" class="input" />
      </div>
      <div class="field">
        <label>Current password <span style="color: var(--red)">*</span></label>
        <input v-model="profile.current_password" type="password" class="input" autocomplete="current-password" />
        <p class="hint">Required to confirm changes.</p>
      </div>
      <div class="flex" style="justify-content: flex-end">
        <button class="btn" :disabled="savingProfile">{{ savingProfile ? "Saving…" : "Save profile" }}</button>
      </div>
    </form>

    <!-- Password -->
    <form class="card card-pad" @submit.prevent="savePassword">
      <h3>Change password</h3>
      <div class="field">
        <label>New password</label>
        <input v-model="pwd.new_password" type="password" class="input" autocomplete="new-password" />
        <p class="hint">At least 8 characters.</p>
      </div>
      <div class="field">
        <label>Confirm new password</label>
        <input v-model="pwd.confirm" type="password" class="input" autocomplete="new-password" />
      </div>
      <div class="field">
        <label>Current password <span style="color: var(--red)">*</span></label>
        <input v-model="pwd.current_password" type="password" class="input" autocomplete="current-password" />
      </div>
      <div class="flex" style="justify-content: flex-end">
        <button class="btn" :disabled="savingPwd">{{ savingPwd ? "Saving…" : "Change password" }}</button>
      </div>
    </form>
  </div>
</template>
