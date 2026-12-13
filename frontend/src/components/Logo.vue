<script setup>
// The logo image is a full lockup (emblem + "Arman Wellness" + tagline),
// so we render it on its own. `size` controls the height in px.
defineProps({
  size: { type: Number, default: 40 },
  showText: { type: Boolean, default: true }, // kept for API compatibility
});
</script>

<template>
  <img
    src="/logo.png"
    alt="Arman Wellness Enterprise"
    :style="{ height: size + 'px', width: 'auto', display: 'block' }"
  />
</template>
