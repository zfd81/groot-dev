# 应用集成参考文档完整重写 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 把 `skills/groot-dev/references/app-integration.md` 从“接口清单”重写为覆盖应用架构设计、实现、测试、验收、运维与排错的完整应用集成指南；同步更新 `SKILL.md` 应用集成场景（要求设计文档写「Groot 集成设计」、实现后按验收清单核对）与 README 概览。

**Architecture:** 纯文档 + 打包测试：`app-integration.md` 重构为 12 节（定位/职责边界 → 架构设计与能力选型 → 配置凭证 → 接口参考 → 错误 → 会话状态并发 → 流式端到端 → 安全可观测运维 → 测试验收排错 → Agent/插件衔接 → 版本核对 → curl 示例）；测试用关键词断言防缺章。

**Tech Stack:** Markdown + Python/pytest 打包测试。

**Spec:** `docs/superpowers/specs/2026-12-30-groot-app-integration-design.md`（延续）；本计划范围是用户确认的“完整范围”。

## Global Constraints

- 不修改插件与 Agent 场景的既有能力、脚本、模板与既有 references。
- 接口事实以本机 Groot 源码（`internal/api/router.go`、`internal/api/handler/`、`internal/agent/sse.go`、`internal/api/errbody/`）为准。
- 不出现机器绝对路径、真实密钥、禁用词。
- 直接在 master 提交；TDD：先改测试看失败，再改文档看通过。

## Tasks

### Task 1: 测试关键词先行
- Modify `_tests/test_packaging.py`：更新 `EXPECTED_KEYWORDS["app-integration.md"]`（去掉 `### 3.5 curl 示例`，新增 `职责边界`、`能力选型`、`Groot 集成设计`、`配置项`、`会话、状态与并发`、`流式端到端`、`验收清单`、`排错速查`、`OpenAI SDK`、`curl 示例`）；`SKILL_MD_ROUTING_KEYWORDS` 追加 `Groot 集成设计`、`验收清单`；README `required` 追加 `Groot 集成设计`。
- Run `python3 -m pytest _tests/test_packaging.py -q` → FAIL。

### Task 2: 重写 `references/app-integration.md`
- 12 节完整指南：职责边界与架构原则、架构设计与能力选型（含选型决策表、设计文档必写的「Groot 集成设计」小节）、配置与凭证（配置项清单、多环境、密钥）、接口参考（models/chat/completions/非流式/流式/会话对话/多模态插件/OpenAI SDK 兼容）、错误格式与映射、会话状态与并发设计（session_id 生命周期、应用数据模型、409 并发、数据隐私）、流式端到端设计、安全可观测性与运维、测试验收与排错（测试策略、验收清单、排错速查表）、与 Agent/插件衔接、版本核对、curl 示例。
- Run 打包测试 → PASS。

### Task 3: 更新 `SKILL.md` 与 `README.md`
- `SKILL.md` 应用集成场景：设计阶段必须在设计文档写「Groot 集成设计」一节；实现完成后按 `app-integration.md` 的验收清单逐项核对；不改变插件/Agent 场景。
- `README.md` 应用集成概览同步补充设计与验收要点。
- Run `python3 -m pytest _tests -q` → 全绿；提交；独立评审。
