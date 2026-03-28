"""将报告 Markdown 转为可单文件分享的 HTML。"""

from __future__ import annotations

import base64
import html
import mimetypes
import re
from pathlib import Path


_IMG_PATTERN = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")


def _replace_markdown_images_with_data_uri(markdown_text: str, base_dir: Path) -> str:
    def _repl(match: re.Match[str]) -> str:
        alt = (match.group(1) or "").strip()
        src = (match.group(2) or "").strip()
        # 已是外链/data-uri 时原样保留
        if src.startswith(("http://", "https://", "data:")):
            return match.group(0)
        p = (base_dir / src).resolve()
        if not p.exists() or not p.is_file():
            return match.group(0)
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        return f"![{alt}](data:{mime};base64,{b64})"

    return _IMG_PATTERN.sub(_repl, markdown_text)


def _markdown_to_html(markdown_text: str) -> str:
    """优先使用 markdown 包；缺失时降级为安全预格式文本。"""
    try:
        import markdown as md  # type: ignore

        return md.markdown(
            markdown_text,
            extensions=["extra", "tables", "fenced_code", "sane_lists", "nl2br"],
            output_format="html5",
        )
    except Exception:
        # 兜底：至少保证“下载即查看”可用
        return f"<pre>{html.escape(markdown_text)}</pre>"


def build_single_file_report_html(report_markdown: str, *, base_dir: Path) -> str:
    md_with_embedded_images = _replace_markdown_images_with_data_uri(report_markdown, base_dir)
    body = _markdown_to_html(md_with_embedded_images)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>模拟面试评估报告</title>"
        "<style>"
        "body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'PingFang SC','Microsoft YaHei',sans-serif;"
        "line-height:1.65;max-width:920px;margin:24px auto;padding:0 16px;color:#0f172a;background:#fff;}"
        "img{max-width:min(62vw,440px);height:auto;display:block;margin:12px auto;border-radius:8px;}"
        "pre{background:#f8fafc;padding:12px;border-radius:8px;overflow:auto;}"
        "code{font-family:Consolas,Monaco,monospace;}"
        "table{border-collapse:collapse;width:100%;}th,td{border:1px solid #e2e8f0;padding:8px;}"
        "</style></head><body>"
        f"{body}</body></html>"
    )

