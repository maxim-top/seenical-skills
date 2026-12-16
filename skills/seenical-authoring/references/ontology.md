# 本体维护

## 查询和溯源

先看 `_ontology/schema.yaml` 的类型、关系、约束，再按 `index.json` 的 ID、名称、别名和语言定位原文，用 `graph.jsonld` 看入边、出边及相关主题。继续检索各语言正文、表格和链接，找出没有建边的引用。没有本体或索引过期时直接查 Markdown 和授权资料，指出差异。查询、查重、影响评估和缺口分析不写文件、不更新资料、不切换分支。

返回能回答问题的最小证据集，包括事实、地区与生效范围、对应原文章节或链接，以及冲突或缺口。不以文章修改时间推断价格生效时间。不把索引摘要或模型记忆作为定价和产品定义的唯一依据。

## 根据意图编辑

- **初始化**　检查已有三个文件、所有语言文章和获准使用的资料。区分模板示例和真实产品，提取可核实的实体、别名、关系及来源。已有定义优先，缺文件就按同一约定补齐。空站无资料时可先建空骨架、空目录和空图，说明缺少的事实，不复制下方样例。仅凭资料创建的实体可使用公开来源，先不编造站内网址。
- **新增或纠正**　先判定同名、别名和同一实体不同版本。维护稳定 ID，改名保留旧称。修改事实前列出直接定义、引用文章、译文与图谱影响，只改选定内容。比如“中国大陆团队版下月改价”要核对时区、日期、渠道、币种、周期和原价的终止条件，保留当前仍有效的价格与历史公告。没有确定值时列出待裁定项。未授权联改的页面单列提示。
- **合并或停用**　核实保留和被替代的 ID。合并别名与有来源的关系，检查反向引用并去重，保留旧 URL 和旧 ID 的可追溯映射。停用保留历史及适用截止时间，在活动查询中注明已失效。不擅自删除页面、重定向或替换未选文章。范围不足以保持一致时先列待确认的引用，暂缓有冲突的变更。
- **导入或重建**　保留旧 URL、人工定义、独立实体、历史状态、扩展字段和各语言映射。对历史文档先按路径、标题和正文匹配，再为选定文章补有依据的缺失元数据。缺少 YAML 不能作为删除旧条目的依据。按原始定义和文章重算派生内容，逐项比较新增、消失和冲突项。来源失效时标记待核，不能靠旧索引证明自身正确。相同输入重建应无差异。
- **写完或同步后**　对照实际差异检查三份文件。仅同步或只读请求只报告问题。写作和本体编辑时按授权更新关联条目及边，无规则变化就保留 schema。草稿、未公开事实和内部溯源记录留在本地。发布时必须从[选定的发布快照](publishing.md)重新核对，不能直接沿用整个工作区生成的文件。

## 无既有格式时的起点

三个文件均可能原样上网。只记录获准公开的事实与来源。下面用两篇已获准公开的示例说明映射，沿用仓库已有格式时不迁移。新站仅启用实际使用的类型和谓词。每个实体有稳定 ID，译文在同一实体下按语言列出。`subject` 可在多篇文章中重复，不据此合并 ID。关系默认从当前实体指向 `object`，既有名称式关系先按别名解析，匹配不唯一时请用户判断。

### _ontology/schema.yaml

```yaml
types: [Product, Comparison, Offer, Question, Integration, Solution, DefinedTerm, NewsArticle]
predicates: [about, comparesWith, integratesWith]
constraints:
  entity_key: entity_id
  page_key: [entity_id, language]
  relation_target: entity_id
  required: [entity_id, type, subject, relations, updated_at, visibility]
```

### _ontology/index.json

只放轻量定位信息。路径以站点项目根为基准，URL 取模板最终的公开路径。无页面的实体不填虚构路径。

```json
{
  "entities": [
    {"id":"atlas","type":"Product","name":"Atlas","aliases":["Atlas Docs"],"pages":{"zh-hans":{"source":"zh-hans/wiki/product.md","url":"/wiki/product.html"}}},
    {"id":"atlas-team-cn","type":"Offer","name":"Atlas 团队版","pages":{"zh-hans":{"source":"zh-hans/pricing/team.md","url":"/pricing/team.html"}}}
  ]
}
```

### _ontology/graph.jsonld

用同一稳定标识关联节点和关系目标。示例的 `urn:example:` 仅用于演示。新站使用站点自己的稳定命名空间，例如已核实的规范站点地址加 `/_ontology/graph.jsonld#`。没有规范域名时可使用稳定的相对片段 ID 与相对词汇表。已有节点不要随域名变化重新编号。

```json
{
  "@context":{"@vocab":"urn:example:vocab:","entity":"urn:example:entity:"},
  "@graph":[
    {"@id":"entity:atlas","@type":"Product","name":"Atlas"},
    {"@id":"entity:atlas-team-cn","@type":"Offer","name":"Atlas 团队版","about":{"@id":"entity:atlas"}}
  ]
}
```

## 检查结果

用可用的安全 YAML 解析器和 JSON 解析器读取实际文件。按 schema 对照文章、目录、实体和边，检查必填字段、重复 ID 或语言页、冲突别名、非法类型或谓词、悬空引用、旧链接和翻译遗漏。核对每条公开关系的两端及其依据均可公开，索引和图谱没有失效页面或未公开内容。私有文章不能借共享 ID 进入公开图，也要检查只出现在正文或附件中的私有信息。解析失败、事实冲突或无法证明公开范围时，保留原文件并说明阻碍。
