"""MkDocs hook smoothing the mkdocs-llmstxt + mkdocs-static-i18n interaction.

1. The i18n plugin builds locales sequentially and renames the source URIs
   of translated pages (``index.md`` / ``index.de.md`` ...). mkdocs-llmstxt
   expands its section globs before that happens, then warns -- failing
   ``mkdocs build --strict`` -- about every translated page it never saw
   rendered. Just before llmstxt writes its output we drop those entries.
2. The last-built locale's URLs end up in llms.txt and llms-full.txt. Once
   the build has finished we rewrite them to the canonical English URLs so
   AI agents fetching the project metadata land on the default locale.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from mkdocs.plugins import event_priority

LOG = logging.getLogger("mkdocs.hooks.fix_llmstxt")

# Match URLs containing a locale segment like /de/, /fr/, /ja/.
_LOCALE_RE = re.compile(r"(https?://[^/]+(?:/[^/]+)*?)/(de|fr|ja)/")

_site_dir: Path | None = None


@event_priority(100)  # run before mkdocs-llmstxt's own on_post_build
def on_post_build(config: Any) -> None:
    global _site_dir
    _site_dir = Path(config["site_dir"])
    plugin = config["plugins"].get("llmstxt")
    sections = getattr(plugin, "_sections", None)
    rendered = getattr(plugin, "_md_pages", None)
    if isinstance(sections, dict) and isinstance(rendered, dict):
        for name, uris in sections.items():
            sections[name] = {uri: desc for uri, desc in uris.items() if uri in rendered}


def on_shutdown() -> None:
    if _site_dir is None:
        return
    for name in ("llms.txt", "llms-full.txt"):
        path = _site_dir / name
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        rewritten = _LOCALE_RE.sub(r"\1/", text)
        if rewritten != text:
            path.write_text(rewritten, encoding="utf-8")
            LOG.info("Rewrote locale-prefixed URLs in %s", name)
