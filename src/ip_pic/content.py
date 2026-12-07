"""Body-slot compatibility API; whole articles use plan_article and its CLI."""
from __future__ import annotations

from typing import Any

from .article_coverage import plan_article
from .errors import IPPicError


def plan_article_slots(article: str) -> list[dict[str, Any]]:
    """Return every substantive body section, without the former 8-slot truncation.

    This compatibility API returns body slots only. Whole-article workflows must
    use plan_article (default scope=article) to include the required cover.
    """
    try:
        plan = plan_article(
            article,
            scope="body-only",
            scope_reason="body-slot compatibility API",
        )
    except ValueError as exc:
        raise IPPicError(str(exc)) from exc
    return plan["slots"]
