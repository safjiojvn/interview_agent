import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import app.services.report_markdown as rm


def test_build_interview_report_markdown_includes_core_sections() -> None:
    original_radar = rm.save_radar_images_and_get_links
    try:
        rm.save_radar_images_and_get_links = lambda **kwargs: ("tech.png", "nontech.png")
        md = rm.build_interview_report_markdown(
            {
                "session_id": "s1",
                "pressure_mode": "normal",
                "jd": "后端开发工程师",
                "overall_score": 85,
                "technical_radar": {"language_core": 8},
                "non_technical_radar": {"teamwork": 7},
                "ability_analysis": {"technical": {}, "non_technical": {}},
                "dimension_commentary": {
                    "technical_overview": "技术能力良好",
                    "non_technical_overview": "沟通清晰",
                },
                "interview_replay": [
                    {
                        "question": "请介绍一个你做过的项目",
                        "answer": "我负责后端接口开发。",
                        "score": 80,
                        "evaluation": "表达清晰",
                        "improvement": "补充指标",
                    }
                ],
                "final_summary": {
                    "total_comment": "综合表现较好",
                    "comprehensive_suggestions": "继续加强系统设计",
                },
            }
        )
    finally:
        rm.save_radar_images_and_get_links = original_radar

    assert "# 模拟面试评估报告" in md
    assert "## 2. 逐题复盘" in md
    assert "## 4. 维度评分（雷达图）" in md
    assert "标准模式" in md
    assert "![技术维度雷达图](tech.png)" in md


def test_build_interview_report_markdown_handles_missing_radar_images() -> None:
    original_radar = rm.save_radar_images_and_get_links
    try:
        rm.save_radar_images_and_get_links = lambda **kwargs: (None, None)
        md = rm.build_interview_report_markdown(
            {
                "session_id": "s2",
                "pressure_mode": "stress",
                "jd": "测试 JD",
                "interview_replay": [],
                "final_summary": {},
            }
        )
    finally:
        rm.save_radar_images_and_get_links = original_radar

    assert "高压模式" in md
    assert "雷达图生成失败或依赖缺失" in md


def run_direct_tests() -> None:
    tests = [
        test_build_interview_report_markdown_includes_core_sections,
        test_build_interview_report_markdown_handles_missing_radar_images,
    ]
    verbose = os.getenv("TEST_VERBOSE_OUTPUT", "true").lower() == "true"
    passed = 0

    print("=== report_markdown 功能测试 ===")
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
