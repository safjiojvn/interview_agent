import argparse
import csv
import json
import math
import os
import re
import time
from pathlib import Path

import requests

# 浏览器里抓到的接口（与 www 分离的 API 域名）
API_LIST_URL = "https://api.mianshiya.com/api/question/list/page/vo"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"

# 与站点前端一致：difficulty 数值 -> 中文
DIFFICULTY_MAP = {1: "简单", 3: "中等", 5: "困难"}


class ApiError(RuntimeError):
    def __init__(self, code: int | None, message: str, payload: dict):
        super().__init__(f"API error code={code}, message={message}")
        self.code = code
        self.message = message
        self.payload = payload


def upsert_rows(
    records: list[dict], all_rows: list[dict[str, str]], seen: set[str]
) -> tuple[int, int]:
    added = 0
    updated = 0
    index_map = {((r["id"] or re.sub(r"\s+", "", r["question"]))): i for i, r in enumerate(all_rows)}
    for rec in records:
        row = record_to_row(rec)
        key = row["id"] or re.sub(r"\s+", "", row["question"])
        if not key:
            continue
        if key in seen:
            old_idx = index_map.get(key)
            if old_idx is not None and all_rows[old_idx] != row:
                all_rows[old_idx] = row
                updated += 1
            continue
        seen.add(key)
        all_rows.append(row)
        index_map[key] = len(all_rows) - 1
        added += 1
    return added, updated


def load_cookie(arg: str | None) -> str:
    if arg:
        p = Path(arg)
        if p.is_file():
            return p.read_text(encoding="utf-8").strip()
        return arg.strip()
    return os.environ.get("MIANSHIYA_COOKIE", "").strip()


def record_to_row(rec: dict) -> dict[str, str]:
    qid = str(rec.get("id", ""))
    num = rec.get("questionNum") or ""
    title = (rec.get("title") or "").strip()
    if num and title:
        question = f"{num}. {title}"
    else:
        question = title or num

    tags_list = rec.get("tagList") or []
    tag_str = " ".join(str(t) for t in tags_list if t)
    if rec.get("needVip") == 1:
        tag_str = ("VIP " + tag_str).strip()

    diff = rec.get("difficulty")
    if diff is None or diff == "":
        degree = ""
    else:
        try:
            degree = DIFFICULTY_MAP.get(int(diff), str(diff))
        except (TypeError, ValueError):
            degree = str(diff)

    return {
        "id": qid,
        "question": question,
        "tags": tag_str,
        "degree": degree,
    }


def fetch_page(
    sess: requests.Session,
    *,
    current: int,
    page_size: int,
    category: str,
) -> tuple[list[dict], int]:
    body = {
        "pageSize": str(page_size),
        "current": str(current),
        "ascSortField": [],
        "descSortField": [],
        "category": category,
    }
    r = sess.post(API_LIST_URL, json=body, timeout=60)
    r.raise_for_status()
    payload = r.json()
    code = payload.get("code")
    if code != 0:
        raise ApiError(code=code, message=str(payload.get("message", "")), payload=payload)
    data = payload.get("data") or {}
    records = data.get("records") or []
    total = int(data.get("total") or 0)
    return records, total


def load_existing_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    rows: list[dict[str, str]] = []
    if not isinstance(data, list):
        return rows
    for item in data:
        if not isinstance(item, dict):
            continue
        rows.append(
            {
                "id": str(item.get("id", "")),
                "question": str(item.get("question", "")),
                "tags": str(item.get("tags", "")),
                "degree": str(item.get("degree", "")),
            }
        )
    return rows


def write_outputs(out_json: Path, out_csv: Path, rows: list[dict[str, str]]) -> None:
    with out_json.open("w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, separators=(",", ":"))

    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "question", "tags", "degree"])
        writer.writeheader()
        writer.writerows(rows)


def sync_once(
    sess: requests.Session,
    *,
    category: str,
    page_size: int,
    max_pages: int,
    start_page: int,
    all_rows: list[dict[str, str]],
    seen: set[str],
) -> tuple[int, int, int, int, int]:
    first_records, total = fetch_page(
        sess, current=1, page_size=page_size, category=category
    )
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    if max_pages > 0:
        total_pages = min(total_pages, max_pages)
    start_page = max(1, start_page)
    if start_page > total_pages:
        raise ValueError(f"start-page={start_page} exceeds total pages={total_pages}")

    added_total = 0
    updated_total = 0
    scanned_pages = 0
    last_ok_page = start_page - 1
    for page in range(start_page, total_pages + 1):
        if page == 1:
            records = first_records
        else:
            try:
                records, _ = fetch_page(
                    sess, current=page, page_size=page_size, category=category
                )
            except ApiError as e:
                if e.code == 40100:
                    print(
                        f"[WARN] page={page} blocked by authentication gate "
                        f"(code=40100, message={e.message})."
                    )
                    break
                raise
        added, updated = upsert_rows(records, all_rows, seen)
        added_total += added
        updated_total += updated
        scanned_pages += 1
        last_ok_page = page
        if page % 50 == 0 or page == total_pages:
            print(
                f"[SYNC] page={page}/{total_pages} scanned={scanned_pages} "
                f"added={added_total} updated={updated_total} total_unique={len(all_rows)}"
            )
        time.sleep(0.12)

    return total, total_pages, scanned_pages, added_total, last_ok_page


def main() -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        "--cookie-file",
        default="",
    )
    parser.add_argument(
        "--category",
        default="backend",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=20,
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=0,
    )
    parser.add_argument(
        "--start-page",
        type=int,
        default=1,
    )
    parser.add_argument(
        "--live",
        action="store_true",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=20.0,
    )
    parser.add_argument(
        "--live-cycles",
        type=int,
        default=0,
    )
    args = parser.parse_args()
    cookie = load_cookie(args.cookie_file or None)

    out_dir = Path(__file__).resolve().parent
    out_json = out_dir / "mianshiya_backend_tk.json"
    out_csv = out_dir / "mianshiya_backend_tk.csv"

    sess = requests.Session()
    headers = {
        "User-Agent": UA,
        "Accept": "*/*",
        "Content-Type": "application/json",
        "Origin": "https://www.mianshiya.com",
        "Referer": "https://www.mianshiya.com/",
    }
    if cookie:
        headers["Cookie"] = cookie
    sess.headers.update(headers)

    page_size = max(1, args.page_size)
    category = args.category.strip() or "backend"
    poll_interval = max(3.0, args.poll_interval)
    live_cycles = max(0, args.live_cycles)

    all_rows: list[dict[str, str]] = []
    seen: set[str] = set()
    if out_json.is_file():
        existing = load_existing_rows(out_json)
        for row in existing:
            key = row["id"] or re.sub(r"\s+", "", row["question"])
            if not key or key in seen:
                continue
            seen.add(key)
            all_rows.append(row)
        if all_rows:
            print(f"[BOOT] loaded existing rows={len(all_rows)} from {out_json}")

    print(
        f"[BOOT] category={category} page_size={page_size} "
        f"max_pages={args.max_pages} start_page={max(1, args.start_page)} live={args.live}"
    )
    cycle = 0
    while True:
        cycle += 1
        print(f"[CYCLE] start #{cycle}")
        total, total_pages, scanned_pages, added, last_ok_page = sync_once(
            sess,
            category=category,
            page_size=page_size,
            max_pages=args.max_pages,
            start_page=args.start_page,
            all_rows=all_rows,
            seen=seen,
        )
        write_outputs(out_json, out_csv, all_rows)
        print(
            f"[CYCLE] done #{cycle} total={total} pages={total_pages} "
            f"scanned={scanned_pages} added={added} last_ok_page={last_ok_page} "
            f"stored_unique={len(all_rows)}"
        )
        print(f"[OUTPUT] {out_json}")
        print(f"[OUTPUT] {out_csv}")

        if not args.live:
            break
        if live_cycles and cycle >= live_cycles:
            print(f"[LIVE] reached live-cycles={live_cycles}, exiting.")
            break
        print(f"[LIVE] sleeping {poll_interval:.1f}s before next incremental sync...")
        time.sleep(poll_interval)


if __name__ == "__main__":
    main()
