from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ip_pic import article_coverage as coverage  # noqa: E402

CLI = ROOT / "scripts" / "plan_article_illustrations.py"
ARTICLE = "# 一篇公众号文章\n\n## 方法\n主论点。\n\n### 验证判断\n独立的方法与例子。\n"


class ArticleCoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def receipts(self, plan: dict) -> dict:
        images = []
        for slot in plan["slots"]:
            path = self.root / (slot["id"] + ".png")
            Image.new("RGB", (48, 32), (20, 40, 60)).save(path)
            images.append(
                {"slot_id": slot["id"], "image_path": path.name, "visual_qa": "approved"}
            )
        return {"images": images}

    def test_whole_article_has_separate_cover_outside_body_count(self) -> None:
        plan = coverage.plan_article(ARTICLE)
        self.assertEqual(plan["slots"][0]["id"], "article-cover")
        self.assertEqual(plan["slots"][0]["template_id"], "custom-ip-wechat-cover-v1")
        self.assertEqual(plan["body_slot_count"], 2)
        self.assertEqual(len(plan["slots"]), 3)

    def test_long_article_does_not_truncate_late_h3_or_collapse_small_hierarchies(
        self,
    ) -> None:
        article = "# 标题\n" + "\n".join(f"## 章节{i}\n论点{i}。" for i in range(10))
        article += "\n### 最后的粉红下划线小标题\n必须独立解释的论点。\n"
        plan = coverage.plan_article(article)
        self.assertEqual(plan["body_slot_count"], 11)
        self.assertEqual(plan["slots"][-1]["source"]["heading_level"], 3)
        self.assertIn("最后的粉红", plan["slots"][-1]["source"]["heading"])
        self.assertEqual(coverage.plan_article(ARTICLE)["body_slot_count"], 2)

    def test_parent_image_never_satisfies_child_section(self) -> None:
        article = "# 文章\n## 父章节\n![父图](parent.png)\n### 子章节\n新的判断。"
        plan = coverage.plan_article(article)
        self.assertEqual(plan["slots"][1]["status"], "reuse-candidate")
        self.assertEqual(plan["slots"][2]["source"]["heading"], "子章节")
        self.assertEqual(plan["slots"][2]["status"], "planned")

    def test_unheaded_long_article_keeps_paragraph_anchors_without_eight_slot_cap(
        self,
    ) -> None:
        article = "\n\n".join(f"第{i}个独立判断与例子。" for i in range(10))
        plan = coverage.plan_article(article)
        self.assertEqual(plan["body_slot_count"], 10)
        self.assertEqual(plan["slots"][0]["role"], "cover")
        self.assertIn("第9个", plan["slots"][-1]["content_outline"]["headline"])
        self.assertEqual(
            coverage.plan_article("一段短文。\n\n补充说明。")["body_slot_count"], 1
        )

    def test_empty_container_does_not_create_redundant_parent_image(self) -> None:
        plan = coverage.plan_article("# 标题\n## 容器\n### 判断\n有效内容。\n### 空小节\n")
        self.assertEqual(plan["body_slot_count"], 1)
        self.assertEqual(plan["coverage"][0]["status"], "excluded")
        self.assertIn("container-heading", plan["coverage"][0]["reason"])
        self.assertEqual(plan["coverage"][-1]["reason"], "empty-heading")

    def test_html_pink_underlined_h3_is_semantic_subsection(self) -> None:
        article = '<h1>标题</h1><h2>章节</h2><p>父论点。</p><h3 style="box-shadow:inset 0 -0.5em pink"><span>粉红小标题</span></h3><p>子论点。</p>'
        plan = coverage.plan_article(article)
        self.assertEqual(plan["body_slot_count"], 2)
        self.assertEqual(plan["slots"][-1]["source"]["heading_path"], ["章节", "粉红小标题"])

    def test_frontmatter_and_code_fences_do_not_become_illustration_slots(self) -> None:
        article = "---\ntitle: 元数据标题\n---\n# 正文标题\n## 章节\n正文。\n```markdown\n### 这是代码示例\n```\n### 真小节\n实际观点。"
        plan = coverage.plan_article(article)
        self.assertEqual(plan["title"], "正文标题")
        self.assertEqual(plan["body_slot_count"], 2)
        self.assertNotIn("这是代码示例", json.dumps(plan, ensure_ascii=False))

    def test_multiline_html_heading_and_br_preserve_full_subsection_title(self) -> None:
        article = "<h1>标题</h1><h2>章节</h2><p>父论点。</p><h3>\n<span>子节一</span>\n</h3><p>子论点一。</p><h3><span>02</span><br><span>子节二</span></h3><p>子论点二。</p>"
        plan = coverage.plan_article(article)
        self.assertEqual(plan["body_slot_count"], 3)
        self.assertEqual(
            [s["source"]["heading"] for s in plan["slots"][-2:]],
            ["子节一", "02 子节二"],
        )
        self.assertTrue(all(s["source"]["heading_level"] == 3 for s in plan["slots"][-2:]))

    def test_explicit_budget_preserves_deferred_coverage_and_blocks_completion(
        self,
    ) -> None:
        plan = coverage.plan_article(ARTICLE, max_body_images=1)
        self.assertEqual(plan["status"], "needs-selection")
        self.assertEqual(len(plan["coverage"]), 3)
        result = coverage.check_delivery(ARTICLE, plan, self.receipts(plan), self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("unresolved section" in e for e in result["errors"]))

    def test_partial_scope_requires_reason_and_does_not_add_cover(self) -> None:
        with self.assertRaisesRegex(ValueError, "scope_reason"):
            coverage.plan_article(ARTICLE, scope="body-only")
        plan = coverage.plan_article("只解释一个判断。", scope="snippet", scope_reason="用户仅补这段")
        self.assertFalse(plan["cover_required"])
        self.assertEqual(len(plan["slots"]), 1)
        self.assertTrue(
            coverage.check_delivery("只解释一个判断。", plan, self.receipts(plan), self.root)[
                "ok"
            ]
        )

    def test_reviewed_omission_requires_real_section_and_reason(self) -> None:
        plan = coverage.plan_article(
            ARTICLE, skip_sections={"section-002": "纯过渡，解释由下一小节展开"}
        )
        self.assertEqual(plan["body_slot_count"], 1)
        self.assertIn("explicit-review", plan["coverage"][1]["reason"])
        self.assertEqual(plan["slots"][-1]["source"]["heading_level"], 3)
        self.assertTrue(
            coverage.check_delivery(ARTICLE, plan, self.receipts(plan), self.root)["ok"]
        )
        with self.assertRaises(ValueError):
            coverage.plan_article(ARTICLE, skip_sections={"section-999": "无此小节"})
        with self.assertRaises(ValueError):
            coverage.plan_article(ARTICLE, skip_sections={"section-002": ""})

    def test_body_only_receipts_cannot_pass_whole_article(self) -> None:
        plan = coverage.plan_article(ARTICLE)
        receipts = self.receipts(plan)
        receipts["images"] = receipts["images"][1:]
        result = coverage.check_delivery(ARTICLE, plan, receipts, self.root)
        self.assertFalse(result["ok"])
        self.assertIn("missing image receipt: article-cover", result["errors"])

    def test_removed_child_slot_or_changed_article_cannot_pass(self) -> None:
        plan = coverage.plan_article(ARTICLE)
        receipts = self.receipts(plan)
        edited = copy.deepcopy(plan)
        edited["slots"].pop()
        self.assertFalse(coverage.check_delivery(ARTICLE, edited, receipts, self.root)["ok"])
        self.assertFalse(
            coverage.check_delivery(
                ARTICLE + "\n### 新论点\n新增内容。", plan, receipts, self.root
            )["ok"]
        )

    def test_missing_corrupt_unapproved_and_reused_images_fail(self) -> None:
        plan = coverage.plan_article(ARTICLE)
        receipts = self.receipts(plan)
        self.assertTrue(
            coverage.check_delivery(ARTICLE, plan, receipts, self.root)["ok"]
        )
        receipts["images"][0]["visual_qa"] = "pending"
        receipts["images"][1]["image_path"] = receipts["images"][0]["image_path"]
        (self.root / receipts["images"][2]["image_path"]).write_text("not an image")
        result = coverage.check_delivery(ARTICLE, plan, receipts, self.root)
        self.assertFalse(result["ok"])
        self.assertTrue(any("visual QA pending" in e for e in result["errors"]))
        self.assertTrue(any("reused" in e for e in result["errors"]))
        self.assertTrue(any("unreadable image" in e for e in result["errors"]))

    def test_cli_creates_plan_and_refuses_to_overwrite_it(self) -> None:
        article = self.root / "article.md"
        article.write_text(ARTICLE, encoding="utf-8")
        output = self.root / "plan.json"
        command = [sys.executable, str(CLI), "--article", str(article), "--output", str(output)]
        first = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        before = output.read_bytes()
        second = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual(output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
