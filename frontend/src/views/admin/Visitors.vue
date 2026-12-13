<script setup>
import { ref, onMounted, computed } from "vue";
import api from "@/api";
import VisitorsMap from "@/components/VisitorsMap.vue";
import DateRangePicker from "@/components/DateRangePicker.vue";

const visitors = ref(null);
const loading = ref(true);
let params = { range: "month" };

async function load(p) {
  params = p || params;
  loading.value = true;
  try {
    const v = await api.get("/dashboard/visitors/", { params });
    visitors.value = v.data;
  } finally {
    loading.value = false;
  }
}

onMounted(() => load(params));

const deviceIcon = { mobile: "📱", tablet: "📲", desktop: "🖥️" };
const totalDeviceViews = computed(() =>
  (visitors.value?.devices || []).reduce((s, d) => s + d.count, 0)
);
const pct = (n) => (totalDeviceViews.value ? Math.round((n / totalDeviceViews.value) * 100) : 0);
</script>

<template>
  <div>
    <div class="between mb wrap">
      <div>
        <h1 class="page-title" style="margin: 0">Store Visitors</h1>
        <p v-if="visitors" class="muted" style="margin: 2px 0 0; font-size: 0.85rem">
          Showing: <strong>{{ visitors.range.label }}</strong>
        </p>
      </div>
    </div>

    <DateRangePicker initial="month" @change="load" />

    <div v-if="loading" class="loading-box"><div class="spinner"></div></div>

    <template v-else-if="visitors">
      <div class="grid" style="grid-template-columns: repeat(auto-fit, minmax(180px, 1fr))">
        <div class="stat"><div class="label">Page Views</div><div class="value sky">{{ visitors.total_views }}</div></div>
        <div class="stat"><div class="label">Unique Visitors</div><div class="value">{{ visitors.unique_visitors }}</div></div>
        <div class="stat"><div class="label">Located Cities</div><div class="value">{{ visitors.top_locations.length }}</div></div>
      </div>

      <div class="grid mt r-cols" style="grid-template-columns: 1.5fr 1fr; align-items: start">
        <!-- Map -->
        <div class="card">
          <div class="card-pad"><h3 style="margin: 0">Where visitors are</h3></div>
          <div style="padding: 0 16px 16px">
            <VisitorsMap :points="visitors.map_points" />
            <p v-if="!visitors.map_points.length" class="hint mt">No located visits in this period.</p>
          </div>
        </div>

        <!-- Devices + locations -->
        <div>
          <div class="card card-pad">
            <h3>Devices</h3>
            <div v-for="d in visitors.devices" :key="d.device_type" class="mb">
              <div class="between" style="font-size: 0.86rem; margin-bottom: 4px">
                <span>{{ deviceIcon[d.device_type] || "•" }} {{ d.device_type }}</span>
                <span class="muted">{{ d.count }} ({{ pct(d.count) }}%)</span>
              </div>
              <div class="bar"><div class="bar-fill" :style="{ width: pct(d.count) + '%' }"></div></div>
            </div>
            <p v-if="!visitors.devices.length" class="muted">No data in this period.</p>
          </div>

          <div class="card card-pad mt">
            <h3>Top Locations</h3>
            <table style="width: 100%; font-size: 0.88rem">
              <tr v-for="(l, i) in visitors.top_locations" :key="i">
                <td style="padding: 4px 0">📍 {{ l.city }}<span class="muted">, {{ l.country }}</span></td>
                <td class="right"><span class="badge badge-blue">{{ l.count }}</span></td>
              </tr>
            </table>
            <p v-if="!visitors.top_locations.length" class="muted">No locations in this period.</p>
          </div>

          <div class="card card-pad mt" v-if="visitors.browsers && visitors.browsers.length">
            <h3>Browsers</h3>
            <div v-for="b in visitors.browsers" :key="b.browser" class="between" style="font-size: 0.86rem; padding: 3px 0">
              <span>{{ b.browser }}</span><span class="badge badge-gray">{{ b.count }}</span>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.bar { height: 8px; background: var(--sky-100); border-radius: 999px; overflow: hidden; }
.bar-fill { height: 100%; background: var(--sky-500); border-radius: 999px; }
</style>
