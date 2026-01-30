"""
面试会话管理模块
管理面试会话状态、历史问答记录，支持交互式面试流程
"""
from __future__ import annotations

import uuid #生成唯一会话ID
from dataclasses import dataclass, field #数据类装饰器，简化类定义
from datetime import datetime
from typing import Any

from app.core.agent import _format_resume_for_prompt, get_interview_agent

@dataclass  #自动生成__init__、__repr__等方法
class QAPair:
    """问答对"""
    question: str
    answer: str | None = None
    timestamp: datetime = field(default_factory=datetime.now)
    evaluation: dict[str, Any] | None = None  # 评估结果
    emotion_analysis: str | None = None  # 情感分析结果（字符串）


@dataclass
class InterviewSession:
    """面试会话"""
    session_id: str
    jd: str
    resume: str | dict[str, Any]
    qa_history: list[QAPair] = field(default_factory=list) #问答历史，默认空列表
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def add_qa(self, question: str, answer: str | None = None, emotion_analysis: str | None = None):
        """添加问答对"""
        qa = QAPair(question=question, answer=answer, emotion_analysis=emotion_analysis)
        self.qa_history.append(qa)
        self.updated_at = datetime.now()
    
    def update_qa_evaluation(self, index: int, evaluation: dict[str, Any]):
        """更新指定问答对的评估结果"""
        if 0 <= index < len(self.qa_history):
            self.qa_history[index].evaluation = evaluation
            self.updated_at = datetime.now()
    
	#检查历史是否为空
    def get_last_question(self) -> str | None:
        """获取最后一个问题"""
        if self.qa_history:
            return self.qa_history[-1].question
        return None
    
    def get_last_answer(self) -> str | None:
        """获取最后一个回答"""
        if self.qa_history:
            return self.qa_history[-1].answer
        return None


# 内存存储（生产环境建议使用 Redis 或数据库）
_sessions: dict[str, InterviewSession] = {}


def create_interview_session(
    jd: str,
    resume: str | dict[str, Any],
    initial_question: str | None = None,
) -> str:
    """
    创建新的面试会话
    
    Args:
        jd: 岗位描述
        resume: 简历内容
        initial_question: 初始问题（如果已生成）
        
    Returns:
        会话 ID
    """
    session_id = str(uuid.uuid4())
    session = InterviewSession(
        session_id=session_id,
        jd=jd,
        resume=resume,
    )
    
    # 如果有初始问题，添加到历史
    if initial_question:
        session.add_qa(initial_question)
    
    _sessions[session_id] = session
    return session_id


def get_session(session_id: str) -> InterviewSession | None:
    """获取会话"""
    return _sessions.get(session_id)


def update_session_answer(session_id: str, answer: str, emotion_analysis: str | None = None) -> bool:
    """
    更新会话中最后一个问题的回答
    
    Args:
        session_id: 会话 ID
        answer: 用户回答
        emotion_analysis: 情感分析结果（可选）
        
    Returns:
        是否更新成功
    """
    session = _sessions.get(session_id)
    if not session or not session.qa_history:
        return False
    
    # 更新最后一个问答对的回答和情感分析
    session.qa_history[-1].answer = answer
    if emotion_analysis:
        session.qa_history[-1].emotion_analysis = emotion_analysis
    session.updated_at = datetime.now()
    return True


def generate_next_question(
    session_id: str,
    user_answer: str,
    emotion_label: str | None = None,
    emotion_confidence: float | None = None,
    emotion_analysis: str | None = None,
) -> str:
    """
    根据用户回答生成下一个问题
    
    Args:
        session_id: 会话 ID
        user_answer: 用户对上一个问题的回答
        emotion_label: 情感标签（可选，兼容旧接口）
        emotion_confidence: 情感置信度（可选，兼容旧接口）
        emotion_analysis: 情感分析结果字符串（可选，新接口）
        
    Returns:
        下一个问题
    """
    session = get_session(session_id)
    if not session:
        raise ValueError(f"会话不存在: {session_id}")
    
    # 更新最后一个问题的回答和情感分析
    update_session_answer(session_id, user_answer, emotion_analysis)
    
    agent = get_interview_agent()
    if agent is None:
        raise RuntimeError(
            "Agent 未初始化，无法生成问题。请配置 DEEPSEEK_API_KEY 并确保 Agno 可正常加载。"
        )
    
    # 格式化简历
    resume_text = _format_resume_for_prompt(session.resume)
    
    # 构建历史对话上下文
    history_context = []
    for i, qa in enumerate(session.qa_history, 1):
        history_context.append(f"问题{i}：{qa.question}")
        if qa.answer:
            history_context.append(f"回答{i}：{qa.answer}")
    
    history_text = "\n".join(history_context) if history_context else "（这是第一个问题）"
    
    # 构建提示词
    emotion_info = ""
    if emotion_label is not None or emotion_confidence is not None:
        emo = f"情感标签: {emotion_label or '未提供'}"
        if emotion_confidence is not None:
            emo += f", 置信度: {emotion_confidence:.2f}"
        emotion_info = f"\n【情感识别结果】{emo}"
    
    prompt = f"""你是一位专业的互联网技术面试官，正在进行一场技术面试。

【岗位描述】
{session.jd}

【候选人简历】
{resume_text}

【面试历史对话】
{history_text}
{emotion_info}

请根据以上信息，特别是候选人刚才的回答，生成下一个问题。

要求：
1. 问题应该与岗位要求和候选人背景相关
2. 可以基于候选人刚才的回答进行深入追问
3. 可以考察候选人的技术深度、项目经验、解决问题的能力等
4. 问题应该循序渐进，由浅入深
5. 只输出这一道问题，不要其他说明

请生成下一个问题："""
    
    response = agent.run(prompt)
    next_question = (response.content or "").strip() if response.content else ""
    
    # 将新问题添加到会话历史
    session.add_qa(next_question)
    
    return next_question


def get_session_summary(session_id: str) -> dict[str, Any]:
    """
    获取会话摘要信息
    
    Returns:
        会话摘要字典
    """
    session = get_session(session_id)
    if not session:
        return {}
    
    return {
        "session_id": session.session_id,
        "jd": session.jd,
        "question_count": len(session.qa_history),
        "created_at": session.created_at.isoformat(),
        "updated_at": session.updated_at.isoformat(),
        "qa_history": [
            {
        "question": qa.question,
        "answer": qa.answer,
        "timestamp": qa.timestamp.isoformat(),
        "evaluation": qa.evaluation,
        "emotion_analysis": qa.emotion_analysis,
    }
    for qa in session.qa_history
],
    }
