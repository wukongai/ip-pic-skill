"""Portable, compile-only article coverage planning and delivery checks."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

SCHEMA = "ip-article-plan/v1"
POLICY_VERSION = "1.0.0"
COVER_TEMPLATE = "custom-ip-wechat-cover-v1"
BODY_TEMPLATE = "custom-ip-handdrawn-article-v1"
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
IMAGE = re.compile(r"!\[[^\]\n]*\]\(([^)\n]+)\)|!\[\[([^\]\n]+)\]\]")


class _HTMLText(HTMLParser):
    """Retain semantic headings, including decorated h3, without executing HTML."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0
        self.heading_level = 0
        self.heading_parts: list[str] = []

    def _flush_heading(self) -> None:
        if self.heading_level:
            heading = re.sub(r"\s+", " ", "".join(self.heading_parts)).strip()
            self.parts.append("\n" + "#" * self.heading_level + " " + heading + "\n")
            self.heading_level = 0
            self.heading_parts = []

    def close(self) -> None:
        super().close()
        self._flush_heading()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "pre"}:
            self.hidden += 1
        if self.hidden:
            return
        if re.fullmatch(r"h[1-6]", tag):
            self._flush_heading()
            self.heading_level = int(tag[1])
        elif self.heading_level:
            if tag in {"br", "p", "div"}:
                self.heading_parts.append(" ")
        elif tag in {"p", "section", "div", "li", "br"}:
            self.parts.append("\n")
        elif tag == "img":
            source = dict(attrs).get("src") or ""
            self.parts.append(f"\n![existing image]({source})\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "pre"}:
            self.hidden = max(0, self.hidden - 1)
        if not self.hidden and re.fullmatch(r"h[1-6]", tag):
            self._flush_heading()
            return
        if not self.hidden and (re.fullmatch(r"h[1-6]", tag) or tag in {"p", "section", "div", "li"}):
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            if self.heading_level:
                self.heading_parts.append(data)
            else:
                self.parts.append(data)


def _clean(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"[*_`~]", "", text)).strip()


def _sections(article: str) -> tuple[str, list[dict[str, Any]]]:
    text = article.lstrip("\ufeff")
    front = re.match(r"\A---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.S)
    title = ""
    if front:
        title_match = re.search(r"^title:\s*(.+)$", front.group(1), re.M)
        if title_match:
            title = title_match.group(1).strip().strip("\"'")
        text = text[front.end():]
    if re.search(r"<h[1-6]\b", text, re.I):
        parser = _HTMLText()
        parser.feed(text)
        parser.close()
        text = "".join(parser.parts)
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] = {"level": 0, "heading": "导语", "body": [], "path": []}
    stack: list[tuple[int, str]] = []
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if not fence:
                fence = marker.group(1)
            elif marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = ""
            continue
        if fence:
            continue
        match = HEADING.match(line)
        if match:
            level, heading = len(match.group(1)), _clean(match.group(2))
            if level == 1 and not sections and not stack:
                title = heading
                continue
            if current["body"] or current["level"]:
                sections.append(current)
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, heading))
            current = {"level": level, "heading": heading, "body": [], "path": [h for _, h in stack]}
        else:
            current["body"].append(line)
    if current["body"] or current["level"]:
        sections.append(current)
    if sections and not any(section["level"] for section in sections):
        body = "\n".join(line for section in sections for line in section["body"])
        paragraphs = [part for part in re.split(r"\n\s*\n+", body) if _clean(part)]
        if len(paragraphs) >= 4:
            sections = [{"level": 0, "heading": _clean(part)[:48], "body": part.splitlines(), "path": []}
                        for part in paragraphs]
    if not title:
        title = next((_clean(line)[:48] for line in text.splitlines() if _clean(line)), "文章")
    return title, sections


def _outline(headline: str, body: str) -> dict[str, Any]:
    points = [_clean(part) for part in re.split(r"[。！？!?；;]\s*", body) if _clean(part)]
    return {"headline": headline[:48], "summary": body[:120], "points": [p[:48] for p in points[:4]]}


def plan_article(article: str, *, scope: str = "article", scope_reason: str = "",
                 max_body_images: int | None = None,
                 skip_sections: dict[str, str] | None = None) -> dict[str, Any]:
    """Whole articles require a cover; budgets defer sections, never erase them."""
    if not isinstance(article, str) or not article.strip():
        raise ValueError("article content cannot be empty")
    if scope not in {"article", "body-only", "snippet"}:
        raise ValueError("scope must be article, body-only or snippet")
    if scope != "article" and not scope_reason.strip():
        raise ValueError("body-only/snippet requires the user's explicit scope_reason")
    if max_body_images is not None and (type(max_body_images) is not int or max_body_images < 1):
        raise ValueError("max_body_images must be a positive integer")
    title, sections = _sections(article)
    skip_sections = skip_sections or {}
    known_sections = {f"section-{i:03d}" for i in range(1, len(sections) + 1)}
    if not isinstance(skip_sections, dict) or any(
        key not in known_sections or not isinstance(reason, str) or not reason.strip()
        for key, reason in skip_sections.items()
    ):
        raise ValueError("skip_sections needs existing section IDs and explicit non-empty reasons")
    slots: list[dict[str, Any]] = []
    coverage: list[dict[str, Any]] = []
    all_body = " ".join(_clean(IMAGE.sub("", "\n".join(s["body"]))) for s in sections).strip()
    if not all_body and not any(IMAGE.search("\n".join(s["body"])) for s in sections):
        raise ValueError("article has no substantive body or existing images")
    if scope == "article":
        slots.append({
            "id": "article-cover", "role": "cover", "status": "planned",
            "template_id": COVER_TEMPLATE, "size": "1536x656",
            "content_outline": _outline(title, all_body),
            "source": {"heading": title, "heading_level": 1, "heading_path": [title],
                       "selection_basis": "whole-article-cover"},
        })
    body_count = 0
    for index, section in enumerate(sections, 1):
        raw_body = "\n".join(section["body"])
        body = _clean(IMAGE.sub("", raw_body))
        images = [m.group(1) or m.group(2) for m in IMAGE.finditer(raw_body)]
        section_id = f"section-{index:03d}"
        source = {"section_id": section_id, "heading": section["heading"],
                  "heading_level": section["level"], "heading_path": section["path"],
                  "selection_basis": "cognitive-anchor", "source_excerpt": body[:160]}
        entry = {**source, "slot_id": None, "status": "excluded", "reason": "empty-heading"}
        if section_id in skip_sections:
            entry["reason"] = "explicit-review: " + skip_sections[section_id].strip()
            coverage.append(entry)
            continue
        if not body and not images:
            if index < len(sections) and sections[index]["level"] > section["level"]:
                entry["reason"] = "container-heading; child sections assessed independently"
            coverage.append(entry)
            continue
        if max_body_images is not None and body_count >= max_body_images:
            entry.update(status="deferred", reason="explicit-body-image-budget")
            coverage.append(entry)
            continue
        body_count += 1
        slot_id = f"article-slot-{body_count:02d}"
        status = "reuse-candidate" if images else "planned"
        entry.update(slot_id=slot_id, status=status, reason="independent-section-content")
        coverage.append(entry)
        slots.append({"id": slot_id, "role": "body", "status": status,
                      "template_id": BODY_TEMPLATE, "size": "1536x864",
                      "content_outline": _outline(title if section["heading"] == "导语" else section["heading"], body or title),
                      "source": source, "existing_images": images})
    deferred = [item["section_id"] for item in coverage if item["status"] == "deferred"]
    return {"schema_version": SCHEMA, "policy_version": POLICY_VERSION,
            "article_sha256": hashlib.sha256(article.encode("utf-8")).hexdigest(),
            "title": title, "scope": scope, "scope_reason": scope_reason.strip(),
            "max_body_images": max_body_images, "cover_required": scope == "article",
            "skip_sections": skip_sections,
            "body_slot_count": body_count, "status": "needs-selection" if deferred else "planned",
            "deferred_sections": deferred, "coverage": coverage, "slots": slots}


def check_delivery(article: str, plan: dict[str, Any], receipts: dict[str, Any],
                   asset_root: Path) -> dict[str, Any]:
    """Check structural coverage and real files; visual approval is a receipt fact."""
    expected = plan_article(article, scope=plan.get("scope", "article"),
                            scope_reason=plan.get("scope_reason", ""),
                            max_body_images=plan.get("max_body_images"),
                            skip_sections=plan.get("skip_sections"))
    errors: list[str] = []
    # Recompute from source: removing a cover/section or editing statuses cannot pass.
    for key in ("schema_version", "policy_version", "article_sha256", "cover_required",
                "coverage", "deferred_sections", "body_slot_count", "slots"):
        if plan.get(key) != expected[key]:
            errors.append(f"plan mismatch: {key}; replan from the current article")
    if expected["deferred_sections"]:
        errors.append("unresolved section coverage: " + ", ".join(expected["deferred_sections"]))
    if not isinstance(receipts, dict) or not isinstance(receipts.get("images"), list):
        raise ValueError("receipts.images must be an array")
    by_id: dict[str, dict[str, Any]] = {}
    for item in receipts["images"]:
        if not isinstance(item, dict) or not isinstance(item.get("slot_id"), str):
            raise ValueError("every receipt needs a slot_id")
        if item["slot_id"] in by_id:
            errors.append("duplicate receipt: " + item["slot_id"])
        by_id[item["slot_id"]] = item
    root = asset_root.resolve()
    used_paths: dict[Path, str] = {}
    for slot in expected["slots"]:
        slot_id = slot["id"]
        receipt = by_id.get(slot_id)
        if not receipt:
            errors.append("missing image receipt: " + slot_id)
            continue
        if receipt.get("visual_qa") != "approved":
            errors.append("visual QA pending: " + slot_id)
        value = receipt.get("image_path")
        if not isinstance(value, str) or not value.strip():
            errors.append("missing image_path: " + slot_id)
            continue
        path = (root / value).resolve()
        try:
            path.relative_to(root)
        except ValueError:
            errors.append("image outside asset_root: " + slot_id)
            continue
        if path in used_paths:
            errors.append(f"image reused across independent slots: {used_paths[path]}, {slot_id}")
        used_paths[path] = slot_id
        try:
            from PIL import Image
            with Image.open(path) as image:
                image.verify()
        except (OSError, ValueError, ImportError) as exc:
            errors.append(f"unreadable image: {slot_id}: {exc}")
    return {"schema_version": "ip-article-delivery-check/v1", "ok": not errors,
            "status": "complete" if not errors else "incomplete",
            "required_images": len(expected["slots"]), "errors": errors,
            "visual_qa_basis": "host-provided approval receipts; no automatic visual judgment"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--article", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="New plan file; existing output is never overwritten")
    parser.add_argument("--scope", default="article", choices=["article", "body-only", "snippet"])
    parser.add_argument("--scope-reason", default="")
    parser.add_argument("--max-body-images", type=int)
    parser.add_argument("--skip-section", action="append", default=[], metavar="ID=REASON",
                        help="Explicit reviewed omission; never inferred from the image budget")
    parser.add_argument("--check", type=Path, help="Validate this plan against the current article and image receipts")
    parser.add_argument("--receipts", type=Path)
    parser.add_argument("--asset-root", type=Path)
    args = parser.parse_args()
    try:
        article = args.article.read_text(encoding="utf-8")
        if args.check:
            if not args.receipts or not args.asset_root or args.output:
                raise ValueError("--check requires --receipts and --asset-root, without --output")
            result = check_delivery(article, json.loads(args.check.read_text(encoding="utf-8")),
                                    json.loads(args.receipts.read_text(encoding="utf-8")), args.asset_root)
        else:
            if args.receipts or args.asset_root:
                raise ValueError("--receipts and --asset-root require --check")
            skips = {}
            for value in args.skip_section:
                section_id, separator, reason = value.partition("=")
                if not separator or section_id in skips:
                    raise ValueError("--skip-section needs a unique ID=REASON")
                skips[section_id] = reason
            result = plan_article(article, scope=args.scope, scope_reason=args.scope_reason,
                                  max_body_images=args.max_body_images, skip_sections=skips)
            if args.output:
                args.output.parent.mkdir(parents=True, exist_ok=True)
                with args.output.open("x", encoding="utf-8") as handle:
                    json.dump(result, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result.get("ok", True) and not result.get("deferred_sections") else 1
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(2, f"article coverage: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
