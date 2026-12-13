<script setup>
import { ref } from "vue";

const props = defineProps({ initial: { type: String, default: "month" } });
const emit = defineEmits(["change"]);

const range = ref(props.initial);
const start = ref("");
const end = ref("");

const presets = [
  ["today", "Today"],
  ["week", "This Week"],
  ["month", "This Month"],
  ["year", "This Year"],
  ["all", "All Time"],
];

function emitNow() {
  if (range.value === "custom") {
    if (start.value && end.value) emit("change", { range: "custom", start: start.value, end: end.value });
  } else {
    emit("change", { range: range.value });
  }
}

function pick(r) {
  range.value = r;
  if (r !== "custom") emitNow();
}
</script>

<template>
  <div class="card card-pad mb">
    <div class="flex wrap" style="gap: 6px; align-items: center">
      <button
        v-for="[k, l] in presets"
        :key="k"
        :class="['btn btn-sm', range === k ? '' : 'btn-outline']"
        @click="pick(k)"
      >{{ l }}</button>
      <button :class="['btn btn-sm', range === 'custom' ? '' : 'btn-outline']" @click="pick('custom')">📅 Custom</button>

      <template v-if="range === 'custom'">
        <input type="date" v-model="start" class="input" style="width: auto" @change="emitNow" />
        <span class="muted">to</span>
        <input type="date" v-model="end" class="input" style="width: auto" @change="emitNow" />
      </template>
    </div>
  </div>
</template>
