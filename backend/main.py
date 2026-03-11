"""
本地快速验证脚本：不启动服务，仅调用 app 内 Agent 做一次开场提问测试。
启动 FastAPI 服务请使用:  python run.py  或  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""
import os
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("DEEPSEEK_API_KEY")
print(f"✅ 环境变量加载: {key[:8]}..." if key else "❌ DEEPSEEK_API_KEY 未找到")

print("\n🧪 初始化 Agno Agent（通过 app.services）...")
from app.services.llm.interviewer import get_interview_agent, analyze_position_and_greet

agent = get_interview_agent()
print("✅ Agno Agent 初始化成功" if agent else "❌ Agno Agent 初始化失败")

if agent:
    print("\n📁 调用 Agent 生成开场问题...")
    test_jd = "后端开发工程师，负责系统架构设计，要求熟练掌握Python和分布式系统。"
    test_resume = "候选人张三，有微服务项目经验，熟悉Docker和Kubernetes。"
    question = analyze_position_and_greet(test_jd, test_resume)
    print(f"✅ 开场问题：\n{question}")

print("\n🎉 本地验证完成。启动 API 服务: python run.py")
