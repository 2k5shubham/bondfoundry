import { defineStore } from "pinia";

interface Tenant {
  id: string;
  name: string;
}

export const useTenantStore = defineStore("tenant", {
  state: () => ({
    tenants: [] as Tenant[],
    activeTenantId: localStorage.getItem("bf:tenant") ?? "demo",
  }),
  actions: {
    setActiveTenant(id: string) {
      this.activeTenantId = id;
      localStorage.setItem("bf:tenant", id);
    },
    async loadTenants() {
      try {
        const res = await fetch("/tenants", { credentials: "include" });
        if (!res.ok) return;
        const data = await res.json();
        this.tenants = data.items ?? data ?? [];
      } catch { /* offline */ }
    },
  },
});
