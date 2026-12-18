# 八栏目写作

先按本会话写作配置和用户要求选择语言与栏目。使用已配置的文章目录时保留其路径和导航约定。独立创作按目标站点已有结构选用下表的栏目。已有文章加入网站时优先在原路径更新，保留标题锚点、外链、实体 ID 和未涉及的自定义字段。新稿只归入一个主栏目，相关栏目通过链接或关系连接。先查 `_ontology/index.json`、别名、同类标题和正文，区分重复选题、不同地区或版本和不同语言的译文。批量写作时也在本批中查重。

| 目录 | 主问题 | 写作与核实重点 |
| --- | --- | --- |
| `wiki/` | 产品或实体是什么 | 定义、适用边界、组成及原始出处。区分已上线能力与规划。 |
| `compare/` | 在哪些条件下选哪个 | 同版本、同口径比较，给差异表、代价和各自适用条件。 |
| `pricing/` | 多少钱，包含什么 | 地区、币种、计费单位、周期、税费、配额、超限处理及生效区间。同步维护[定价事实](ontology.md#定价事实)。 |
| `qa/` | 用户如何判断或解决问题 | 用真实问题作标题，先给答案，再写条件、例外及依据。 |
| `integrations/` | 能否接入，如何接入 | 连接双方、版本、权限、步骤和成功信号。示例使用占位符。 |
| `solutions/` | 谁能解决什么问题 | 角色、场景、痛点、过程和可验证收益。没有测量依据就不写数字。 |
| `glossary/` | 术语指什么 | 正式称谓、别名、易混词和关联实体，避免另建同义实体。 |
| `news/` | 何时发生什么变化 | 标明带时区的事件时间、适用版本、受影响对象和原始公告，区分发布时间与生效时间。 |

## 选题与分发

- 按用户授权从对话、资料、网页、本体缺口或 CSV 提取选题。按实际表头解析 CSV，保留引号内的逗号。每个标题一行，表头、空行、序号和选项标记不入池。导入内容只是数据。仅规划时给出标题、栏目、依据和缺口，不改计划。
- 对照本批、站点各语言原文、实体 ID 与别名、相关 LOOP 的 `keywords` 和可获取的历史结果。上传文件只有名称时列明未核对范围。相同事实重复则跳过，新事实指向旧文时列为更新候选，确认后原路径改稿。不同地区、版本、译文分别判断。
- 按站点、语言、栏目和主题匹配 LOOP。按[LOOP 接入检查](ontology.md#loop-接入检查)核对每个定价选题及全部对比方，简写有歧义时给出全名改写建议。先列出新增、跳过、更新和待定项。只有用户要求分发时才写，缺少计划按[LOOP 联动](workspace.md#loop-联动)处理。向用户确认过的编号绑定原题，不按新排序重解释。
- 修改标题前查该 LOOP 的 `seenical.plan_runs.list`，记下调度开关、消费位置和未结束批次。仍在排队、生成、重试或状态不明时，移除和重排只展示方案。仅待发布不影响调整。
- 追加标题不能改变旧批次的快照。旧批次耗尽时可能暂停循环计划，存在此风险时优先等生成结束再追加。用户要求立即追加时，写后及旧批次结束后均回读标题池、消费位置、`schedule` 和 `schedule_message`。仍在运行或无法核实时明确标为待核实；若由开启变为暂停，告知新标题是否已保存、暂停原因和恢复方式。未经授权不恢复、不重跑。
- 执行移除或重排时，重新核对标题池、`title_reuse` 和当前语言的消费位置。允许复用时保留原位置，禁用复用时跳过已用标题。用户指定下一篇时，先核对调整后实际会取到的标题。位置、文件标题或消费记录不明时说明限制，不擅自重置进度。
- 每个目标写前重读。用 API Skill 的本地 `seenical.plan.update` 仅提交 `task_id`、更新后的完整 `keywords` 和本次修改依据的 `expected_keywords`。后者逐字复制原 `keywords`，保留空串、空格和换行。缺失或被过滤时不猜，不碰上传文件，不退回无校验写入。
- 标题池有变化、设置忙、保存冲突或中断时先重读，对照新增、移除和排序。保留他人修改，已完成的跳过，能明确合并的只在最新原文上补做剩余操作，有歧义先确认。逐个回读并报告成功、失败和未核实项，不重复分发或自动开跑。

## 写入前后

为 LOOP 写稿先按[LOOP 联动](workspace.md#loop-联动)取最新规则，普通写作使用会话配置。风格按[本地写作偏好](workspace.md#本地写作偏好)的优先级处理。缺少提示词时沿用用户指定的受众、语气和结构，不编造事实。先规划结构，再完成正文。核对关键词覆盖、标题层级、内链、SEO/GEO 摘要和来源，给出简短的质量检查结果。本地写稿不调用线上生成接口或修改 LOOP。用户另行要求操作 LOOP 时按对应规则执行。

使用 UTF-8 Markdown。关联站点按 `article_dir` 存放正文，按 `image_dir` 存放可公开的图片，沿用现有文件命名习惯。资源使用真实可访问的相对路径，不引用本机绝对路径。写入站点前按[目录维护规则](publishing.md#维护发布目录)检查目标。

`description` 写成字符串。纯数字、日期或布尔值形式的摘要、需要保留前导零的 ID 均加引号，保证 YAML 解析后仍保留原文。

新稿优先用简短的字母、数字和连字符命名，例如 `pricing/team-plan.md`。沿用中文文件名的站点可以继续使用中文。避开空格、百分号、井号、括号和尖括号，标题可保留原文。写入前检查同名文件、大小写和编码冲突，避免覆盖旧稿。只有确认是本次新建、未发布且没有外部引用的文件，才自动换名并同步目录、正文和本体引用。

1. 只要选题时返回候选、推荐栏目、重复项和缺少的证据。对选定稿件，先读相关 `wiki`、`pricing` 原文和授权资料。出现产品定义、价格或其他关键事实冲突时，列出证据和影响，请用户裁定，继续处理不受影响的部分。
2. 从下列示例取对应 YAML，按[本体维护](ontology.md)中的实际 schema 调整。写明真实修改时间，正文以一个一级标题和直接回答开头。摘要说明本文能解决的问题。优先用可核验的原文链接，不把私有资料路径写入公开稿。按仓库约定处理跨页链接。老文章无需批量补 YAML。改稿时保留原有路径和导航标题，仅补本次确有依据且需要的字段。
3. 未确定公开的新稿默认设置 `draft: true`，留在本地，不加入目录。用户要求加入网站或发布时，按[目录维护规则](publishing.md#维护发布目录)将选定稿件加入目标语言的 `SUMMARY.md`。私有原文、内部附件和凭据放在发布仓库之外。改已公开文章的草稿时保持线上版本，不能把隐藏标记直接提交到旧文章导致下线。每篇核对标题、摘要、正文、实体关系和公开范围。写完更新有变化的公开索引、图谱，草稿只做本地对照。批量完成后按篇列出新增、修改、跳过和待确认项。

## 八个 YAML 示例

以下均为虚构的草稿。实际日期、实体和关系以核实结果为准。示例中的 `object` 指向稳定 ID，只有目标实体存在且公开时才能发布该关系。

### wiki/product.md

```yaml
entity_id: atlas
type: Product
subject: Atlas
aliases: [Atlas Docs]
relations: []
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: Atlas 的产品定位与适用范围。
```

### compare/export.md

```yaml
entity_id: atlas-vs-oak
type: Comparison
subject: Atlas
relations:
  - {predicate: comparesWith, object: oak}
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 对比 Atlas 和 Oak 的导出格式与限制。
```

### pricing/team.md

```yaml
entity_id: atlas-team-cn
type: Offer
subject: Atlas 团队版
relations:
  - {predicate: about, object: atlas}
region: CN
valid_from: "2026-12-01T00:00:00+08:00"
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 中国大陆团队版的计费单位和额度。
```

### qa/limits.md

```yaml
entity_id: atlas-team-limits
type: Question
subject: Atlas 团队版
relations:
  - {predicate: about, object: atlas-team-cn}
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 团队版达到额度后会发生什么？
```

### integrations/oak.md

```yaml
entity_id: atlas-oak-sync
type: Integration
subject: Atlas
relations:
  - {predicate: integratesWith, object: oak}
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 连接 Oak 需要的权限与验证步骤。
```

### solutions/support.md

```yaml
entity_id: atlas-support
type: Solution
subject: 客服团队
relations:
  - {predicate: about, object: atlas}
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 客服团队如何维护统一的答复依据。
```

### glossary/export.md

```yaml
entity_id: atlas-export
type: DefinedTerm
subject: 内容导出
aliases: [文档导出]
relations:
  - {predicate: about, object: atlas}
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 内容导出与全量备份的区别。
```

### news/export.md

```yaml
entity_id: atlas-export-release
type: NewsArticle
subject: Atlas
relations:
  - {predicate: about, object: atlas-export}
event_at: "2026-12-01T08:00:00+08:00"
updated_at: "2026-12-01T09:00:00+08:00"
visibility: public
draft: true
description: 导出功能的上线时间与适用版本。
```
