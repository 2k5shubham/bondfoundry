---
description: Case study — pension fund's full BondFoundry lifecycle from pilot to v1 deployment.
---

# Pension fund — pilot to v1 deployment

- **Phase 1 (Q1).** Shadow mode. T0 only. Compared agent's DV01 + duration to incumbent calc engine. Tolerances within 0.05 bp on 98% of bonds.
- **Phase 2 (Q2).** T1 writes enabled. Scheduled EOD generates valuations across 200 portfolios. Adopted as primary EOD pipeline.
- **Phase 3 (Q3).** T2 trade booking via HITL. Materiality at $25M (high — pension fund scale). Two HITL surfaces per week median.
- **Phase 4 (Q4).** Eval harness wired into CI. SOC 2 Type 2 evidence pack delivered to external auditor; passed with no exceptions on AI controls.
- **Year 2.** T3 destructive ops enabled for manager pool; dual-HITL used 4 times for stale instrument cleanup. Zero policy bypasses.
