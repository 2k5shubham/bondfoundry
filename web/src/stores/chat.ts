import { defineStore } from "pinia";
import { api, streamChat } from "../api";
import { useSessionStore } from "./session";

export interface ChatMessage {
  role: "user" | "assistant" | "tool_use" | "tool_result" | "system";
  text?: string;
  tool?: string;
  input?: any;
  toolCallId?: string;
  ok?: boolean;
  requiresApproval?: boolean;
}

export interface PendingApproval {
  approval_id: string;
  tool: string;
  portfolio_id: string | null;
  reason: string;
  envelope: any;
}

export const useChatStore = defineStore("chat", {
  state: () => ({
    messages: [] as ChatMessage[],
    pending: [] as PendingApproval[],
    inflight: false,
    lastError: null as string | null,
  }),
  actions: {
    async send(text: string, portfolioIds: string[]) {
      const session = useSessionStore();
      const sid = await session.ensureSession(portfolioIds);
      this.messages.push({ role: "user", text });
      this.inflight = true;
      this.lastError = null;
      try {
        await streamChat(sid, text, (evt) => {
          if (evt.event === "text") {
            this.messages.push({ role: "assistant", text: evt.text });
          } else if (evt.event === "tool_use") {
            this.messages.push({ role: "tool_use", tool: evt.tool, input: evt.input, toolCallId: evt.id });
          } else if (evt.event === "tool_result") {
            this.messages.push({
              role: "tool_result",
              toolCallId: evt.id,
              ok: evt.ok,
              requiresApproval: evt.requires_human_approval,
            });
          } else if (evt.event === "approval") {
            this.pending.push({
              approval_id: evt.approval_id,
              tool: evt.tool,
              portfolio_id: evt.portfolio_id,
              reason: evt.reason,
              envelope: evt.envelope,
            });
          } else if (evt.event === "error") {
            this.lastError = evt.message;
          }
        });
      } catch (e: any) {
        this.lastError = String(e.message ?? e);
      } finally {
        this.inflight = false;
      }
    },
    async resolveApproval(id: string, action: "approve" | "reject", rationale: string) {
      const out = await api.post<any>(`/approvals/${id}/resolve`, { action, rationale });
      // Drop from pending if it's now resolved (single-HITL) or transition to AWAIT_SECOND.
      if (out.state === "RESOLVED") {
        this.pending = this.pending.filter((p) => p.approval_id !== id);
      }
      this.messages.push({
        role: "system",
        text: `Approval ${id} → ${out.state} (${action})`,
      });
      return out;
    },
  },
});
