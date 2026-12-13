<script setup>
import { onMounted } from "vue";
import { useConfig } from "@/stores/config";
import ToastHost from "@/components/ToastHost.vue";

const config = useConfig();
onMounted(() => config.load());
</script>

<template>
  <router-view />
  <ToastHost />
</template>
