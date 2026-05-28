---
description: Add a new tenant + portfolio + manager user to a running BondFoundry deployment.
---

# Add a tenant

Right now this is a Postgres-level operation; a tenant-creation tool is on the v1.0 roadmap.

```sql
INSERT INTO tenants (id, name) VALUES ('acme', 'Acme Fund');
INSERT INTO portfolios (id, tenant_id, name, base_ccy)
  VALUES ('acme:treasury', 'acme', 'Treasury Book', 'USD');
INSERT INTO actors (id, kind, display_name, tenant_id)
  VALUES ('human:oidc:alice@acme.com', 'human', 'Alice', 'acme');
INSERT INTO actor_portfolio_access (actor_id, portfolio_id, role)
  VALUES ('human:oidc:alice@acme.com', 'acme:treasury', 'manager');
```

Add a portfolio-specific override to `config/policy.yaml`:

```yaml
portfolios:
  acme:treasury:
    materiality_usd: 5000000
```

Restart the engine + agent. Alice can now sign in (assuming OIDC), switch to `acme` tenant, and see `acme:treasury` in her portfolio picker.
