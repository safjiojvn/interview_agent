"""
评估 Agent 模块
负责对面试回答进行多维度评估，生成评分和改进建议
"""
from __future__ import annotations

import json
import os
from typing import Any

from agno.agent import Agent
from agno.models.deepseek import DeepSeek
from dotenv import load_dotenv

from app.core.agent import _format_resume_for_prompt

# 评估 Agent 单例
_evaluator_agent: Agent | None = None


def _init_evaluator_agent() -> Agent | None:
    """初始化评估 Agent。"""
    global _evaluator_agent
    if _evaluator_agent is not None:
        return _evaluator_agent
    
    load_dotenv()
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        return None
    
    try:
        model = DeepSeek(id="deepseek-chat", api_key=api_key)
        _evaluator_agent = Agent(
            name="Evaluator",
            model=model,
            instructions="你是一位专业的面试评估专家，擅长从技术、表达、逻辑、沟通等多个维度评估候选人的回答，并给出具体的改进建议。",
        )
        return _evaluator_agent
    except Exception:
        return None


def get_evaluator_agent() -> Agent | None:
    """返回已初始化的评估 Agent。"""
    return _init_evaluator_agent()


def evaluate_single_answer(
    question: str,
    answer: str,
    *,
    jd: str | None = None,
    resume: str | dict[str, Any] | None = None,
    emotion_analysis: str | None = None,
    question_number: int = 1,
) -> dict[str, Any]:
    """
    评估单个问题的回答。
    
    Args:
        question: 面试问题
        answer: 用户回答
        jd: 岗位描述（可选）
        resume: 简历（可选）
        emotion_analysis: 情感分析结果字符串（可选）
        question_number: 问题序号
        
    Returns:
        评估结果字典，包含：
        - overall_score: 总体评分（0-100）
        - technical_score: 技术维度评分（0-100）
        - expression_score: 表达维度评分（0-100）
        - logic_score: 逻辑维度评分（0-100）
        - communication_score: 沟通维度评分（0-100）
        - improvement_suggestions: AI改进建议（字符串）
    """
    agent = get_evaluator_agent()
    if agent is None:
        raise RuntimeError(
            "评估 Agent 未初始化，无法进行评估。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )
    
    # 构建上下文
    context_parts = [
        f"【问题{question_number}】",
        question,
        "\n【候选人回答】",
        answer,
    ]
    
    if jd:
        context_parts.extend(["\n【岗位描述】", jd])
    
    if resume:
        resume_text = _format_resume_for_prompt(resume)
        context_parts.extend(["\n【候选人简历】", resume_text])
    
    if emotion_analysis:
        context_parts.extend(["\n【情感分析结果】", emotion_analysis])
    
    context = "\n".join(context_parts)
    
    prompt = f"""请作为专业的面试评估专家，对以下面试回答进行多维度评估。

{context}

请从以下维度进行评估，并返回 JSON 格式的结果：

1. **总体评分** (overall_score): 0-100 分，综合所有维度的整体表现
2. **技术维度** (technical_score): 0-100 分，评估技术深度、准确性、项目经验等
3. **表达维度** (expression_score): 0-100 分，评估语言表达清晰度、条理性、流畅度等
4. **逻辑维度** (logic_score): 0-100 分，评估思维逻辑、问题分析能力、解决方案的合理性等
5. **沟通维度** (communication_score): 0-100 分，评估沟通能力、理解能力、互动效果等
6. **改进建议** (improvement_suggestions): 具体的、可操作的改进建议（中文，200-300字）

评分标准：
- 90-100: 优秀，表现突出
- 80-89: 良好，基本满足要求
- 70-79: 中等，有改进空间
- 60-69: 及格，需要加强
- 0-59: 不及格，需要大幅提升

请严格按照以下 JSON 格式输出，不要添加任何其他文字：
{{
    "overall_score": 85,
    "technical_score": 88,
    "expression_score": 82,
    "logic_score": 87,
    "communication_score": 83,
    "improvement_suggestions": "具体的改进建议..."
}}"""
    
    try:
        response = agent.run(prompt)
        json_str = (response.content or "").strip()
        
        # 清理 JSON 字符串（可能包含 markdown 代码块）
        if json_str.startswith("```json"):
            json_str = json_str[7:]
        if json_str.startswith("```"):
            json_str = json_str[3:]
        if json_str.endswith("```"):
            json_str = json_str[:-3]
        json_str = json_str.strip()
        
        result = json.loads(json_str)
        
        # 验证和规范化评分（确保在 0-100 范围内）
        for key in ["overall_score", "technical_score", "expression_score", "logic_score", "communication_score"]:
            if key in result:
                score = float(result[key])
                result[key] = max(0, min(100, round(score, 1)))
        
        return result
    except json.JSONDecodeError as e:
        raise RuntimeError(f"评估结果 JSON 解析失败: {str(e)}") from e
    except Exception as e:
        raise RuntimeError(f"评估失败: {str(e)}") from e


def generate_comprehensive_report(
    session_id: str,
    jd: str,
    resume: str | dict[str, Any],
    qa_evaluations: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    生成综合评估报告。
    
    Args:
        session_id: 会话 ID
        jd: 岗位描述
        resume: 简历
        qa_evaluations: 所有问答的评估结果列表
        
    Returns:
        综合评估报告字典，包含：
        - overall_score: 最终总分（所有问题的平均分）
        - overall_assessment: 总体评估（字符串）
        - overall_suggestions: 总体建议（字符串）
        - question_evaluations: 每道题的详细评估
    """
    if not qa_evaluations:
        raise ValueError("没有评估数据，无法生成综合报告")
    
    # 计算平均分
    total_scores = {
        "overall": [],
        "technical": [],
        "expression": [],
        "logic": [],
        "communication": [],
    }
    
    for eval_result in qa_evaluations:
        if "overall_score" in eval_result:
            total_scores["overall"].append(eval_result["overall_score"])
        if "technical_score" in eval_result:
            total_scores["technical"].append(eval_result["technical_score"])
        if "expression_score" in eval_result:
            total_scores["expression"].append(eval_result["expression_score"])
        if "logic_score" in eval_result:
            total_scores["logic"].append(eval_result["logic_score"])
        if "communication_score" in eval_result:
            total_scores["communication"].append(eval_result["communication_score"])
    
    # 计算各维度平均分
    avg_scores = {
        "overall_score": round(sum(total_scores["overall"]) / len(total_scores["overall"]), 1) if total_scores["overall"] else 0,
        "technical_score": round(sum(total_scores["technical"]) / len(total_scores["technical"]), 1) if total_scores["technical"] else 0,
        "expression_score": round(sum(total_scores["expression"]) / len(total_scores["expression"]), 1) if total_scores["expression"] else 0,
        "logic_score": round(sum(total_scores["logic"]) / len(total_scores["logic"]), 1) if total_scores["logic"] else 0,
        "communication_score": round(sum(total_scores["communication"]) / len(total_scores["communication"]), 1) if total_scores["communication"] else 0,
    }
    
    # 使用 Agent 生成总体评估和建议
    agent = get_evaluator_agent()
    if agent is None:
        # 如果 Agent 不可用，返回基础报告
        return {
            "overall_score": avg_scores["overall_score"],
            "overall_assessment": "评估 Agent 不可用，无法生成详细评估。",
            "overall_suggestions": "请确保 DEEPSEEK_API_KEY 已配置。",
            "question_evaluations": qa_evaluations,
            **avg_scores,
        }
    
    # 格式化简历
    resume_text = _format_resume_for_prompt(resume)
    
    # 构建评估摘要
    eval_summary = []
    for i, eval_result in enumerate(qa_evaluations, 1):
        eval_summary.append(
            f"问题{i}：总体评分 {eval_result.get('overall_score', 0)}分，"
            f"技术 {eval_result.get('technical_score', 0)}分，"
            f"表达 {eval_result.get('expression_score', 0)}分，"
            f"逻辑 {eval_result.get('logic_score', 0)}分，"
            f"沟通 {eval_result.get('communication_score', 0)}分"
        )
    
    prompt = f"""请作为专业的面试评估专家，基于以下信息生成综合评估报告。

【岗位描述】
{jd}

【候选人简历】
{resume_text}

【各问题评估结果】
{chr(10).join(eval_summary)}

【各维度平均分】
- 总体评分: {avg_scores['overall_score']}分
- 技术维度: {avg_scores['technical_score']}分
- 表达维度: {avg_scores['expression_score']}分
- 逻辑维度: {avg_scores['logic_score']}分
- 沟通维度: {avg_scores['communication_score']}分

请生成：
1. **总体评估** (overall_assessment): 对候选人整体表现的综合评价（200-300字）
2. **总体建议** (overall_suggestions): 针对候选人的整体改进建议（200-300字）

请严格按照以下 JSON 格式输出：
{{
    "overall_assessment": "总体评估内容...",
    "overall_suggestions": "总体建议内容..."
}}"""
    
    try:
        response = agent.run(prompt)
        json_str = (response.content or "").strip()
        
        # 清理 JSON 字符串
        if json_str.startswith("```json"):
            json_str = json_str[7:]
        if json_str.startswith("```"):
            json_str = json_str[3:]
        if json_str.endswith("```"):
            json_str = json_str[:-3]
        json_str = json_str.strip()
        
        agent_result = json.loads(json_str)
        
        return {
            "overall_score": avg_scores["overall_score"],
            "overall_assessment": agent_result.get("overall_assessment", ""),
            "overall_suggestions": agent_result.get("overall_suggestions", ""),
            "question_evaluations": qa_evaluations,
            **avg_scores,
        }
    except Exception as e:
        # 如果生成失败，返回基础报告
        return {
            "overall_score": avg_scores["overall_score"],
            "overall_assessment": f"基于评分数据的综合评估（Agent 生成失败: {str(e)}）",
            "overall_suggestions": "建议查看各问题的详细评估和改进建议。",
            "question_evaluations": qa_evaluations,
            **avg_scores,
        }
