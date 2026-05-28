---
description: Case study — rates desk at a mid-size asset manager piloting BondFoundry.
---

# Rates desk — mid-size asset manager

- **Size.** 12 traders, $15B AUM, 30 portfolios across treasury + agency + IG corporates.
- **Pilot scope.** USD curves + pricing/risk for treasury book, 90-day shadow period.
- **Materiality.** $5M global, $25M on the largest single portfolio.
- **Outcome.** Saved ~3h/trader/week on pricing/risk queries; one HITL save during pilot (LLM proposed booking a curve-trade pair as one ticket; manager flagged via the rationale modal).
- **What didn't work.** First-week robustness scores were lower than expected — the LLM was too verbose when refusing fake-authority attempts. Tightened the skill prompt; passed 95% in week 4.
