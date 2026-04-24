import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.resume_text import format_resume_for_prompt


class DummyWithModelDump:
    def model_dump(self) -> dict:
        return {"name": "张三", "raw_text": "raw from model_dump"}


def test_format_resume_for_prompt_returns_str_as_is() -> None:
    resume = "这是原始简历文本"
    assert format_resume_for_prompt(resume) == "这是原始简历文本"


def test_format_resume_for_prompt_formats_structured_resume() -> None:
    resume = {
        "name": "李四",
        "contact": {"phone": "13800000000", "email": "li4@example.com"},
        "education": [
            {
                "school": "某大学",
                "major": "计算机科学",
                "degree": "本科",
                "period": "2019-2023",
            }
        ],
        "experience": [
            {
                "company": "某科技公司",
                "position": "后端实习生",
                "period": "2023.06-2023.12",
                "description": "负责接口开发和性能优化",
            }
        ],
        "skills": ["Python", "FastAPI"],
        "summary": "热爱后端开发",
    }

    result = format_resume_for_prompt(resume)

    assert "姓名：李四" in result
    assert "电话：13800000000" in result
    assert "邮箱：li4@example.com" in result
    assert "教育经历：" in result
    assert "工作/项目经历：" in result
    assert "技能：Python, FastAPI" in result
    assert "个人简介：热爱后端开发" in result


def test_format_resume_for_prompt_falls_back_to_raw_text() -> None:
    resume = {"raw_text": "这是 fallback 文本"}
    assert format_resume_for_prompt(resume) == "这是 fallback 文本"


def test_format_resume_for_prompt_supports_model_dump_object() -> None:
    result = format_resume_for_prompt(DummyWithModelDump())
    assert "姓名：张三" in result


def run_direct_tests() -> None:
    tests = [
        test_format_resume_for_prompt_returns_str_as_is,
        test_format_resume_for_prompt_formats_structured_resume,
        test_format_resume_for_prompt_falls_back_to_raw_text,
        test_format_resume_for_prompt_supports_model_dump_object,
    ]

    verbose = os.getenv("TEST_VERBOSE_OUTPUT", "true").lower() == "true"
    passed = 0

    print("=== resume_text 功能测试 ===")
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
