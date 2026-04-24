import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app.services.answer_evaluator as ae


def test_parse_json_supports_fenced_block() -> None:
    content = """```json
{"score": 88, "evaluation": "回答结构清晰"}
```"""
    data = ae._parse_json(content)
    assert data["score"] == 88
    assert data["evaluation"] == "回答结构清晰"


def test_evaluate_single_answer_sync_fallback_when_no_agent() -> None:
    original_get_agent = ae._get_agent
    try:
        ae._get_agent = lambda: None
        result = ae.evaluate_single_answer_sync(
            question="你做过什么项目？",
            answer="我做过一个推荐系统项目，负责召回和排序，线上 A/B 提升了 12%。",
            jd="后端开发",
            resume="简历文本",
            agent_label="技术面试官",
            phase="technical_round",
        )
    finally:
        ae._get_agent = original_get_agent

    assert result["score"] is None
    assert result["agent"] == "技术面试官"
    assert result["phase"] == "technical_round"
    assert "无法生成优化建议" in result["improvement"]


def test_evaluate_single_answer_sync_with_fake_agent() -> None:
    class DummyRunResult:
        def __init__(self, content: str) -> None:
            self.content = content

    class DummyAgent:
        def run(self, _prompt: str) -> DummyRunResult:
            return DummyRunResult(
                '{"score": 90, "evaluation": "结构完整", "improvement": "补充量化指标", "dimension_scores": {"system_design": 8}}'
            )

    original_get_agent = ae._get_agent
    original_prompt_builder = ae.build_single_answer_eval_prompt
    try:
        ae._get_agent = lambda: DummyAgent()
        ae.build_single_answer_eval_prompt = lambda **kwargs: "dummy prompt"
        result = ae.evaluate_single_answer_sync(
            question="请介绍项目中的性能优化实践",
            answer="从慢 SQL 和缓存命中率两个方向优化。",
            jd="后端开发",
            resume={"name": "候选人"},
            agent_label="技术面试官",
            phase="technical_round",
        )
    finally:
        ae._get_agent = original_get_agent
        ae.build_single_answer_eval_prompt = original_prompt_builder

    assert result["score"] == 90.0
    assert result["evaluation"] == "结构完整"
    assert result["improvement"] == "补充量化指标"
    assert result["dimension_scores"]["system_design"] == 8


def test_evaluate_single_answer_sync_returns_empty_on_agent_error() -> None:
    class BrokenAgent:
        def run(self, _prompt: str) -> object:
            raise RuntimeError("agent failed")

    original_get_agent = ae._get_agent
    original_prompt_builder = ae.build_single_answer_eval_prompt
    try:
        ae._get_agent = lambda: BrokenAgent()
        ae.build_single_answer_eval_prompt = lambda **kwargs: "dummy prompt"
        result = ae.evaluate_single_answer_sync(
            question="Q",
            answer="A",
            jd="JD",
            resume="R",
            agent_label="行为面试官",
            phase="behavioral_round",
        )
    finally:
        ae._get_agent = original_get_agent
        ae.build_single_answer_eval_prompt = original_prompt_builder

    assert result["score"] is None
    assert result["evaluation"] == ""
    assert result["improvement"] == ""
    assert result["evidence"] == ""


def run_direct_tests() -> None:
    tests = [
        test_parse_json_supports_fenced_block,
        test_evaluate_single_answer_sync_fallback_when_no_agent,
        test_evaluate_single_answer_sync_with_fake_agent,
        test_evaluate_single_answer_sync_returns_empty_on_agent_error,
    ]
    verbose = os.getenv("TEST_VERBOSE_OUTPUT", "true").lower() == "true"
    passed = 0

    print("=== answer_evaluator 功能测试 ===")
    for test_func in tests:
        try:
            test_func()
            passed += 1
            if verbose:
                print(f"[PASS] {test_func.__name__}")
        except AssertionError as exc:
            print(f"[FAIL] {test_func.__name__}: {exc}")
        except Exception as exc:  # pragma: no cover
            print(f"[ERROR] {test_func.__name__}: {exc}")
    print(f"结果：{passed}/{len(tests)} 通过")


if __name__ == "__main__":
    if os.getenv("TEST_DIRECT_RUN_ENABLED", "true").lower() == "true":
        run_direct_tests()
    else:
        print("TEST_DIRECT_RUN_ENABLED=false，已跳过直跑模式。")
