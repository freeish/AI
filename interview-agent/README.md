# Programmer Interview Agent

基于 LangChain、DeepSeek V4 Flash 和本地题库的中文程序员模拟面试 CLI。程序显式维护面试阶段、题目去重、逐题评分证据和最终报告，并使用 SQLite 保存会话。

## 安装

要求 Python 3.11～3.14，以及可用的 DeepSeek API Key。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
```

API Key 只从环境变量读取，不要写入 `config.json`。当前使用官方 `deepseek-v4-flash` OpenAI 兼容接口，并关闭思考模式以保持多轮工具调用兼容性。

项目使用无 Key 的 `ddgs` 提供联网热门面试题查询。面试官在候选人要求热门题、本地题库缺少相关技术或需要当前趋势时，可以调用 `search_trending_interview_questions`。该 Tool 默认检索近一年结果，最多返回 5 个来源摘要和 URL；外部摘要不会作为权威评分答案。搜索服务不可用或被限流时，面试官会继续使用本地题库。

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
├── persistence/     # SQLite 仓储
├── question_bank/   # 题库模型、查询与 JSON 数据
├── services/        # 面试用例编排
├── tools/           # 与 LangChain 无关的外部工具实现
├── config.py        # 配置加载与校验
└── __main__.py      # python -m interview_agent 入口
```

题库参考要点只存在于当前模型调用中；持久化对话不保存 Tool 消息。模型评分仅适合作为辅助证据，不应直接作为招聘决定。

## 验证

```bash
python3 -m unittest discover -s tests -v
python3 -m compileall -q src run.py
```
