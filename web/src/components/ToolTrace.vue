<script setup lang="ts">
import type { ChatMessage } from "../stores/chat";
defineProps<{ messages: ChatMessage[] }>();
</script>

<template>
  <div class="space-y-1 text-xs">
    <div v-for="(m, i) in messages" :key="i">
      <span v-if="m.role === 'tool_use'" class="text-bond-700">
        → {{ m.tool }}
        <code class="text-slate-500">({{ JSON.stringify(m.input).slice(0, 100) }})</code>
      </span>
      <span v-else-if="m.role === 'tool_result'" :class="m.ok ? 'text-emerald-700' : 'text-amber-700'">
        ← {{ m.ok ? 'ok' : 'needs approval' }} <span class="text-slate-400">[{{ m.toolCallId }}]</span>
      </span>
    </div>
  </div>
</template>
