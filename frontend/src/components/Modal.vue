<script setup>
defineProps({ title: String });
const emit = defineEmits(["close"]);
</script>

<template>
  <div class="modal-backdrop" @click.self="emit('close')">
    <div class="modal">
      <div class="modal-head between">
        <h3 style="margin: 0">{{ title }}</h3>
        <button class="btn btn-ghost btn-sm" @click="emit('close')">✕</button>
      </div>
      <div class="modal-body">
        <slot />
      </div>
      <div class="modal-foot" v-if="$slots.footer">
        <slot name="footer" />
      </div>
    </div>
  </div>
</template>
