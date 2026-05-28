import { defineStore } from "pinia";
import { api } from "../api";

interface CreateSessionResponse {
  session_id: string;
  human_actor_id: string;
  llm_actor_id: string;
  tenant_id: string;
  portfolio_ids: string[];
  model: string;
}

export const useSessionStore = defineStore("session", {
  state: () => ({
    sessionId: null as string | null,
    humanActorId: null as string | null,
    llmActorId: null as string | null,
    portfolioIds: [] as string[],
    model: null as string | null,
  }),
  actions: {
    async ensureSession(portfolioIds: string[]) {
      if (this.sessionId && this.portfolioIds.join(",") === portfolioIds.join(",")) {
        return this.sessionId;
      }
      const res = await api.post<CreateSessionResponse>("/sessions", { portfolio_ids: portfolioIds });
      this.sessionId = res.session_id;
      this.humanActorId = res.human_actor_id;
      this.llmActorId = res.llm_actor_id;
      this.portfolioIds = res.portfolio_ids;
      this.model = res.model;
      return res.session_id;
    },
    reset() {
      this.sessionId = null;
      this.humanActorId = null;
      this.llmActorId = null;
      this.portfolioIds = [];
      this.model = null;
    },
  },
});
