from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ip_pic.compiler import compile_request  # noqa: E402
from ip_pic.publish import compose_publish_layout  # noqa: E402


def cover_brief(mode: str = "direct-integrated") -> dict:
    brief = json.loads((ROOT / "examples/article-two-step-brief.json").read_text(encoding="utf-8"))
    brief["content"].update(
        headline="信息很多，判断很少",
        subheadline="学习向导",
        summary="把信息变成判断",
        brand="IP 配图",
    )
    brief["delivery_mode"] = mode
    brief["selection_receipt"].update(
        status="confirmed",
        source="user-explicit",
        delivery_mode=mode,
        canvas="1536x656",
        style_variant_id="expressive-handdrawn",
    )
    brief["composition"] = {}
    if mode == "two-step-publish":
        brief["selection_receipt"]["publish_extension_id"] = "editorial-ink-v2"
        brief["composition"].update(
            publish_preset="portrait_3_4", publish_extension="editorial-ink-v2"
        )
    return brief


def compile_cover(brief: dict, tmp_path: Path) -> dict:
    return compile_request(
        ROOT,
        brief,
        template_id="custom-ip-wechat-cover-v1",
        output_dir=tmp_path / "compiled",
        write=False,
    )


def test_cover_compiles_confirmed_recommendation_without_body_instructions(
    tmp_path: Path,
) -> None:
    brief = cover_brief()
    brief["selection_receipt"].update(
        source="user-accepted-recommendation", style_variant_id="minimal-lineart"
    )
    result = compile_cover(brief, tmp_path)
    assert result["manifest"]["size"] == "1536x656"
    assert result["manifest"]["delivery"]["operation_count"] == 1
    assert "文章配套 IP 封面" in result["prompt"]
    assert "图文融合的 IP 正文配图" not in result["prompt"]
    assert "这是一次生成的正文配图" not in result["prompt"]


def test_two_step_cover_composes_wide_final_preserving_raw_and_style(
    tmp_path: Path,
) -> None:
    brief = cover_brief("two-step-publish")
    result = compile_cover(brief, tmp_path)
    manifest = result["manifest"]
    assert manifest["size"] == "1536x656"
    assert manifest["delivery"]["raw_publishable"] is False
    assert "不要生成任何文字" in result["prompt"]
    layout = manifest["publish_layout"]
    assert (layout["preset"], layout["width"], layout["height"]) == ("custom", 1536, 656)
    assert layout["extension_id"] == "editorial-ink-v2"
    assert layout["extension"]["colors"]["accent"] == "#F06449"
    raw, final = Path(layout["source_image"]), Path(layout["output_image"])
    raw.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1536, 656), "#F2EEE6").save(raw)
    before = raw.read_bytes()
    layout_path = tmp_path / "cover-layout.json"
    layout_path.write_text(json.dumps(layout, ensure_ascii=False), encoding="utf-8")
    compose_publish_layout(manifest_path=layout_path)
    with Image.open(final) as rendered:
        assert rendered.size == (1536, 656)
    assert raw.read_bytes() == before
    assert final != raw
