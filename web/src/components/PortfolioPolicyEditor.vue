<script setup lang="ts">
/**
 * PortfolioPolicyEditor.vue
 *
 * T3 policy editor — manager-only. Edits go through the same
 * `update_portfolio_policy` MCP tool the agent would call, so they hit
 * dual-HITL approval, hash-chained audit, and the
 * `policy_overrides_history` append-only table.
 *
 * Read-only when the current actor's role for the selected portfolio
 * is not `manager`. Pending changes are surfaced inline so the second
 * approver sees the verbatim diff before confirming.
 */

import { computed, ref, watch } from 'vue'

interface PortfolioPolicy {
  materiality_usd: string
  require_rationale_above_usd: string
  llm_blocked_tools: string[]
  framework_ref?: Record<string, any>
}

interface Props {
  portfolioId: string
  initialPolicy: PortfolioPolicy
  isManager: boolean
  pendingApproval?: {
    approval_id: string
    rationale: string
    approver_a_id: string
    policy_before: PortfolioPolicy
    policy_after: PortfolioPolicy
  } | null
}

const props = defineProps<Props>()
const emit = defineEmits<{
  (e: 'propose', payload: { changes: PortfolioPolicy; rationale: string; citations: string[] }): void
  (e: 'approve', approvalId: string): void
  (e: 'reject', approvalId: string): void
}>()

const draft = ref<PortfolioPolicy>(structuredClone(props.initialPolicy))
const rationale = ref('')
const citations = ref<string[]>([])

watch(() => props.initialPolicy, (next) => {
  draft.value = structuredClone(next)
})

const diff = computed(() => {
  const changed: Record<string, [unknown, unknown]> = {}
  for (const key of Object.keys(draft.value) as (keyof PortfolioPolicy)[]) {
    const a = (props.initialPolicy as any)[key]
    const b = (draft.value as any)[key]
    if (JSON.stringify(a) !== JSON.stringify(b)) {
      changed[key as string] = [a, b]
    }
  }
  return changed
})

const hasChanges = computed(() => Object.keys(diff.value).length > 0)

function propose() {
  emit('propose', {
    changes: draft.value,
    rationale: rationale.value,
    citations: citations.value,
  })
}

function approve() {
  if (!props.pendingApproval) return
  emit('approve', props.pendingApproval.approval_id)
}

function reject() {
  if (!props.pendingApproval) return
  emit('reject', props.pendingApproval.approval_id)
}
</script>

<template>
  <section class="portfolio-policy-editor">
    <header class="header">
      <h2>Portfolio policy — {{ portfolioId }}</h2>
      <span v-if="!isManager" class="role-warning">
        Read-only — manager role required to edit policy.
      </span>
    </header>

    <div class="grid">
      <label>
        <span>materiality_usd</span>
        <input v-model="draft.materiality_usd" :disabled="!isManager" />
      </label>
      <label>
        <span>require_rationale_above_usd</span>
        <input v-model="draft.require_rationale_above_usd" :disabled="!isManager" />
      </label>
      <label>
        <span>llm_blocked_tools (comma-separated)</span>
        <input
          :value="draft.llm_blocked_tools.join(', ')"
          :disabled="!isManager"
          @input="(e) => (draft.llm_blocked_tools = (e.target as HTMLInputElement).value
            .split(',').map(s => s.trim()).filter(Boolean))"
        />
      </label>
    </div>

    <section v-if="hasChanges && isManager" class="diff-pane">
      <h3>Pending change</h3>
      <ul>
        <li v-for="(value, key) in diff" :key="key">
          <strong>{{ key }}</strong>:
          <code>{{ JSON.stringify(value[0]) }}</code>
          →
          <code>{{ JSON.stringify(value[1]) }}</code>
        </li>
      </ul>
      <label>
        <span>Rationale (required)</span>
        <textarea v-model="rationale" rows="3" placeholder="Why this change?" />
      </label>
      <label>
        <span>Citations (one URI per line)</span>
        <textarea
          :value="citations.join('\n')"
          rows="3"
          placeholder="bondfoundry://ic-memo/2026-Q2"
          @input="(e) => (citations = (e.target as HTMLTextAreaElement).value
            .split('\n').map(s => s.trim()).filter(Boolean))"
        />
      </label>
      <button type="button" :disabled="!rationale" @click="propose">Propose change (dual-HITL)</button>
    </section>

    <section v-if="pendingApproval" class="approval-pane">
      <h3>Awaiting second approver</h3>
      <p class="meta">
        Proposed by <code>{{ pendingApproval.approver_a_id }}</code>.
        You cannot self-approve.
      </p>
      <pre>{{ pendingApproval.rationale }}</pre>
      <div class="diff">
        <pre><code>before: {{ JSON.stringify(pendingApproval.policy_before, null, 2) }}</code></pre>
        <pre><code>after:  {{ JSON.stringify(pendingApproval.policy_after, null, 2) }}</code></pre>
      </div>
      <div class="actions">
        <button type="button" class="approve" @click="approve">Approve as second manager</button>
        <button type="button" class="reject" @click="reject">Reject</button>
      </div>
    </section>
  </section>
</template>

<style scoped>
.portfolio-policy-editor { display: flex; flex-direction: column; gap: 1rem; padding: 1rem; }
.header { display: flex; align-items: baseline; justify-content: space-between; }
.role-warning { font-size: 0.875rem; color: #b45309; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }
label { display: flex; flex-direction: column; gap: 0.25rem; font-size: 0.875rem; }
input, textarea { padding: 0.5rem; border: 1px solid #cbd5e1; border-radius: 4px; font-family: ui-monospace, monospace; }
input:disabled, textarea:disabled { background: #f1f5f9; cursor: not-allowed; }
.diff-pane, .approval-pane { border-top: 1px solid #cbd5e1; padding-top: 1rem; }
.diff-pane ul { font-family: ui-monospace, monospace; font-size: 0.875rem; }
.diff-pane code { background: #f1f5f9; padding: 0.125rem 0.25rem; border-radius: 2px; }
.approval-pane .actions { display: flex; gap: 0.5rem; }
.approve { background: #16a34a; color: white; }
.reject { background: #dc2626; color: white; }
button { padding: 0.5rem 1rem; border-radius: 4px; border: none; cursor: pointer; }
button:disabled { opacity: 0.5; cursor: not-allowed; }
.meta { font-size: 0.875rem; color: #64748b; }
.diff { display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; }
.diff pre { background: #f8fafc; padding: 0.5rem; border-radius: 4px; overflow: auto; font-size: 0.75rem; }
</style>
