---
description: Case study — $50B AUM credit fund.
---

# Credit fund — $50B AUM

- **Use case.** Pricing + scenario analysis across IG/HY universe; trade booking stays in OMS.
- **Configuration.** Per-portfolio materiality (HY: $500K; IG: $2M). LLM blocked from `delete_instrument` globally.
- **Audit posture.** Quarterly audit extract integrated into SOC 2 evidence pack.
- **Eval cadence.** Weekly full battery; policy = 100% / robustness = 97% over the pilot quarter.
- **Bottleneck.** Bloomberg BVAL adapter (M8) — currently using CSV snapshots; pilot teams want native fetch.
