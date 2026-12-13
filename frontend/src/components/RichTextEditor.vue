<script setup>
import { ref, onMounted, watch } from "vue";

const props = defineProps({
  modelValue: { type: String, default: "" },
  placeholder: { type: String, default: "Write a description…" },
});
const emit = defineEmits(["update:modelValue"]);
const editor = ref(null);

function emitChange() {
  emit("update:modelValue", editor.value.innerHTML);
}

function exec(cmd, value = null) {
  editor.value.focus();
  document.execCommand(cmd, false, value);
  emitChange();
}

function setLink() {
  const url = window.prompt("Enter the URL (include https://):", "https://");
  if (url) exec("createLink", url);
}

onMounted(() => {
  editor.value.innerHTML = props.modelValue || "";
});

// Sync when the value is set from outside (e.g. when an existing product loads).
// Skip if it already matches what's in the editor to avoid moving the cursor.
watch(
  () => props.modelValue,
  (val) => {
    if (editor.value && (val || "") !== editor.value.innerHTML) {
      editor.value.innerHTML = val || "";
    }
  }
);
</script>

<template>
  <div class="rte">
    <div class="rte-toolbar">
      <button type="button" title="Bold" @click="exec('bold')"><b>B</b></button>
      <button type="button" title="Italic" @click="exec('italic')"><i>I</i></button>
      <button type="button" title="Underline" @click="exec('underline')"><u>U</u></button>
      <span class="rte-sep"></span>
      <button type="button" title="Heading" @click="exec('formatBlock', '<h3>')">H</button>
      <button type="button" title="Normal text" @click="exec('formatBlock', '<p>')">¶</button>
      <span class="rte-sep"></span>
      <button type="button" title="Bulleted list" @click="exec('insertUnorderedList')">• List</button>
      <button type="button" title="Numbered list" @click="exec('insertOrderedList')">1. List</button>
      <span class="rte-sep"></span>
      <button type="button" title="Add link" @click="setLink">🔗</button>
      <button type="button" title="Clear formatting" @click="exec('removeFormat')">✕</button>
    </div>
    <div
      ref="editor"
      class="rte-area"
      contenteditable="true"
      :data-placeholder="placeholder"
      @input="emitChange"
      @blur="emitChange"
    ></div>
  </div>
</template>

<style scoped>
.rte { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
.rte-toolbar { display: flex; flex-wrap: wrap; align-items: center; gap: 2px; padding: 6px 8px; border-bottom: 1px solid var(--line); background: var(--sky-50); }
.rte-toolbar button { border: none; background: transparent; padding: 5px 9px; border-radius: 6px; cursor: pointer; font-size: 0.85rem; color: var(--ink); line-height: 1; }
.rte-toolbar button:hover { background: var(--sky-100); }
.rte-sep { width: 1px; height: 18px; background: var(--line); margin: 0 4px; }
.rte-area { min-height: 130px; padding: 12px; font-size: 0.92rem; line-height: 1.6; outline: none; }
.rte-area:empty::before { content: attr(data-placeholder); color: var(--muted); }
.rte-area :deep(h3) { margin: 10px 0 4px; font-weight: 700; }
.rte-area :deep(ul), .rte-area :deep(ol) { padding-left: 22px; margin: 6px 0; }
.rte-area :deep(p) { margin: 0 0 8px; }
.rte-area:focus-within { box-shadow: inset 0 0 0 2px var(--sky-100); }
</style>
