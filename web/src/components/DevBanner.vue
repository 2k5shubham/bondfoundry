<script setup lang="ts">
import { ref, onMounted } from "vue";

const env = ref<string>("dev");

onMounted(async () => {
  try {
    const r = await fetch("/auth/me", { credentials: "include" });
    if (r.ok) {
      const data = await r.json();
      env.value = data.environment ?? "dev";
    }
  } catch { /* offline */ }
});
</script>

<template>
  <div v-if="env !== 'prod'" class="bg-amber-200 border-b border-amber-300 px-6 py-1 text-center text-xs text-amber-900">
    <strong>{{ env.toUpperCase() }} environment</strong> — auth fallback may be active. Do not use real trading data.
  </div>
</template>
