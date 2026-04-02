import os
from datetime import datetime

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DISCOVERY_PATH = os.path.join(DATA_DIR, "discovery.xlsx")
APPLIED_PATH = os.path.join(DATA_DIR, "applied.xlsx")
SKIPPED_PATH = os.path.join(DATA_DIR, "skipped.xlsx")

# Design system
HEADER_BG = PatternFill(start_color="2C2B28", end_color="2C2B28", fill_type="solid")
HEADER_FONT = Font(name="Arial", bold=True, color="FAF8F3", size=11)
ROW_WHITE = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
ROW_CREAM = PatternFill(start_color="FFF8F0", end_color="FFF8F0", fill_type="solid")
GREEN_FILL = PatternFill(start_color="D5E8D4", end_color="D5E8D4", fill_type="solid")
GRAY_FILL = PatternFill(start_color="E8E8E8", end_color="E8E8E8", fill_type="solid")
BLUE_FILL = PatternFill(start_color="DAE8FC", end_color="DAE8FC", fill_type="solid")
AMBER_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
BRIGHT_GREEN = PatternFill(start_color="B6D7A8", end_color="B6D7A8", fill_type="solid")
BODY_FONT = Font(name="Arial", size=10)
THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)

DISCOVERY_HEADERS = [
    "Post Date", "Source", "Person Name", "Person Title", "Company",
    "Role Hiring", "Post URL", "Post Text", "Email Found", "Has Email",
    "Scraped At",
]

APPLIED_HEADERS = [
    "Date Sent", "Company", "Role", "Person", "Email", "Post URL",
    "Designation Used", "Subject Line", "Status", "Last Action Date",
    "Reply Date", "Notes", "Gmail Thread ID", "Resume Path",
]

SKIPPED_HEADERS = [
    "Date Found", "Source", "Person Name", "Person Title", "Company",
    "Role Hiring", "Post URL", "Post Text", "Email Found", "Skip Reason",
    "Relevance Score", "Research Summary",
]


def _style_header(ws, headers: list[str]) -> None:
    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = HEADER_BG
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER
    ws.freeze_panes = "A2"


def _auto_fit_columns(ws) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)


def _style_row(ws, row_idx: int, num_cols: int) -> None:
    fill = ROW_WHITE if row_idx % 2 == 0 else ROW_CREAM
    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.fill = fill
        cell.font = BODY_FONT
        cell.border = THIN_BORDER
        cell.alignment = Alignment(vertical="top", wrap_text=True)


def init_discovery_sheet() -> None:
    if os.path.exists(DISCOVERY_PATH):
        return
    os.makedirs(DATA_DIR, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "All Posts"
    _style_header(ws, DISCOVERY_HEADERS)
    _auto_fit_columns(ws)
    wb.save(DISCOVERY_PATH)


def init_applied_sheet() -> None:
    if os.path.exists(APPLIED_PATH):
        return
    os.makedirs(DATA_DIR, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Applications"
    _style_header(ws, APPLIED_HEADERS)

    # Status dropdown validation
    dv = DataValidation(
        type="list",
        formula1='"sent,followup_1,followup_2,followup_3,replied,interview,dead"',
        allow_blank=True,
    )
    dv.error = "Please select a valid status"
    dv.errorTitle = "Invalid Status"
    ws.add_data_validation(dv)
    dv.add("I2:I10000")

    _auto_fit_columns(ws)
    wb.save(APPLIED_PATH)


def init_skipped_sheet() -> None:
    if os.path.exists(SKIPPED_PATH):
        return
    os.makedirs(DATA_DIR, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "Skipped Jobs"
    _style_header(ws, SKIPPED_HEADERS)
    _auto_fit_columns(ws)
    wb.save(SKIPPED_PATH)


def init_all_sheets() -> None:
    init_discovery_sheet()
    init_applied_sheet()
    init_skipped_sheet()


def _get_existing_urls(path: str, url_col: int) -> set[str]:
    if not os.path.exists(path):
        return set()
    wb = load_workbook(path)
    ws = wb.active
    urls = set()
    for row in ws.iter_rows(min_row=2, min_col=url_col, max_col=url_col, values_only=True):
        if row[0]:
            urls.add(str(row[0]))
    return urls


def append_to_discovery(posts: list[dict]) -> int:
    init_discovery_sheet()
    wb = load_workbook(DISCOVERY_PATH)
    ws = wb.active
    existing_urls = _get_existing_urls(DISCOVERY_PATH, 7)  # Post URL is col G
    added = 0
    for post in posts:
        url = post.get("post_url", "")
        if url in existing_urls:
            continue
        row_idx = ws.max_row + 1
        row_data = [
            post.get("post_date", ""),
            post.get("source", ""),
            post.get("person_name", ""),
            post.get("person_title", ""),
            post.get("company", ""),
            post.get("role_mentioned", ""),
            url,
            str(post.get("post_text", ""))[:500],
            post.get("email", ""),
            "YES" if post.get("email") else "NO",
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        ]
        for col_idx, value in enumerate(row_data, 1):
            ws.cell(row=row_idx, column=col_idx, value=value)
        _style_row(ws, row_idx, len(DISCOVERY_HEADERS))

        # Conditional color for Has Email column
        has_email_cell = ws.cell(row=row_idx, column=10)
        has_email_cell.fill = GREEN_FILL if post.get("email") else GRAY_FILL

        existing_urls.add(url)
        added += 1

    _auto_fit_columns(ws)
    wb.save(DISCOVERY_PATH)
    return added


def append_to_applied(application: dict) -> None:
    init_applied_sheet()
    wb = load_workbook(APPLIED_PATH)
    ws = wb.active
    # Dedup check: skip if email already exists
    new_email = (application.get("email", "") or "").strip().lower()
    if new_email:
        for row in ws.iter_rows(min_row=2, min_col=5, max_col=5, values_only=True):
            if row[0] and isinstance(row[0], str) and row[0].strip().lower() == new_email:
                return  # Already logged, skip
    row_idx = ws.max_row + 1
    row_data = [
        application.get("date_sent", datetime.now().strftime("%Y-%m-%d %H:%M")),
        application.get("company", ""),
        application.get("role", ""),
        application.get("person", ""),
        application.get("email", ""),
        application.get("post_url", ""),
        application.get("designation_used", ""),
        application.get("subject_line", ""),
        "sent",
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        "",
        "",
        application.get("gmail_thread_id", ""),
        application.get("resume_path", ""),
    ]
    for col_idx, value in enumerate(row_data, 1):
        ws.cell(row=row_idx, column=col_idx, value=value)
    _style_row(ws, row_idx, len(APPLIED_HEADERS))

    # Style status cell
    status_cell = ws.cell(row=row_idx, column=9)
    status_cell.fill = BLUE_FILL

    _auto_fit_columns(ws)
    wb.save(APPLIED_PATH)


def append_to_skipped(record: dict) -> None:
    init_skipped_sheet()
    wb = load_workbook(SKIPPED_PATH)
    ws = wb.active
    row_idx = ws.max_row + 1
    row_data = [
        record.get("date_found", datetime.now().strftime("%Y-%m-%d %H:%M")),
        record.get("source", ""),
        record.get("person_name", ""),
        record.get("person_title", ""),
        record.get("company", ""),
        record.get("role_mentioned", ""),
        record.get("post_url", ""),
        str(record.get("post_text", ""))[:500],
        record.get("email", ""),
        record.get("skip_reason", ""),
        record.get("relevance_score", ""),
        record.get("research_summary", ""),
    ]
    for col_idx, value in enumerate(row_data, 1):
        ws.cell(row=row_idx, column=col_idx, value=value)
    _style_row(ws, row_idx, len(SKIPPED_HEADERS))
    _auto_fit_columns(ws)
    wb.save(SKIPPED_PATH)


def update_applied_status(email: str, new_status: str) -> None:
    if not os.path.exists(APPLIED_PATH):
        return
    wb = load_workbook(APPLIED_PATH)
    ws = wb.active
    status_fills = {
        "sent": BLUE_FILL,
        "followup_1": AMBER_FILL,
        "followup_2": AMBER_FILL,
        "followup_3": AMBER_FILL,
        "replied": GREEN_FILL,
        "interview": BRIGHT_GREEN,
        "dead": GRAY_FILL,
    }
    for row in ws.iter_rows(min_row=2):
        if row[4].value == email:  # Email column E (index 4)
            row[8].value = new_status  # Status column I
            row[8].fill = status_fills.get(new_status, ROW_WHITE)
            if new_status in ("followup_1", "followup_2", "followup_3", "sent"):
                row[9].value = datetime.now().strftime("%Y-%m-%d %H:%M")
            if new_status == "replied":
                row[10].value = datetime.now().strftime("%Y-%m-%d %H:%M")
            if new_status == "interview":
                row[8].font = Font(name="Arial", size=10, bold=True)
            if new_status == "dead":
                row[8].font = Font(name="Arial", size=10, strikethrough=True)
            break
    wb.save(APPLIED_PATH)


def get_discovery_with_emails() -> list[dict]:
    if not os.path.exists(DISCOVERY_PATH):
        return []
    wb = load_workbook(DISCOVERY_PATH)
    ws = wb.active
    results = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[9] == "YES" and row[8]:  # Has Email = YES and email present
            results.append({
                "post_date": row[0],
                "source": row[1],
                "person_name": row[2],
                "person_title": row[3],
                "company": row[4],
                "role_mentioned": row[5],
                "post_url": row[6],
                "post_text": row[7],
                "email": row[8],
            })
    return results


def get_applied_emails() -> set[str]:
    if not os.path.exists(APPLIED_PATH):
        return set()
    wb = load_workbook(APPLIED_PATH)
    ws = wb.active
    return {row[4].strip().lower() if isinstance(row[4], str) else str(row[4])
            for row in ws.iter_rows(min_row=2, values_only=True) if row[4]}


def get_skipped_emails() -> set[str]:
    if not os.path.exists(SKIPPED_PATH):
        return set()
    wb = load_workbook(SKIPPED_PATH)
    ws = wb.active
    return {row[8] for row in ws.iter_rows(min_row=2, values_only=True) if row[8]}


def get_applied_for_followup(status: str, days_since: int) -> list[dict]:
    if not os.path.exists(APPLIED_PATH):
        return []
    wb = load_workbook(APPLIED_PATH)
    ws = wb.active
    results = []
    now = datetime.now()
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[8] != status:
            continue
        last_action = row[9]
        if not last_action:
            continue
        if isinstance(last_action, str):
            try:
                last_action = datetime.strptime(last_action, "%Y-%m-%d %H:%M")
            except ValueError:
                continue
        delta = (now - last_action).days
        if delta >= days_since:
            results.append({
                "company": row[1],
                "role": row[2],
                "person": row[3],
                "email": row[4],
                "post_url": row[5],
                "designation_used": row[6],
                "subject_line": row[7],
                "status": row[8],
                "gmail_thread_id": row[12],
            })
    return results


def count_emails_found() -> int:
    if not os.path.exists(DISCOVERY_PATH):
        return 0
    wb = load_workbook(DISCOVERY_PATH)
    ws = wb.active
    return sum(1 for row in ws.iter_rows(min_row=2, values_only=True) if row[9] == "YES")


def get_pipeline_stats() -> dict:
    stats = {"total_discovered": 0, "with_email": 0, "sent": 0, "followups": 0,
             "replied": 0, "interviews": 0, "dead": 0, "skipped": 0}
    if os.path.exists(DISCOVERY_PATH):
        wb = load_workbook(DISCOVERY_PATH)
        ws = wb.active
        stats["total_discovered"] = ws.max_row - 1 if ws.max_row > 1 else 0
        stats["with_email"] = sum(1 for r in ws.iter_rows(min_row=2, values_only=True) if r[9] == "YES")
    if os.path.exists(APPLIED_PATH):
        wb = load_workbook(APPLIED_PATH)
        ws = wb.active
        for row in ws.iter_rows(min_row=2, values_only=True):
            s = row[8]
            if s == "sent":
                stats["sent"] += 1
            elif s and s.startswith("followup"):
                stats["followups"] += 1
            elif s == "replied":
                stats["replied"] += 1
            elif s == "interview":
                stats["interviews"] += 1
            elif s == "dead":
                stats["dead"] += 1
    if os.path.exists(SKIPPED_PATH):
        wb = load_workbook(SKIPPED_PATH)
        ws = wb.active
        stats["skipped"] = ws.max_row - 1 if ws.max_row > 1 else 0
    return stats
