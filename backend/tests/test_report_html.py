import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.services.report_html import (
    _replace_markdown_images_with_data_uri,
    build_single_file_report_html,
)


def test_replace_markdown_images_with_data_uri_local_file() -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        base_dir = Path(tmp_dir)
        image_path = base_dir / "demo.png"
        image_path.write_bytes(b"\x89PNG\r\n\x1a\nfake")

        md = "![雷达图](demo.png)"
        result = _replace_markdown_images_with_data_uri(md, base_dir)

        assert "data:image/png;base64," in result


def test_replace_markdown_images_with_data_uri_keeps_http_link() -> None:
    md = "![logo](https://example.com/logo.png)"
    result = _replace_markdown_images_with_data_uri(md, Path("."))
    assert result == md


def test_build_single_file_report_html_contains_basic_structure() -> None:
    html_text = build_single_file_report_html("# 报告标题", base_dir=Path("."))
    assert "<!doctype html>" in html_text
    assert "<title>模拟面试评估报告</title>" in html_text
    assert "<body>" in html_text
    assert "</html>" in html_text


def run_direct_tests() -> None:
    tests = [
        test_replace_markdown_images_with_data_uri_local_file,
        test_replace_markdown_images_with_data_uri_keeps_http_link,
        test_build_single_file_report_html_contains_basic_structure,
    ]
    verbose = os.getenv("TEST_VERBOSE_OUTPUT", "true").lower() == "true"
    passed = 0

    print("=== report_html 功能测试 ===")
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
