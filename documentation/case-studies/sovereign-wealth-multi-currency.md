---
description: Case study — sovereign wealth fund with multi-currency portfolios.
---

# Sovereign wealth — multi-currency

- **Scale.** Multiple base currencies (USD, EUR, JPY, GBP). Per-currency portfolios.
- **Per-portfolio materiality.** USD portfolios: $50M. EUR: €45M. JPY: ¥5B (encoded as `materiality_usd: 35000000`). GBP: £40M.
- **Identity.** Okta + jurisdiction-specific access lists.
- **Compliance overlay.** Custom clause text per jurisdiction (sovereign mandates differ); the audit log cites the right jurisdiction's text via portfolio_id lookup.
- **Why BondFoundry.** Building this internally would have taken 3 quarters; the policy gate as a pure function + verbatim clauses gave the audit story immediately.
