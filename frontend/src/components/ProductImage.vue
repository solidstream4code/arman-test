<script setup>
import { mediaUrl } from "@/api";
defineProps({
  src: String,
  alt: String,
  height: { type: String, default: "180px" },
});
</script>

<template>
  <div
    :style="{
      height,
      width: '100%',
      borderRadius: '10px',
      background: src ? '#fff' : 'linear-gradient(135deg, var(--sky-100), var(--sky-200))',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      overflow: 'hidden',
    }"
  >
    <!-- contain (not cover) so the whole product is visible, never cropped -->
    <img
      v-if="src"
      :src="mediaUrl(src)"
      :alt="alt"
      style="width: 100%; height: 100%; object-fit: contain; padding: 10px"
    />
    <span v-else style="font-size: 2rem; opacity: 0.5">🧴</span>
  </div>
</template>
