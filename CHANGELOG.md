# Changelog

## 0.3.0-rc.4

- Whole WeChat articles now plan one independent IP cover plus body illustrations; explicit partial requests keep their narrower scope.
- Scan all heading levels, including pink-underlined HTML h3 subsections, before selecting slots; remove the legacy eight-slot truncation.
- Preserve excluded/deferred sections with reasons and block complete delivery when a cover, selected subsection, real image, or visual approval receipt is missing.
- Add a dedicated IP article-cover template (`custom-ip-wechat-cover-v1`) and share the portable coverage policy with Image Factory. Existing character, style, backend, and project-customization contracts remain intact.
- This release freezes workflow and deterministic checks; it does not claim new image-generation or human visual acceptance evidence.

## 0.3.0-rc.3

- Added a real project-local customization runtime for reusable private
  characters, authorized references, personal render styles, and director
  presets covering expression, action, gaze, head pose, and body pose.
- Added preview-before-apply confirmation, immutable versions, active-version
  switching, rollback, tamper and revision checks, path confinement, symlink
  rejection, atomic registry writes, and redacted change receipts.
- Integrated project selections with the original director and compiler while
  preserving task-level overrides, official styles, templates, text modes, and
  provider-neutral render handoff behavior.
- Added public Agent-facing examples, a complete novice lifecycle test, and
  natural-language user-guide flows that do not require terminal or JSON work.

## 0.3.0-rc.2

- Restored the original agent-first onboarding journey: give the public address
  to the agent, generate and approve the Ato tutorial reference, illustrate one
  short passage, then illustrate a complete Obsidian article.
- Split documentation by audience. Ordinary users now work entirely through
  natural-language prompts in `USER-GUIDE.*`; the preserved command and
  extension reference is now `MAINTAINER-GUIDE.*`.
- Rebuilt the public Skill from the complete IP-only upstream behavior graph.
- Restored 13 formal structures, six render styles, the full content director,
  direct-integrated Chinese typography, deterministic two-step publishing,
  static video keyframes, reference selection, batch recovery, and per-image QA.
- Removed private identity, appearance, character assets, local paths, business
  data, and private backend internals; retained only original public tutorial
  characters and the required MIT lineage notice.
- Added provider-neutral Codex Image Tool, OpenAI Direct, host ai-router, and
  prompt-only adapters without changing the upstream director or prompt contract.
- Restored the clear GPT Image 2 rendering guide and completed OpenAI Direct
  reference-image support through the official Images Edit endpoint.
- Reduced first use to one copyable Ato example prompt; moved image-tool setup
  to an exception-only guide and expanded project-local reference/style versioning.
- Added production contracts, fail-closed credential handling, privacy release
  gates, dual-end parity tests, Skill Engineering evidence, Skill Up behavior
  cases, and Waza structural evaluations.

## 0.2.0-rc.1

- Rejected lightweight baseline retained only as comparison evidence; not a
  source for the current architecture.
