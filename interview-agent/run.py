"""
交互式面试 Agent 启动脚本
运行: python run.py
"""
import uuid
from agent import build_agent


def main():
    print("=" * 60)
    print("  🎯 程序员面试模拟 Agent")
    print("  输入你的简历信息开始面试，输入 'quit' 或 'exit' 退出")
    print("=" * 60)
    print()

    agent = build_agent()

    # 每次启动生成唯一 session，隔离不同面试会话
    session_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": session_id}}

    print("📝 请输入你的简历信息（工作年限、技术栈、项目经历等）：")
    print("-" * 60)

    while True:
        try:
            user_input = input("\n🧑 候选人: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n面试结束，再见！")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "q"):
            print("\n面试结束，再见！")
            break

        # 调用 Agent
        try:
            result = agent.invoke(
                {"messages": [("user", user_input)]},
                config=config,
            )
            # 提取最后一条 AI 回复
            ai_messages = [
                msg for msg in result["messages"]
                if hasattr(msg, "type") and msg.type == "ai"
                and msg.content
            ]
            if ai_messages:
                response = ai_messages[-1].content
                if isinstance(response, list):
                    response = " ".join(
                        item.get("text", "") if isinstance(item, dict) else str(item)
                        for item in response
                    )
                print(f"\n🎤 面试官: {response}")
            else:
                print("\n🎤 面试官: (未获取到回复)")

        except Exception as e:
            print(f"\n❌ 出错了: {e}")
            print("请检查 config.json 中的 API 配置是否正确。")
            break


if __name__ == "__main__":
    main()
