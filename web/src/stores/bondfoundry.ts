import { defineStore } from "pinia";
import { api } from "../api";

export const useBondFoundryStore = defineStore("bondfoundry", {
  state: () => ({
    status: null as any,
    policy: null as any,
    portfolios: [] as any[],
    positions: {} as Record<string, any[]>,
    audit: [] as any[],
  }),
  actions: {
    async refreshAll() {
      try {
        const [status, policy, portfolios, audit] = await Promise.all([
          api.get<any>("/status").catch(() => null),
          api.get<any>("/policy").catch(() => null),
          api.get<any[]>("/portfolios").catch(() => []),
          api.get<any[]>("/audit").catch(() => []),
        ]);
        this.status = status;
        this.policy = policy;
        this.portfolios = portfolios ?? [];
        this.audit = audit ?? [];
      } catch (e) { /* keep last good values */ }
    },
    async loadPositions(portfolioId: string) {
      this.positions[portfolioId] = await api
        .get<any[]>(`/positions/${encodeURIComponent(portfolioId)}`)
        .catch(() => []);
    },
  },
});
