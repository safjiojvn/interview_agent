import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.question_sanitize import (
    normalize_question_text,
    strip_leading_greeting,
)


def test_normalize_question_text_merges_newlines_and_spaces() -> None:
    text = "请介绍一下你自己。\n\n重点说一下项目经历。\t\t谢谢"
    result = normalize_question_text(text)
    assert result == "请介绍一下你自己。 重点说一下项目经历。 谢谢"


def test_normalize_question_text_empty_input_returns_empty() -> None:
    assert normalize_question_text("") == ""


def test_strip_leading_greeting_removes_multiple_greetings() -> None:
    text = "你好，你好，您好，请介绍一下你做过的项目。"
    result = strip_leading_greeting(text)
    assert result == "请介绍一下你做过的项目。"


def test_strip_leading_greeting_keeps_non_greeting_prefix() -> None:
    text = "请你介绍一个你处理线上故障的案例。"
    result = strip_leading_greeting(text)
    assert result == "请你介绍一个你处理线上故障的案例。"


def run_direct_tests() -> None:
    tests = [
        test_normalize_question_text_merges_newlines_and_spaces,
        test_normalize_question_text_empty_input_returns_empty,
        test_strip_leading_greeting_removes_multiple_greetings,
        test_strip_leading_greeting_keeps_non_greeting_prefix,
    ]

    verbose = os.getenv("TEST_VERBOSE_OUTPUT", "true").lower() == "true"
    passed = 0

    print("=== question_sanitize 功能测试 ===")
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
