<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from "vue";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

const props = defineProps({ points: { type: Array, default: () => [] } });
const el = ref(null);
let map = null;
let layer = null;

function render() {
  if (!map) return;
  if (layer) layer.remove();
  layer = L.layerGroup().addTo(map);

  const pts = (props.points || []).filter((p) => p.lat != null && p.lon != null);
  pts.forEach((p) => {
    const radius = Math.min(22, 5 + Math.log2(p.count + 1) * 3);
    L.circleMarker([p.lat, p.lon], {
      radius,
      color: "#0284c7",
      weight: 1,
      fillColor: "#38bdf8",
      fillOpacity: 0.55,
    })
      .bindPopup(
        `<strong>${p.city || "Unknown"}${p.country ? ", " + p.country : ""}</strong><br>${p.count} view${p.count === 1 ? "" : "s"}`
      )
      .addTo(layer);
  });

  if (pts.length) {
    map.fitBounds(L.latLngBounds(pts.map((p) => [p.lat, p.lon])).pad(0.35), {
      maxZoom: 6,
    });
  }
}

onMounted(() => {
  map = L.map(el.value, { scrollWheelZoom: false, attributionControl: true }).setView(
    [9, 8],
    2
  );
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "&copy; OpenStreetMap",
    maxZoom: 18,
  }).addTo(map);
  render();
});

onBeforeUnmount(() => {
  if (map) map.remove();
});

watch(() => props.points, render, { deep: true });
</script>

<template>
  <div ref="el" class="visitors-map"></div>
</template>

<style scoped>
.visitors-map {
  height: 360px;
  width: 100%;
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--line);
  background: var(--sky-50);
}
</style>
