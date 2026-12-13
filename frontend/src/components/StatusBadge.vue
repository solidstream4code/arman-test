<script setup>
import { computed } from "vue";
const props = defineProps({ status: String });

const map = {
  pending: { cls: "badge-gray", label: "Pending" },
  payment_uploaded: { cls: "badge-amber", label: "Payment Uploaded" },
  confirmed: { cls: "badge-blue", label: "Confirmed" },
  satisfied: { cls: "badge-green", label: "Satisfied" },
  cancelled: { cls: "badge-red", label: "Cancelled" },
  refunded: { cls: "badge-red", label: "Refunded" },
};
const info = computed(() => map[props.status] || { cls: "badge-gray", label: props.status });
</script>

<template>
  <span :class="['badge', info.cls]">{{ info.label }}</span>
</template>
