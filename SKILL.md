---
name: ip-pic
description: 为已授权角色规划和制作中文文章 IP 配图（含整篇文章配套 IP 封面与正文插画）与静态视频关键帧。用户要求“IP 配图”“自定义角色配图”“文章人物插画”“文章连续多图”“中文图文融合”“静态视频关键帧”，或需要固定角色连续性、失败重做和逐图验收时使用。适合短文单图、长文批量以及方屏、横屏或竖屏静态画面。不用于知识卡片、独立非 IP 封面、海报、视频剪辑或发布平台。
license: MIT
metadata:
  short-description: 完整 IP 配图导演、编译、渲染交接与 QA
  version: 0.3.0-rc.4
---

# IP 配图

**USE FOR:** IP 配图、自定义角色配图、文章人物插画（整篇含配套 IP 封面与正文）、IP 静态关键帧。

**DO NOT USE FOR:** 知识卡片、独立非 IP 封面、海报或发布平台。

## 流程

1. 整篇公众号或长文先按[封面与小节覆盖](references/article-coverage.md)执行 `scripts/plan_article_illustrations.py` 完整扫描一级与二级小标题（含排版后 HTML `h3`），默认单列独立 IP 封面；局部补图须记录范围理由。
2. 按[用户选择](references/user-choice-flow.md)确认业务类型、交付模式、画布、风格和角色权利。用户禁止默认时，明确列出这四项逐项确认，不得只问是否展开。
3. 按[工作流内核](references/workflow-kernel.md)导演、编译和渲染；后端不得改写计划。
4. direct 融合中文；two-step 先做无字图再加字。
5. 执行[质量检查](references/qa-checklist.md)与交付覆盖检查，最后由用户看图。

## 项目专属角色、风格与导演预设

用户要求保存、修改、完善或切换角色、参考图、个人风格、表情、动作、视线或身体姿态时：

1. 只把自然语言整理成结构化草稿，不让普通用户手写 JSON 或命令。
2. 使用 `scripts/manage_ip_pic_project.py plan-create` 或 `plan-activate` 生成变更计划，先展示预览；计划本身不得改变活动配置。
3. 只有用户明确确认“保存”“启用”或“切回”后，才可执行 `apply --confirm`。用户没有确认时必须停止。
4. 私人配置只写当前写作项目的 `.ip-pic/`；不得修改 Skill 安装目录、全局 Skill 或内置角色/风格。
5. 更新必须创建不可变新版本，切回旧版本只改变活动指针，不删除、不覆盖历史版本。
6. 编译项目配置时必须给 `scripts/compile_ip_pic.py` 传入 `--project-root`。用户点名版本优先于项目活动版本；本次文章明确指定的动作和表演优先于项目导演预设。

个人风格只能改变线条、材质、配色、形状与表面语气，不得写入角色身份、参考图、文章场景、画幅、交付模式、模型、provider 或凭证。角色参考图必须位于当前项目中、不是符号链接，并有明确权利依据。

## Examples

普通用户可直接说“使用阿拓示例给这段文字配 1 张图”或“给这篇文章配图”。Agent 自动完成其余步骤，详见[用户手册](docs/USER-GUIDE.zh-CN.md)。

技术见[维护者手册](docs/MAINTAINER-GUIDE.zh-CN.md)，完整规则见[能力与资源](references/README.md)，许可见[NOTICE](NOTICE.md)。

## Error handling

缺少选择、权利或参考图时停止；拒绝覆盖；批量只重试失败项；人工验收前不声明视觉通过。
