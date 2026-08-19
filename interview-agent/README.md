# Programmer Interview Agent

基于 LangChain、DeepSeek V4 Flash 和本地知识库的中文程序员模拟面试 CLI。程序显式维护面试阶段、题目去重、逐题评分证据和最终报告，并使用 SQLite 保存会话。

## 安装

要求 Python 3.11～3.14，以及可用的 DeepSeek API Key。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
```

API Key 只从环境变量读取，不要写入 `config.json`。当前使用官方 `deepseek-v4-flash` OpenAI 兼容接口，并关闭思考模式以保持多轮工具调用兼容性。

项目使用无 Key 的 `ddgs` 查询热门面试资料，并使用 SQLite FTS5 检索 `knowledge/` 下的 Markdown/TXT 技术文档。模型根据检索片段动态生成问题；联网和知识库都无结果时，才使用预定义题库兜底。

默认优先联网。若要优先使用本地知识库，修改 `config.json`：

```json
{
  "interview": {
    "knowledge_priority": "local"
  }
}
```

把资料放入 `knowledge/` 后重新启动即可，内容变化会自动同步到 `var/knowledge.db`。也可通过 `KNOWLEDGE_DIR` 和 `KNOWLEDGE_DB_PATH` 修改位置。完整设计见 [本地知识库设计](docs/local-knowledge-base.md)。

## 运行

安装后推荐直接使用：

```bash
interview-agent
```

也可以使用模块或兼容入口：

```bash
python3 -m interview_agent
python3 run.py
```

交互命令：

- `结束面试` 或 `/report`：根据已有评分证据生成报告
- `跳过` 或 `/skip`：跳过当前问题
- `quit`：保存当前进度并退出

查看和恢复历史会话：

```bash
interview-agent --list
interview-agent --resume <SESSION_ID>
```

新数据库默认位于 `var/interviews.db`。如果项目根目录已经存在旧版 `interviews.db`，程序会优先继续使用它，避免历史数据丢失。也可以通过 `INTERVIEW_DB_PATH` 指定位置。

## 目录结构

```text
src/interview_agent/
├── cli/             # 命令行输入输出
├── domain/          # 会话、评分和报告业务规则
├── llm/             # DeepSeek 客户端、面试官、评估器和工具
├── integrations/    # DDGS 等第三方服务集成
├── knowledge_base.py # SQLite FTS5 知识索引与检索
├── persistence/     # SQLite 仓储
├── question_bank/   # 题库仓储、查询与 JSON 数据
├── services/        # 面试用例编排
├── config.py        # 配置加载与校验
└── __main__.py      # python -m interview_agent 入口
```

项目根目录的 `knowledge/` 保存 Markdown/TXT 技术资料；`question_bank/` 仅作为最终兜底。

题库参考要点只存在于当前模型调用中；持久化对话不保存 Tool 消息。模型评分仅适合作为辅助证据，不应直接作为招聘决定。

## 验证

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q src run.py
```
