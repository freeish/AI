# 本地知识库设计

## 目标

- 使用本地 Markdown/TXT 技术资料动态生成面试题，不再依赖预定义问题。
- 支持 `web` 和 `local` 两种检索优先级。
- 联网与知识库均不可用时，继续使用现有 JSON 题库兜底。
- 不引入向量数据库、Embedding 服务或额外 API Key。

## 数据流

```text
knowledge/**/*.md|txt
        ↓ 自动切分与同步
SQLite FTS5（var/knowledge.db）
        ↓ search_local_knowledge
DeepSeek 根据检索片段生成一道问题
```

知识库 Tool 只返回原文片段和来源，不预先保存问题或参考答案。模型需要基于至少一个检索片段生成问题，并且不得向候选人展示片段原文或内部 Tool 数据。

## 路由规则

`config.json` 中的 `interview.knowledge_priority` 决定顺序：

| 配置 | 调用顺序 |
| --- | --- |
| `web` | 联网搜索 → 本地知识库 → JSON 题库 |
| `local` | 本地知识库 → 联网搜索 → JSON 题库 |

前一个来源成功后，不再调用后续来源；报错或无结果才允许回退。Tool 在代码层校验顺序，避免只依赖提示词。

## 索引与检索

- 启动时扫描 `knowledge/` 下的 `.md` 和 `.txt` 文件。
- 按段落切分，单片段最多约 1200 字符。
- 使用 Python `sqlite3` 自带的 FTS5 `trigram` tokenizer，兼顾中文和技术关键字。
- 文件内容签名没有变化时跳过重建；更新文档后下次启动自动同步。
- 默认最多返回 5 个片段，结果包含 `source`、`title`、`content`。

## 边界

第一版不支持 PDF/Word、向量语义检索、远程知识库和管理界面。关键词检索对同义词不敏感；只有在实际文档规模或召回率证明 FTS5 不够用时，再引入 Embedding 和向量数据库。
