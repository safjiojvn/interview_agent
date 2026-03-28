"""报告 PDF 渲染。"""

from __future__ import annotations

import io
import os
import re
from datetime import datetime
from html import escape
from pathlib import Path


def _detect_cjk_font_file() -> Path | None:
    """探测本机可用的中文字体文件（优先 TTF）。"""
    win_dir = Path(os.environ.get("WINDIR", r"C:\Windows"))
    fonts_dir = win_dir / "Fonts"
    candidates = [
        "msyh.ttf",  # Microsoft YaHei
        "msyhbd.ttf",
        "simhei.ttf",
        "simsun.ttc",
        "msyh.ttc",
    ]
    for name in candidates:
        p = fonts_dir / name
        if p.exists() and p.is_file():
            return p
    return None


def _get_reportlab_font_name() -> str:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.pdfbase.ttfonts import TTFont

    font_path = _detect_cjk_font_file()
    try:
        if font_path and font_path.suffix.lower() in {".ttf", ".ttc"}:
            name = "CJKFallbackTTF"
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, str(font_path)))
            return name
    except Exception:
        pass
    try:
        name = "STSong-Light"
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(UnicodeCIDFont(name))
        return name
    except Exception:
        return "Helvetica"


def _inline_markdown_to_rl_html(text: str) -> str:
    t = escape(text or "")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", t)
    return t


def render_pdf_from_markdown(markdown_text: str, *, base_dir: Path) -> bytes:
    """将 Markdown 渲染为样式化 PDF（保留标题层级和图片）。"""
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import simpleSplit
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.pdfbase import pdfmetrics
        from reportlab.platypus import (
            Flowable,
            HRFlowable,
            Image as RLImage,
            Paragraph,
            Preformatted,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except Exception as e:  # pragma: no cover
        raise RuntimeError(f"PDF 渲染失败：缺少 reportlab 组件。{e}") from e

    # 浅紫系统一色板（参考用户给定色卡）
    C_PURPLE_TITLE = colors.HexColor("#6A5B6D")
    C_PURPLE_TEXT = colors.HexColor("#3C3340")
    C_PURPLE_MUTED = colors.HexColor("#8E7FA0")
    C_PURPLE_LINE = colors.HexColor("#CBB8D6")
    C_BLOCK_H2 = colors.HexColor("#F0CFE3")
    C_BLOCK_Q = colors.HexColor("#F3E8F2")
    C_BLOCK_A = colors.HexColor("#EEE7F6")
    C_BLOCK_E = colors.HexColor("#E8EAF7")
    C_BLOCK_S = colors.HexColor("#F1E6EF")
    C_BAR_BG = colors.HexColor("#E7DFED")
    C_BAR_FG = colors.HexColor("#A67EB7")

    font_name = _get_reportlab_font_name()
    styles = getSampleStyleSheet()
    s_cover_title = ParagraphStyle(
        "CoverTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=25,
        leading=32,
        textColor=C_PURPLE_TITLE,
        alignment=1,
        spaceAfter=4,
    )
    s_cover_meta = ParagraphStyle(
        "CoverMeta",
        parent=styles["BodyText"],
        fontName=font_name,
        fontSize=10,
        leading=14,
        textColor=C_PURPLE_MUTED,
        alignment=1,
        spaceAfter=12,
    )
    s_h1 = ParagraphStyle(
        "H1CJK", parent=styles["Heading1"], fontName=font_name, fontSize=19, leading=26, spaceAfter=10
    )
    s_h2 = ParagraphStyle(
        "H2CJK",
        parent=styles["Heading2"],
        fontName=font_name,
        fontSize=14.5,
        leading=21,
        spaceAfter=8,
        textColor=C_PURPLE_TEXT,
        alignment=TA_LEFT,
    )
    s_h3 = ParagraphStyle(
        "H3CJK",
        parent=styles["Heading3"],
        fontName=font_name,
        fontSize=12.5,
        leading=18,
        spaceAfter=6,
        textColor=C_PURPLE_TEXT,
    )
    s_h4 = ParagraphStyle(
        "H4CJK", parent=styles["Heading4"], fontName=font_name, fontSize=11.8, leading=17, spaceAfter=5
    )
    s_body = ParagraphStyle("BodyCJK", parent=styles["BodyText"], fontName=font_name, fontSize=10.8, leading=17, spaceAfter=2, textColor=C_PURPLE_TEXT)
    s_bullet = ParagraphStyle(
        "BulletCJK", parent=s_body, leftIndent=12, bulletIndent=0, spaceBefore=1, spaceAfter=1
    )
    s_code = ParagraphStyle("CodeCJK", parent=s_body, fontName=font_name, fontSize=9.6, leading=14)
    s_card_question = ParagraphStyle(
        "CardQuestion",
        parent=s_body,
        backColor=C_BLOCK_Q,
        borderPadding=(6, 8, 6, 8),
        textColor=C_PURPLE_TEXT,
    )
    s_card_answer = ParagraphStyle(
        "CardAnswer",
        parent=s_body,
        backColor=C_BLOCK_A,
        borderPadding=(6, 8, 6, 8),
        textColor=C_PURPLE_TEXT,
    )
    s_card_eval = ParagraphStyle(
        "CardEval",
        parent=s_body,
        backColor=C_BLOCK_E,
        borderPadding=(6, 8, 6, 8),
        textColor=C_PURPLE_TEXT,
    )
    s_card_suggestion = ParagraphStyle(
        "CardSug",
        parent=s_body,
        backColor=C_BLOCK_S,
        borderPadding=(6, 8, 6, 8),
        textColor=C_PURPLE_TEXT,
    )
    s_card_list_a = ParagraphStyle(
        "CardListA",
        parent=s_body,
        backColor=colors.HexColor("#F2ECF7"),
        borderPadding=(5, 8, 5, 8),
        textColor=C_PURPLE_TEXT,
    )
    s_card_list_b = ParagraphStyle(
        "CardListB",
        parent=s_body,
        backColor=colors.HexColor("#ECE8F4"),
        borderPadding=(5, 8, 5, 8),
        textColor=C_PURPLE_TEXT,
    )

    class SectionChip(Flowable):
        """仅标题文字区域加底色的小标签。"""

        def __init__(self, text: str):
            super().__init__()
            self.text = text
            self.font_size = 12.4
            self.pad_x = 8
            self.pad_y = 3
            self.height = self.font_size + self.pad_y * 2 + 2
            self.width = 80

        def wrap(self, availWidth, availHeight):
            txt_w = pdfmetrics.stringWidth(self.text, font_name, self.font_size)
            self.width = min(availWidth, txt_w + self.pad_x * 2 + 4)
            return self.width, self.height

        def draw(self):
            c = self.canv
            c.saveState()
            c.setFillColor(C_BLOCK_H2)
            c.roundRect(0, 0, self.width, self.height, 4, stroke=0, fill=1)
            c.setFillColor(C_PURPLE_TEXT)
            c.setFont(font_name, self.font_size)
            c.drawString(self.pad_x, self.pad_y + 1, self.text)
            c.restoreState()

    class ScoreBar(Flowable):
        """淡色系分数进度条。"""

        def __init__(self, score: float, max_score: float = 100.0, width: float = 90 * mm, height: float = 5 * mm):
            super().__init__()
            self.score = max(0.0, float(score))
            self.max_score = max(1.0, float(max_score))
            self.width = width
            self.height = height

        def wrap(self, availWidth, availHeight):
            w = min(self.width, max(60 * mm, availWidth * 0.95))
            self.width = w
            return w, self.height + 12

        def draw(self):
            c = self.canv
            ratio = min(1.0, self.score / self.max_score)
            bg = C_BAR_BG
            fg = C_BAR_FG
            c.setFillColor(bg)
            c.roundRect(0, 8, self.width, self.height, self.height / 2, stroke=0, fill=1)
            c.setFillColor(fg)
            c.roundRect(0, 8, self.width * ratio, self.height, self.height / 2, stroke=0, fill=1)
            c.setFillColor(C_PURPLE_TEXT)
            c.setFont(font_name, 9.5)
            c.drawRightString(self.width, 0, f"{self.score:.1f}/{self.max_score:.0f}")

    def _normalize_item_text(s: str) -> str:
        t = str(s or "").strip()
        t = re.sub(r"^[\u25a1\u25a0\u25aa\u25ab\u2022]+\s*", "", t)
        return t

    def _normalize_line_text(s: str) -> str:
        t = str(s or "")
        t = t.replace("□", "").replace("■", "").replace("▪", "").replace("▫", "").replace("▢", "")
        return re.sub(r"\s{2,}", " ", t).strip()

    def _card_block(label: str, content: str, bg_color) -> Paragraph:
        return Paragraph(
            f"<b>{escape(label)}</b>：{_inline_markdown_to_rl_html(_normalize_item_text(content))}",
            ParagraphStyle(
                f"TmpCard{label}",
                parent=s_body,
                backColor=bg_color,
                borderPadding=(6, 8, 6, 8),
                textColor=C_PURPLE_TEXT,
            ),
        )

    def _card_pair(left_label: str, left_content: str, left_bg, right_label: str, right_content: str, right_bg):
        left_p = _card_block(left_label, left_content, left_bg)
        right_p = _card_block(right_label, right_content, right_bg)
        t = Table([[left_p, right_p]], colWidths=["50%", "50%"])
        t.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 3),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        return t

    story = []
    lines = (markdown_text or "").splitlines()
    in_code = False
    code_buf: list[str] = []
    img_re = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
    first_h1: str | None = None
    for ln in lines:
        m = re.match(r"^#\s+(.+)$", ln.strip())
        if m:
            first_h1 = m.group(1).strip()
            break
    cover_title = first_h1 or "模拟面试评估报告"
    story.append(Paragraph(_inline_markdown_to_rl_html(cover_title), s_cover_title))
    story.append(Paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}", s_cover_meta))
    story.append(HRFlowable(width="100%", thickness=1.0, color=C_PURPLE_LINE))
    story.append(Spacer(1, 8))
    consumed_h1 = False
    current_h2 = ""
    pending_card: tuple[str, str, object] | None = None
    pending_list_item: str | None = None

    def _flush_pending_card():
        nonlocal pending_card
        if not pending_card:
            return
        lbl, txt, bg = pending_card
        story.append(_card_block(lbl, txt, bg))
        story.append(Spacer(1, 4))
        pending_card = None

    def _flush_pending_list():
        nonlocal pending_list_item
        if not pending_list_item:
            return
        txt = pending_list_item
        story.append(Paragraph(_inline_markdown_to_rl_html(_normalize_item_text(txt)), s_card_list_a))
        story.append(Spacer(1, 3))
        pending_list_item = None

    for raw in lines:
        line = raw.rstrip("\n")

        if line.strip().startswith("```"):
            if in_code:
                story.append(Preformatted("\n".join(code_buf), s_code))
                story.append(Spacer(1, 6))
                code_buf = []
                in_code = False
            else:
                in_code = True
            continue

        if in_code:
            code_buf.append(line)
            continue

        if not line.strip():
            _flush_pending_card()
            _flush_pending_list()
            story.append(Spacer(1, 5))
            continue

        if line.strip() == "---":
            _flush_pending_card()
            _flush_pending_list()
            story.append(Spacer(1, 8))
            continue

        m_img = img_re.match(line.strip())
        if m_img:
            _flush_pending_card()
            _flush_pending_list()
            src = (m_img.group(2) or "").strip()
            if src and not src.startswith(("http://", "https://", "data:")):
                p = (base_dir / src).resolve()
                if p.exists() and p.is_file():
                    try:
                        img = RLImage(str(p))
                        max_w = 125 * mm
                        if img.drawWidth > max_w:
                            ratio = max_w / float(img.drawWidth)
                            img.drawWidth = max_w
                            img.drawHeight = float(img.drawHeight) * ratio
                        img.hAlign = "CENTER"
                        story.append(img)
                        story.append(Spacer(1, 8))
                        continue
                    except Exception:
                        pass
            story.append(Paragraph(_inline_markdown_to_rl_html(line), s_body))
            continue

        m_h = re.match(r"^(#{1,4})\s+(.+)$", line.strip())
        if m_h:
            _flush_pending_card()
            _flush_pending_list()
            level = len(m_h.group(1))
            raw_text = m_h.group(2).strip()
            text = _inline_markdown_to_rl_html(raw_text)
            if level == 1:
                # 首个 H1 已作为封面标题渲染，避免重复
                if not consumed_h1:
                    consumed_h1 = True
                    continue
                story.append(Paragraph(text, s_h1))
            elif level == 2:
                story.append(Spacer(1, 4))
                current_h2 = raw_text
                story.append(SectionChip(raw_text))
                story.append(Spacer(1, 4))
            elif level == 3:
                story.append(Paragraph(text, s_h3))
            else:
                story.append(Paragraph(text, s_h4))
            continue

        # 模块内卡片渲染（逐题复盘）
        for raw_label, nice_label, bg in (
            ("**题目**：", "题目", C_BLOCK_Q),
            ("**回答全文**：", "回答全文", C_BLOCK_A),
            ("**评估要点**：", "评估要点", C_BLOCK_E),
            ("**优化建议**：", "优化建议", C_BLOCK_S),
        ):
            if line.strip().startswith(raw_label):
                _flush_pending_list()
                content = line.strip()[len(raw_label) :].strip()
                if current_h2 == "2. 逐题复盘":
                    if pending_card is None:
                        pending_card = (nice_label, content, bg)
                    else:
                        pl, pc, pbg = pending_card
                        pair_ok = {("题目", "回答全文"), ("评估要点", "优化建议")}
                        if (pl, nice_label) in pair_ok:
                            story.append(_card_pair(pl, pc, pbg, nice_label, content, bg))
                            story.append(Spacer(1, 4))
                            pending_card = None
                        else:
                            _flush_pending_card()
                            pending_card = (nice_label, content, bg)
                else:
                    _flush_pending_card()
                    story.append(_card_block(nice_label, content, bg))
                    story.append(Spacer(1, 4))
                break
        else:
            _flush_pending_card()
            # 分数进度条（总体分、本题分）
            m_score = None
            title = ""
            if "综合得分（0~100）" in line:
                m_score = re.search(r"([0-9]+(?:\.[0-9]+)?)", line)
                title = "综合得分（0~100）"
            elif "本题得分" in line:
                m_score = re.search(r"([0-9]+(?:\.[0-9]+)?)", line)
                title = "本题得分"
            if m_score:
                score = float(m_score.group(1))
                max_score = 100.0
                story.append(Paragraph(f"<b>{title}</b>", s_body))
                story.append(ScoreBar(score=score, max_score=max_score))
                story.append(Spacer(1, 4))
                continue

        if line.lstrip().startswith("- "):
            content = line.lstrip()[2:].strip()
            # 去掉所有小方框/符号，并在后续模块采用双栏卡片展示。
            content = _normalize_line_text(_normalize_item_text(content))
            if current_h2 in {"4. 维度评分（雷达图）", "5. 各维度简评"}:
                if pending_list_item is None:
                    pending_list_item = content
                else:
                    t = Table(
                        [[
                            Paragraph(_inline_markdown_to_rl_html(_normalize_item_text(pending_list_item)), s_card_list_a),
                            Paragraph(_inline_markdown_to_rl_html(content), s_card_list_b),
                        ]],
                        colWidths=["50%", "50%"],
                    )
                    t.setStyle(
                        TableStyle(
                            [
                                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                                ("LEFTPADDING", (0, 0), (-1, -1), 3),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                                ("TOPPADDING", (0, 0), (-1, -1), 2),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                            ]
                        )
                    )
                    story.append(t)
                    story.append(Spacer(1, 3))
                    pending_list_item = None
            else:
                story.append(Paragraph(_inline_markdown_to_rl_html(content), s_body))
            continue

        story.append(Paragraph(_inline_markdown_to_rl_html(_normalize_line_text(line)), s_body))

    _flush_pending_card()
    _flush_pending_list()

    out = io.BytesIO()
    doc = SimpleDocTemplate(
        out,
        pagesize=A4,
        leftMargin=36,
        rightMargin=36,
        topMargin=26,
        bottomMargin=24,
        title="模拟面试评估报告",
    )

    def _on_page(canv, _doc):
        canv.saveState()
        canv.setFont(font_name, 9)
        canv.setFillColor(C_PURPLE_MUTED)
        canv.drawRightString(A4[0] - 24, 14, f"第 {_doc.page} 页")
        canv.restoreState()

    try:
        doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    except Exception as e:
        raise RuntimeError(f"PDF 渲染失败：{e}") from e
    data = out.getvalue()
    if not data.startswith(b"%PDF"):
        raise RuntimeError("PDF 渲染失败：输出无效。")
    return data

