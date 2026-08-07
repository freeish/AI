"""根据评分证据生成确定性面试报告。"""

from interview_agent.domain.evaluation import Evaluation
from interview_agent.domain.interview import InterviewSession


def build_report(session: InterviewSession, evaluations: list[Evaluation]) -> str:
    if not evaluations:
        overall = 0.0
        recommendation = "信息不足"
    else:
        overall = sum(item.score for item in evaluations) / len(evaluations)
        if overall >= 4.5:
            recommendation = "强烈推荐"
        elif overall >= 3.5:
            recommendation = "推荐"
        elif overall >= 2.5:
            recommendation = "待定"
        else:
            recommendation = "不推荐"

    grouped: dict[str, list[int]] = {}
    for item in evaluations:
        grouped.setdefault(item.category, []).append(item.score)
    score_lines = [
        f"- {category}：{sum(scores) / len(scores):.1f}/5"
        for category, scores in grouped.items()
    ] or ["- 暂无有效评分"]
    strengths = [f"- {item.strength}" for item in evaluations if item.strength]
    improvements = [
        f"- {item.improvement}" for item in evaluations if item.improvement
    ]
    evidence = [
        f"- `{item.question_id}`（{item.score}/5）：{item.evidence}"
        for item in evaluations
    ]

    return "\n".join(
        [
            "# 📋 面试评价报告",
            "",
            "## 候选人概况",
            session.candidate_profile or "未提供",
            "",
            "## 各维度评分",
            *score_lines,
            "",
            "## 综合评价",
            f"- 总体评分：{overall:.1f}/5" if evaluations else "- 总体评分：信息不足",
            f"- 推荐等级：{recommendation}",
            f"- 有效回答：{len(evaluations)}/{session.max_answers}",
            "",
            "## 亮点",
            *(strengths or ["- 暂无充分证据"]),
            "",
            "## 待提升",
            *(improvements or ["- 暂无充分证据"]),
            "",
            "## 评分证据",
            *(evidence or ["- 暂无"]),
        ]
    )
