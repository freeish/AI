# Programmer Interview Agent

基于 LangChain/LangGraph 和本地题库的中文程序员模拟面试 CLI。程序显式维护面试阶段、题目去重、逐题评分证据和最终报告，并使用 SQLite 保存会话。

## 安装与配置

要求 Python 3.11～3.14，以及可用的 DeepSeek API Key。

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
export DEEPSEEK_API_KEY="你的 DeepSeek API Key"
python3 run.py
```

API Key 只从环境变量读取，不要写入 `config.json`。当前使用官方 `deepseek-v4-flash` OpenAI 兼容接口，并关闭思考模式以保持多轮工具调用兼容性。模型、接口地址、超时、输出上限和最大答题数可以在 `config.json` 中调整。会话默认保存在被 Git 忽略的 `interviews.db`；可通过 `INTERVIEW_DB_PATH` 改变位置。

## 交互命令

- `结束面试` 或 `/report`：根据已有评分证据生成报告
- `跳过` 或 `/skip`：跳过当前问题
- `quit`：保存当前进度并退出

每次启动都会打印会话 ID。查看和恢复历史会话：

```bash
python3 run.py --list
python3 run.py --resume <SESSION_ID>
```

## 代码结构

- `agent.py`：面试 Agent、单题题库工具、独立回答评估
- `config_loader.py`：环境变量与配置校验
- `question_bank.py`：题库模型、启动校验和查询排序
- `interview_store.py`：显式面试状态、SQLite 和证据化报告
- `run.py`：命令处理、流式输出和错误分类
- `question_bank.json`：本地面试题库

题库参考要点只存在于当前模型调用中；持久化对话不保存 Tool 消息。模型评分仅适合作为辅助证据，不应直接作为招聘决定。

## 验证

测试不访问模型服务：

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile *.py
```
