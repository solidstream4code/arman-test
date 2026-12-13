<script setup>
import { useToast } from "@/stores/toast";
const toast = useToast();
</script>

<template>
  <div class="toast-wrap">
    <div v-for="t in toast.items" :key="t.id" :class="['toast', t.type]" @click="toast.dismiss(t.id)">
      {{ t.message }}
    </div>
  </div>
</template>
