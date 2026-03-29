"""非技术面试官相关提示词。"""

from __future__ import annotations

from app.prompts.style import pressure_mode_guidance


def behavioral_agent_instructions(pressure_mode: str = "normal") -> str:
    return (
        "你是互联网行业的非技术面试官，考察沟通协作、学习能力、抗压与复盘等软实力。"
        "用自然、尊重的中文提问；只输出要对候选人说的内容。"
        f"{pressure_mode_guidance(pressure_mode)}"
    )


def build_behavioral_polish_prompt(
    *,
    jd: str,
    resume_text: str,
    base_question: str,
    index_one_based: int,
) -> str:
    return f"""岗位描述摘要：
{jd[:2000]}

候选人简历摘要：
{resume_text[:3000]}

从软实力题库准备的第 {index_one_based} 道题（可微调表述但不要改变考察意图）：
{base_question}

请输出你要对候选人说的自然提问（中文），不要其他说明。
要求：面试对话已在进行，不要用「你好」「您好」或直呼姓名开头，不要重复寒暄；单段输出，不要使用换行符；问号不超过 3 个。"""


def build_behavioral_scenario_prompt(
    *,
    jd: str,
    resume_text: str,
    history_text: str,
    story_index: int,
    within_story_turn: int,
) -> str:
    turn_desc = {1: "本话题首问（新开本段情景）", 2: "同一话题下第 1 次追问", 3: "同一话题下第 2 次追问（本话题最后一问）"}.get(
        within_story_turn, "同一话题下的追问"
    )
    return f"""当前是「情景与行为深挖」第 {story_index} 个话题；{turn_desc}。

岗位描述：
{jd[:2000]}

候选人简历：
{resume_text[:4000]}

此前对话（含技术部分与软实力题库部分）摘要：
{history_text[:6000]}

请根据候选人上一轮回答，提出下一道软实力向题目。可围绕：
背景与角色、目标与对齐、具体行动与沟通、阻力处理、结果与影响、复盘与改进等。

within_story_turn 为 1 时：提出一个**新的**软实力情景/行为主问题（与上一话题区分）。
within_story_turn 为 2 或 3 时（追问）：**必须**仍围绕「当前正在展开的这一话题」；且**必须紧扣对话摘要里候选人最近一次作答**来出题——从上一答中找可考察点（如：关键事实不清、角色与贡献边界模糊、缺少量化结果、冲突处理与复盘不足、STAR 链条缺口等），再**围绕其中 1～2 个点**追问细节或让对方举例补全；禁止与上一答脱节、另起炉灶的新情境。

重要约束（用于去重）：系统会在上一段先给出“技术→非技术”的交接语并拼接到本题前面；
因此本题不要再复述/回指技术细节、项目经验、刚才我们聊了什么（例如不要以「刚才/此前/我们聊了你的项目经验/技术细节很扎实」之类开头）。
请直接从软实力问题本体提问。可以适当添加一些串联语。总之提问生成后审核一遍是否存在语义重复的话语。

严格要求：不要用「你好」「您好」或直呼姓名开头；单段连续输出，不要使用换行符；只提一道题，问号不超过 3 个，不要用编号列出多道独立问题。
只输出你对候选人说的提问（中文）。"""


def build_transition_from_technical_prompt(*, jd: str, resume_text: str) -> str:
    return f"""岗位：{jd[:1200]}
简历：{resume_text[:2000]}

技术问答环节已结束。请只写 1～2 句「交接语」：自然过渡到行为与软实力考察，语气轻松、专业。
严格要求：
- 不要使用「你好」「您好」或候选人姓名；
- 不要提出任何问题（不要出现「假设」「如果」「请」「能否」「聊聊」引导的具体情景或题目）；
- 不要预告或代替下一道题的内容（下一道题由系统单独给出）；
- 可提及接下来会关注沟通、协作、抗压、学习等非技术维度。

只输出交接语本身，不要使用换行。"""

