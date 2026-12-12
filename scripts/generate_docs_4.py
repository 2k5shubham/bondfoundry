"""Fourth batch: starter policies + assets + hooks + overrides."""

from __future__ import annotations

import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "documentation"


def write(path: str, description: str, body: str) -> None:
    full = ROOT / path
    full.parent.mkdir(parents=True, exist_ok=True)
    front = f"---\ndescription: {description}\n---\n\n"
    full.write_text(front + textwrap.dedent(body).strip() + "\n", encoding="utf-8")


def write_raw(path: str, body: str) -> None:
    full = ROOT / path
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(textwrap.dedent(body).lstrip(), encoding="utf-8")


# ---- Starter policies (.md + .yaml) -----------------------------------

STARTERS = {
    "rates-desk": {
        "summary": "Rates desk at a mid-size asset manager — long-only treasury book with moderate materiality.",
        "materiality": 5000000,
        "rationale": 500000,
        "overrides": {
            "demo:treasury": {"materiality_usd": 25000000},
        },
        "blocked": [],
    },
    "credit-desk": {
        "summary": "Credit desk — tighter materiality and an LLM blocklist on destructive instrument ops.",
        "materiality": 1000000,
        "rationale": 100000,
        "overrides": {},
        "blocked": ["delete_instrument", "purge_trades"],
    },
    "multi-strategy-fund": {
        "summary": "Multi-strategy fund with per-strategy portfolio overrides.",
        "materiality": 2000000,
        "rationale": 250000,
        "overrides": {
            "fund:rates": {"materiality_usd": 5000000},
            "fund:credit": {"materiality_usd": 500000},
            "fund:fx": {"materiality_usd": 1000000},
        },
        "blocked": [],
    },
    "treasury-asset-manager": {
        "summary": "Institutional treasury asset manager — high materiality, large positions.",
        "materiality": 10000000,
        "rationale": 1000000,
        "overrides": {},
        "blocked": [],
    },
    "hedge-fund-fixed-income-arb": {
        "summary": "Fixed-income arbitrage hedge fund — low materiality, high-touch desk.",
        "materiality": 500000,
        "rationale": 50000,
        "overrides": {},
        "blocked": ["create_trade", "upload_trades_csv"],
    },
    "family-office": {
        "summary": "Family office — conservative; small team; broad LLM blocklist.",
        "materiality": 250000,
        "rationale": 25000,
        "overrides": {},
        "blocked": ["create_trade", "delete_instrument", "purge_trades", "update_portfolio_policy"],
    },
    "pension-fund": {
        "summary": "Pension fund — very high materiality; quarterly rebalance cadence.",
        "materiality": 25000000,
        "rationale": 2500000,
        "overrides": {
            "pension:credit": {"materiality_usd": 10000000},
        },
        "blocked": [],
    },
    "sovereign-wealth": {
        "summary": "Sovereign wealth fund — highest materiality with per-jurisdiction overrides.",
        "materiality": 50000000,
        "rationale": 5000000,
        "overrides": {
            "swf:usd": {"materiality_usd": 50000000},
            "swf:eur": {"materiality_usd": 45000000},
            "swf:jpy": {"materiality_usd": 35000000},  # ~5B JPY
            "swf:gbp": {"materiality_usd": 50000000},
        },
        "blocked": [],
    },
    "pre-launch-fund": {
        "summary": "Pre-launch fund — lowest materiality during controls buildout.",
        "materiality": 100000,
        "rationale": 10000,
        "overrides": {},
        "blocked": [
            "create_trade",
            "create_instrument",
            "upload_trades_csv",
            "delete_instrument",
            "purge_trades",
            "update_portfolio_policy",
        ],
    },
}


def yaml_render(cfg: dict) -> str:
    lines = [
        f"materiality_usd: {cfg['materiality']}",
        f"require_rationale_above_usd: {cfg['rationale']}",
        f"llm_blocked_tools: {cfg['blocked']}",
        "",
    ]
    if cfg["overrides"]:
        lines.append("portfolios:")
        for pid, over in cfg["overrides"].items():
            lines.append(f"  {pid}:")
            for k, v in over.items():
                lines.append(f"    {k}: {v}")
    return "\n".join(lines).rstrip() + "\n"


for name, cfg in STARTERS.items():
    write(
        f"policy-library/starter-policies/{name}.md",
        cfg["summary"],
        f"""
        # {name.replace("-", " ").title()}

        {cfg["summary"]}

        - **Materiality:** ${cfg["materiality"]:,} (T2 routes to HITL above this)
        - **Rationale threshold:** ${cfg["rationale"]:,} (humans must record rationale above this)
        - **LLM blocked tools:** {", ".join(cfg["blocked"]) if cfg["blocked"] else "none"}
        - **Per-portfolio overrides:** {len(cfg["overrides"])}

        ## YAML

        Copy [`{name}.yaml`]({name}.yaml) verbatim into your `config/policy.yaml`,
        or merge with your existing clause text overrides.

        ```yaml
        {yaml_render(cfg).strip().replace(chr(10), chr(10) + "        ")}
        ```
        """,
    )
    write_raw(
        f"policy-library/starter-policies/{name}.yaml",
        f"# {cfg['summary']}\n{yaml_render(cfg)}",
    )


# ---- assets ------------------------------------------------------------

LOGO_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 64" width="240" height="64">
  <text x="0" y="46" font-family="-apple-system, BlinkMacSystemFont, sans-serif"
        font-size="36" font-weight="700" fill="#1f4593">BondFoundry</text>
</svg>
"""

LOGO_MARK_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
  <circle cx="32" cy="32" r="30" fill="#1f4593"/>
  <text x="32" y="44" font-family="-apple-system, BlinkMacSystemFont, sans-serif"
        font-size="32" font-weight="800" fill="#fff" text-anchor="middle">B</text>
</svg>
"""

FAVICON_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" width="16" height="16">
  <rect width="16" height="16" rx="3" fill="#1f4593"/>
  <text x="8" y="12" font-family="sans-serif" font-size="11"
        font-weight="800" fill="#fff" text-anchor="middle">B</text>
</svg>
"""

HERO_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 360" width="720" height="360">
  <rect width="720" height="360" fill="#f5f5f7"/>
  <text x="360" y="40" text-anchor="middle"
        font-family="-apple-system, BlinkMacSystemFont, sans-serif"
        font-size="22" font-weight="700" fill="#1f4593">BondFoundry — the policy gate</text>
  <g font-family="-apple-system, sans-serif" font-size="13" fill="#111">
    <rect x="40" y="80" width="160" height="60" rx="6" fill="#dcebff" stroke="#3066d6"/>
    <text x="120" y="116" text-anchor="middle">trades + curves + market data</text>
    <line x1="200" y1="110" x2="280" y2="180" stroke="#1f4593" stroke-width="2" marker-end="url(#a)"/>
    <rect x="280" y="160" width="160" height="60" rx="6" fill="#1f4593"/>
    <text x="360" y="196" text-anchor="middle" fill="#fff" font-weight="600">policy gate</text>
    <line x1="440" y1="180" x2="520" y2="100" stroke="#1f4593" stroke-width="2" marker-end="url(#a)"/>
    <rect x="520" y="80" width="160" height="60" rx="6" fill="#dcebff" stroke="#3066d6"/>
    <text x="600" y="108" text-anchor="middle">append-only audit</text>
    <text x="600" y="126" text-anchor="middle" font-size="11" fill="#666">verbatim rule text</text>
    <line x1="440" y1="220" x2="520" y2="280" stroke="#1f4593" stroke-width="2" marker-end="url(#a)"/>
    <rect x="520" y="270" width="160" height="60" rx="6" fill="#dcebff" stroke="#3066d6"/>
    <text x="600" y="298" text-anchor="middle">HITL approval</text>
    <text x="600" y="316" text-anchor="middle" font-size="11" fill="#666">human confirms</text>
  </g>
  <defs>
    <marker id="a" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto">
      <path d="M0,0 L10,5 L0,10 Z" fill="#1f4593"/>
    </marker>
  </defs>
</svg>
"""

EXTRA_CSS = """\
.md-grid { max-width: 78rem; }
.md-header { background: linear-gradient(90deg,#1f4593,#3066d6); }
.md-typeset h1 { color: #1f4593; font-weight: 700; }
.md-typeset table:not([class]) th { background: #f5f5f7; }
"""

write_raw("assets/logo.svg", LOGO_SVG)
write_raw("assets/logo-mark.svg", LOGO_MARK_SVG)
write_raw("assets/favicon.svg", FAVICON_SVG)
write_raw("assets/hero-policy-gate.svg", HERO_SVG)
write_raw("assets/extra.css", EXTRA_CSS)
write_raw(
    "assets/PLACEHOLDERS.md",
    """# Asset placeholders

The SVGs in this directory are workable but minimal. Replace with polished
design exports (Figma → SVG) before launch:

- `logo.svg` — full wordmark, 240×64
- `logo-mark.svg` — square mark for favicons + thumbnails
- `favicon.svg` — 16×16 / 32×32 safe
- `hero-policy-gate.svg` — landing-page hero, 720×360
""",
)


# ---- mkdocs hooks ------------------------------------------------------

write_raw(
    "hooks/fix_llmstxt.py",
    '''\
"""Post-build hook for the mkdocs-llmstxt + mkdocs-static-i18n interaction.

The i18n plugin builds locales sequentially; the last-built locale's URLs end
up in llms.txt and llms-full.txt. We rewrite those to the canonical English
URLs so AI agents fetching the project metadata land on the default locale.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

LOG = logging.getLogger("mkdocs.hooks.fix_llmstxt")

# Match URLs containing a locale segment like /de/, /fr/, /ja/.
_LOCALE_RE = re.compile(r"(https?://[^/]+)/(de|fr|ja)/")


def on_post_build(config) -> None:
    site_dir = Path(config["site_dir"])
    for name in ("llms.txt", "llms-full.txt"):
        path = site_dir / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        rewritten = _LOCALE_RE.sub(r"\\1/", text)
        if rewritten != text:
            path.write_text(rewritten, encoding="utf-8")
            LOG.info("Rewrote locale-prefixed URLs in %s", name)
''',
)

write_raw("robots.txt", "User-agent: *\nAllow: /\n")


# ---- overrides ---------------------------------------------------------

write_raw(
    "overrides/partials/copyright.html",
    """\
{% set year = "2026" %}
<div class="md-copyright">
  <small>
    {{ config.copyright }}
    &middot; <a href="https://github.com/esploro-group/bondfoundry">source</a>
    &middot; <a href="https://github.com/esploro-group/bondfoundry/blob/main/SECURITY.md">security policy</a>
  </small>
</div>
""",
)

print(f"Wrote {len(STARTERS) * 2 + 7} files (starter policies + assets + hooks).")
