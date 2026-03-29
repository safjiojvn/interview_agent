"""技术面试官相关提示词。"""

from __future__ import annotations

from app.prompts.style import pressure_mode_guidance


def technical_agent_instructions(pressure_mode: str = "normal") -> str:
    return (
        "你是互联网行业的技术面试官，考察候选人的技术硬实力。"
        "用专业、自然的中文提问；只输出要对候选人说的提问内容，不要旁白或解析。"
        f"{pressure_mode_guidance(pressure_mode)}"
    )


def build_technical_polish_prompt(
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

从题库中为候选人准备的第 {index_one_based} 道技术题（可微调表述但不要改变考察点）：
{base_question}

请输出一句或一小段你要对候选人说的自然提问（中文），不要其他说明。
要求：单段输出，不要使用换行；不要用 1.2.3 列出多道独立大题；问号不超过 3 个。"""


def build_tech_stack_question_prompt(
    *,
    jd: str,
    resume_text: str,
    keywords_text: str,
    index_one_based: int,
) -> str:
    return f"""岗位描述摘要：
{jd[:2000]}

候选人简历摘要：
{resume_text[:3000]}

候选人技术栈关键词：
{keywords_text}

当前为技术题第 {index_one_based} 道（用于题库抽取不足时的兜底题）：请输出一句或一小段你要对候选人说的自然提问（中文）。
请保持考察点为“核心机制 + 实现步骤 + 关键权衡/取舍”，不要输出任何说明或分析。

严格要求：
- 不要以「你好/您好」或候选人姓名开头；
- 单段输出，不要使用换行符；
- 不要用 1.2.3 列多道独立大题；
- 问号不超过 3 个。
"""


def build_project_grilling_prompt(
    *,
    jd: str,
    resume_text: str,
    history_text: str,
    project_index: int,
    within_project_turn: int,
) -> str:
    turn_desc = {1: "该项目首问（新开本项目）", 2: "同一项目下的第 1 次追问", 3: "同一项目下的第 2 次追问（本项目最后一问）"}.get(
        within_project_turn, "同一项目下的追问"
    )
    return f"""当前是「项目深挖」第 {project_index} 个项目；{turn_desc}。

岗位描述：
{jd[:2000]}

候选人简历：
{resume_text[:4000]}

此前对话摘要（含技术题库与项目追问）：
{history_text[:6000]}

请根据候选人上一轮的回答，提出下一道技术向题目。严格要求：
- 只输出一道题，整段为连续中文，题目正文不要使用换行符，不要用 1.2.3. 编号列出多道独立问题；
- 全句问号不超过 3 个；若需并列要点，用顿号连接，不要拆成多段提问；
- within_project_turn 为 1 时：围绕简历中「第 {project_index} 个」要深挖的项目/经历做**首问**（若简历项目少于 {project_index}，则选尚未充分展开的经历，不要虚构项目）；
- within_project_turn 为 2 或 3 时（追问）：**必须**仍围绕「当前正在拷打的同一项目」；且**必须紧扣对话摘要里候选人最近一次作答**来出题——先从上一答中找可考察点（如：表述模糊、边界未覆盖、缺少关键细节、风险与异常、一致性/并发/幂等、观测与降级、选型理由与 trade-off 等），再**围绕其中 1～2 个点**展开追问；禁止与上一答脱钩的泛泛大题（例如「你们整体架构是怎样的」若未承接对方刚说的内容）；
- 输出格式（必须严格遵守）：第 1 行且仅含机器标记——若本题是「新开一段项目经历」的首问（within_project_turn==1），输出 FOLLOWUP:0；若本题是在同一项目上的追问（within_project_turn 为 2 或 3），输出 FOLLOWUP:1。第 2 行起只写要对候选人说的题目正文（单段、无换行）。"""


def build_opening_message_prompt(*, jd: str, resume_text: str) -> str:
    return f"""岗位：{jd[:1200]}
简历摘要：{resume_text[:2000]}

请只写技术面试的「开场白」（2～4 句，口语化中文）：
- 必须包含完整欢迎句式：文中要出现「欢迎参加本次」与「的面试」两处文字，中间嵌入简短称谓（如「模拟技术」「后端开发工程师岗位」等，从岗位概括，约 4～12 字）；
- 可简要肯定对方背景与岗位匹配度，并说明接下来将进入交流/技术环节；
- 不要提出任何具体技术问题；不要出现「先聊聊」「请谈谈」「能否说说」等实质提问；
- 不要要求候选人做自我介绍（自我介绍会由系统单独作为下一句话给出）。

只输出开场话术本身。"""

