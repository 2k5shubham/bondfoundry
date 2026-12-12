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
        rewritten = _LOCALE_RE.sub(r"\1/", text)
        if rewritten != text:
            path.write_text(rewritten, encoding="utf-8")
            LOG.info("Rewrote locale-prefixed URLs in %s", name)
