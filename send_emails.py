"""Send CU-TU Biztania Camp 2026 Finalist announcement emails.

- แจ้งการผ่านเข้ารอบ Final
- แจ้งผลการจับคู่ทีม (Team Pairing: กลุ่ม / Group)
- แนบลิงก์ Google Form สำหรับเก็บข้อมูลผู้ผ่านเข้ารอบ
- แนบลิงก์ + QR Code สำหรับ LINE OpenChat รอบ Final
- กรองส่งเฉพาะทีมที่ผ่านเข้ารอบเท่านั้น (มีค่าในคอลัมน์ Group)
"""

import base64
import csv
from datetime import datetime
import logging
import os
import re
import smtplib
import ssl
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from email.utils import formataddr, formatdate, make_msgid
from pathlib import Path

from dotenv import load_dotenv

from finalist_email_template import (
    HEADER_CID,
    HEADER_IMAGE_URL,
    HEADER_PATH,
    OPENCHAT_CID,
    OPENCHAT_IMAGE_URL,
    OPENCHAT_PATH,
    TRACKS,
    attach_inline_images,
    build_finalist_email,
    normalize_track,
    preview_html,
)


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

PREVIEW_DIR = BASE_DIR / "preview"
LOG_PATH = BASE_DIR / "send_emails.log"

# =============================================================================
# ⚙️ การตั้งค่าคอลัมน์ของข้อมูลในไฟล์ CSV (0-indexed: คอลัมน์แรก = 0, คอลัมน์ที่ 2 = 1, ...)
# หากโครงสร้างไฟล์ CSV เปลี่ยนไป สามารถปรับเปลี่ยนเลข Index หรือชื่อหัวตารางได้ที่นี่
# =============================================================================
COL_EMAIL = 1       # คอลัมน์ Email (ใน Test.csv คือ คอลัมน์ B -> index 1)
COL_TRACK = 3       # คอลัมน์ สายการแข่งขัน (ใน Test.csv คือ คอลัมน์ D -> index 3)
COL_GROUP = 55      # คอลัมน์ ผลการจับคู่ทีม/กลุ่ม (ใน Test.csv คือ คอลัมน์ BD -> index 55)

# คอลัมน์รายชื่อสมาชิกในทีม (ดึงมาแสดงในอีเมล)
# ในฟอร์มจริง: Engineer อยู่ที่ col 5, 17 และ Business อยู่ที่ col 30, 42
MEMBER_NAME_COLS = (5, 17, 30, 42)

# ส่งเฉพาะทีมที่ผ่านเข้ารอบเท่านั้น (ข้ามแถวที่คอลัมน์ Group ว่าง หรือมีค่าเป็น '-')
ONLY_QUALIFIED_TEAMS = True

# =============================================================================
# ⚙️ การตั้งค่า SMTP (Gmail SMTP)
# =============================================================================
SMTP_HOST = (os.getenv("SMTP_HOST") or "smtp.gmail.com").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT") or "587")
SENDER_EMAIL = (os.getenv("GMAIL") or os.getenv("SENDER_EMAIL") or "").strip()
APP_PASSWORD = (os.getenv("PASS") or os.getenv("APP_PASSWORD") or "").strip().replace(" ", "")
FROM_EMAIL = (os.getenv("FROM_EMAIL") or SENDER_EMAIL).strip()
FROM_NAME = (os.getenv("FROM_NAME") or "CU-TU Biztania Camp 2026").strip()
SMTP_EHLO_NAME = "localhost.localdomain"

SEND_STATUS_HEADERS = ("send_status", "sent")
SEND_STATUS_SENT = "sent"
SEND_STATUS_ERROR = "error"
SEND_STATUS_SKIPPED = "skipped"

# หน่วงเวลาระหว่างการส่งแต่ละอีเมล (วินาที) เพื่อป้องกันการถูกจำกัดอัตราส่ง
SEND_DELAY_SECONDS = float(os.getenv("SEND_DELAY_SECONDS") or "4.0")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(LOG_PATH, encoding="utf-8")],
)
logger = logging.getLogger(__name__)


def resolve_columns(header):
    """Detect column indices by header name with fallback to default index constants."""
    email_idx = None
    track_idx = COL_TRACK
    group_idx = COL_GROUP
    team_idx = None

    for idx, col_name in enumerate(header):
        cleaned = col_name.strip().casefold()
        if not cleaned:
            continue
        if any(key in cleaned for key in ("ชื่อทีม", "team name")):
            team_idx = idx
        elif any(key in cleaned for key in ("ที่อยู่อีเมล", "email address", "e-mail address")):
            email_idx = idx
        elif email_idx is None and any(key in cleaned for key in ("อีเมล", "email")) and "สมาชิก" not in col_name:
            email_idx = idx
        elif any(key in cleaned for key in ("สายการแข่งขัน", "competition track", "track")):
            track_idx = idx
        elif any(key in cleaned for key in ("group", "กลุ่ม", "ผลการจับคู่", "pairing")):
            group_idx = idx

    if email_idx is None:
        email_idx = COL_EMAIL

    # Automatically detect all member name columns (excluding team name)
    detected_member_cols = [
        idx for idx, col_name in enumerate(header)
        if any(k in col_name for k in ("ชื่อจริง-นามสกุล", "ชื่อ-นามสกุล", "ชื่อจริง")) and "ทีม" not in col_name
    ]
    member_cols = tuple(detected_member_cols) if detected_member_cols else MEMBER_NAME_COLS

    line_cols = tuple(
        idx for idx, col_name in enumerate(header)
        if "line" in col_name.strip().casefold()
    )

    return email_idx, track_idx, group_idx, member_cols, team_idx, line_cols


def extract_members_for_track(row, member_cols, track):
    """Extract member names for the specific track from row."""
    # In official Google Form with separate sections (e.g. 50+ cols): CU is < 28, TU is >= 28
    if any(c >= 28 for c in member_cols):
        preferred = [c for c in member_cols if (c < 28 if track == "engineer" else c >= 28)]
    else:
        preferred = list(member_cols)

    names = []
    for c in preferred:
        if c < len(row):
            val = row[c].strip()
            if val and val not in names:
                names.append(val)

    # Fallback if preferred section was empty (e.g. in test CSV where both used cols 5, 17)
    if not names:
        for c in member_cols:
            if c < len(row):
                val = row[c].strip()
                if val and val not in names:
                    names.append(val)

    return names


def extract_line_ids_for_track(row, line_cols, track):
    """Extract Line IDs for the specific track from row."""
    if any(c >= 28 for c in line_cols):
        preferred = [c for c in line_cols if (c < 28 if track == "engineer" else c >= 28)]
    else:
        preferred = list(line_cols)

    lines = []
    for c in preferred:
        if c < len(row):
            val = row[c].strip()
            if val and val not in lines:
                lines.append(val)

    if not lines:
        for c in line_cols:
            if c < len(row):
                val = row[c].strip()
                if val and val not in lines:
                    lines.append(val)

    return lines


def build_groups_map(rows, col_track, col_group):
    """Group rows by group code to discover partner teams."""
    groups_map = {}
    for r in rows:
        if len(r) > col_group:
            grp = r[col_group].strip()
            if grp and grp != "-":
                groups_map.setdefault(grp, []).append(r)
    return groups_map


def build_email_for_row(row, col_email, col_track, col_group, member_cols, col_team=None, line_cols=None, groups_map=None):
    """Return (email, track, group, subject, html, plain_text) for one CSV row."""
    max_required = max(col_email, col_track)
    if len(row) <= max_required:
        raise ValueError(f"Row has only {len(row)} columns, requires at least {max_required + 1}")

    email = row[col_email].strip()
    if not email:
        raise ValueError("Email address is blank")

    # Qualification check
    group = row[col_group].strip() if len(row) > col_group else ""
    if ONLY_QUALIFIED_TEAMS and (not group or group in ("-", "ไม่ผ่าน", "unqualified")):
        return None  # Unqualified row

    track = normalize_track(row[col_track])

    # Extract team name if column exists
    team_name = row[col_team].strip() if col_team is not None and len(row) > col_team else None

    # Extract team member names for this row
    members = extract_members_for_track(row, member_cols, track)

    # Check partner team from same group (if any)
    partner_track = None
    partner_members = []
    partner_team_name = None
    partner_line_id = None
    partner_contact_name = None
    if groups_map and group in groups_map:
        peers = [
            r for r in groups_map[group]
            if r is not row and normalize_track(r[col_track]) != track
        ]
        if peers:
            p_row = peers[0]
            partner_track = normalize_track(p_row[col_track])
            partner_members = extract_members_for_track(p_row, member_cols, partner_track)
            if col_team is not None and len(p_row) > col_team:
                partner_team_name = p_row[col_team].strip()
            if line_cols:
                p_lines = extract_line_ids_for_track(p_row, line_cols, partner_track)
                if p_lines:
                    partner_line_id = p_lines[0]
                    partner_contact_name = partner_members[0] if partner_members else None

    subject, html, plain_text = build_finalist_email(
        track=track,
        group=group,
        members=members,
        partner_track=partner_track,
        partner_members=partner_members,
        team_name=team_name,
        partner_team_name=partner_team_name,
        partner_line_id=partner_line_id,
        partner_contact_name=partner_contact_name,
    )
    return email, track, group, subject, html, plain_text


def send_email(server, to_email, subject, html, plain_text, certificate_path=None):
    """Send one email, optionally attaching the team's certificate PDF."""
    domain = FROM_EMAIL.split("@")[-1] if "@" in FROM_EMAIL else "gmail.com"
    msg_id = make_msgid(domain=domain)

    has_inline_attachments = (not HEADER_IMAGE_URL and HEADER_PATH.is_file()) or (
        not OPENCHAT_IMAGE_URL and OPENCHAT_PATH.is_file()
    )

    # An outer multipart/mixed container allows the email body and PDF to coexist.
    msg = MIMEMultipart("mixed")
    if has_inline_attachments:
        related = MIMEMultipart("related")
        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(plain_text, "plain", "utf-8"))
        alt.attach(MIMEText(html, "html", "utf-8"))
        related.attach(alt)
        msg.attach(related)
        attach_inline_images(related)
    else:
        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(plain_text, "plain", "utf-8"))
        alt.attach(MIMEText(html, "html", "utf-8"))
        msg.attach(alt)

    if certificate_path:
        certificate_path = Path(certificate_path)
        if not certificate_path.is_file():
            raise FileNotFoundError(f"Certificate PDF not found: {certificate_path}")
        with certificate_path.open("rb") as attachment_file:
            part = MIMEBase("application", "pdf")
            part.set_payload(attachment_file.read())
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            "attachment",
            filename=("utf-8", "", certificate_path.name),
        )
        msg.attach(part)

    msg["From"] = formataddr((FROM_NAME, FROM_EMAIL)) if FROM_NAME else FROM_EMAIL
    msg["Reply-To"] = formataddr((FROM_NAME, FROM_EMAIL)) if FROM_NAME else FROM_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = msg_id

    try:
        server.sendmail(FROM_EMAIL, to_email, msg.as_string())
    except smtplib.SMTPRecipientsRefused as e:
        logger.error("Recipient refused for %s: %s", to_email, e)
        return False

    return True


def _read_csv(path):
    """Read CSV file and locate or create send_status column."""
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise ValueError(f"CSV is empty: {path}") from exc
        rows = list(reader)

    status_col = None
    for name in SEND_STATUS_HEADERS:
        if name in header:
            status_col = header.index(name)
            break

    if status_col is None:
        header.append("send_status")
        status_col = len(header) - 1
        for row in rows:
            row.append("")
    else:
        for row in rows:
            if len(row) <= status_col:
                row.extend([""] * (status_col + 1 - len(row)))

    return header, rows, status_col


def _write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def _smtp_response_text(response):
    if isinstance(response, bytes):
        return response.decode("utf-8", errors="replace")
    return str(response)


def _smtp_peer(server):
    try:
        return server.sock.getpeername() if server and server.sock else "unknown"
    except OSError:
        return "unknown"


def _connect_smtp(context):
    """Connect using STARTTLS on SMTP_PORT (587), fallback to SSL on 465."""
    server = None
    ehlo_code = None
    ehlo_response = None
    try:
        if SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(
                SMTP_HOST,
                SMTP_PORT,
                local_hostname=SMTP_EHLO_NAME,
                context=context,
                timeout=25,
            )
            ehlo_code, ehlo_response = server.ehlo()
            return server

        server = smtplib.SMTP(
            SMTP_HOST, SMTP_PORT, local_hostname=SMTP_EHLO_NAME, timeout=25
        )
        ehlo_code, ehlo_response = server.ehlo()
        if ehlo_code != 250:
            raise smtplib.SMTPHeloError(ehlo_code, ehlo_response)
        server.starttls(context=context)
        server.ehlo()
        return server
    except (OSError, smtplib.SMTPException) as starttls_error:
        peer = _smtp_peer(server)
        if server is not None:
            server.close()
        logger.warning(
            "SMTP %s on port %s failed (%s; peer=%s; EHLO code=%s; "
            "response=%r); trying SSL on port 465.",
            SMTP_HOST,
            SMTP_PORT,
            starttls_error,
            peer,
            ehlo_code,
            _smtp_response_text(ehlo_response),
        )

    try:
        server = smtplib.SMTP_SSL(
            SMTP_HOST,
            465,
            local_hostname=SMTP_EHLO_NAME,
            context=context,
            timeout=25,
        )
        ehlo_code, ehlo_response = server.ehlo()
        if "auth" not in server.esmtp_features:
            peer = _smtp_peer(server)
            features = ", ".join(sorted(server.esmtp_features)) or "none"
            server.close()
            raise RuntimeError(
                f"Connected to {SMTP_HOST}:465, but the server did not "
                f"advertise SMTP AUTH (peer={peer}; EHLO code={ehlo_code}; "
                f"response={_smtp_response_text(ehlo_response)!r}; "
                f"extensions={features})."
            )
        return server
    except (OSError, smtplib.SMTPException) as ssl_error:
        if server is not None:
            server.close()
        raise RuntimeError(
            f"Could not connect to SMTP {SMTP_HOST}: port {SMTP_PORT} (STARTTLS) failed "
            f"with {starttls_error}; port 465 (SSL) failed with {ssl_error}."
        ) from ssl_error


def wait_until(target_time_str):
    """Wait until target_time_str ('HH:MM' or 'HH:MM:SS') today."""
    parts = target_time_str.strip().split(":")
    if len(parts) == 2:
        target_hour, target_min = int(parts[0]), int(parts[1])
        target_sec = 0
    elif len(parts) == 3:
        target_hour, target_min, target_sec = int(parts[0]), int(parts[1]), int(parts[2])
    else:
        raise ValueError(
            f"Invalid time format: {target_time_str!r}. Please use 'HH:MM' (e.g. 18:00)"
        )

    now = datetime.now()
    target_dt = now.replace(
        hour=target_hour, minute=target_min, second=target_sec, microsecond=0
    )

    if target_dt <= now:
        raise ValueError(
            f"Target time {target_dt.strftime('%H:%M:%S')} has already passed today (current time: {now.strftime('%H:%M:%S')})."
        )

    delta = target_dt - now
    total_seconds = int(delta.total_seconds())
    hours, rem = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rem, 60)

    time_desc = (
        f"{hours} ชม. {minutes} นาที {seconds} วินาที"
        if hours
        else f"{minutes} นาที {seconds} วินาที"
    )

    logger.info("=" * 60)
    logger.info("SCHEDULED TIMER ACTIVATED")
    logger.info("Current Time:    %s", now.strftime("%Y-%m-%d %H:%M:%S"))
    logger.info("Target Run Time: %s", target_dt.strftime("%Y-%m-%d %H:%M:%S"))
    logger.info("Remaining Wait:  %s (%d seconds)", time_desc, total_seconds)
    logger.info("Keep this window open. Press Ctrl+C at any time to cancel.")
    logger.info("=" * 60)

    while True:
        now = datetime.now()
        remaining = int((target_dt - now).total_seconds())
        if remaining <= 0:
            break

        h, m = divmod(remaining // 60, 60)
        s = remaining % 60

        sys.stdout.write(
            f"\r⏳ [Live Countdown] เหลือเวลา: {h:02d}:{m:02d}:{s:02d} | เวลาเป้าหมาย: {target_dt.strftime('%H:%M:%S')}  "
        )
        sys.stdout.flush()
        time.sleep(1)

    sys.stdout.write(
        f"\r⏳ [Live Countdown] เหลือเวลา: 00:00:00 | เริ่มส่งอีเมลทันที!                   \n"
    )
    sys.stdout.flush()
    logger.info("Target time reached (%s)! Executing now...", datetime.now().strftime("%H:%M:%S"))


def run(csv_path, preview=False, at_time=None, auto_confirm=False, row_number=None, test_to=None, certificate_dir=None):
    """Preview or send certificate or finalist emails according to the CSV columns."""
    if not csv_path:
        raise ValueError("csv_path is required. Please specify a CSV file.")

    target_csv = Path(csv_path)
    if not target_csv.is_file():
        raise FileNotFoundError(f"CSV file not found: {target_csv}")

    from send_certificate_batch import (
        certificate_messages, read_certificate_roster, send_pending, write_certificate_previews,
    )

    certificate_rows = read_certificate_roster(target_csv)
    if certificate_rows is not None:
        if test_to and row_number is None:
            raise ValueError("--test-to requires --row")
        if row_number is not None:
            if not 2 <= row_number <= len(certificate_rows) + 1:
                raise ValueError(f"--row must be from 2 to {len(certificate_rows) + 1}")
            if not preview and not test_to:
                raise ValueError("For a single certificate row, use --preview or --test-to.")
            selected = certificate_rows[row_number - 2]
            address = (selected["Email"] or "").strip().casefold()
            if not address:
                raise ValueError(f"Missing email on certificate row {row_number}")
            certificate_rows = [
                row for row in certificate_rows
                if (row["Email"] or "").strip().casefold() == address
            ]
        drafts = certificate_messages(
            certificate_rows, Path(certificate_dir) if certificate_dir else BASE_DIR / "certificates", test_to
        )
        if preview:
            folder = PREVIEW_DIR / ("certificate-test" if row_number else "certificates")
            output = write_certificate_previews(drafts, folder)
            for index, (recipient, message) in enumerate(drafts.items(), start=1):
                attachments = ", ".join(part.get_filename() for part in message.iter_attachments())
                print(f"[{index:02d}/{len(drafts)}] {recipient} | PDF: {attachments}")
            print(f"สร้างพรีวิวเกียรติบัตร {len(drafts)} ฉบับ | {output}")
            return
        destination = f" ไปที่ {test_to}" if test_to else " ไปยังอีเมลใน CSV"
        print(f"เตรียมส่งอีเมลเกียรติบัตร {len(drafts)} ฉบับ{destination}")
        if not auto_confirm and input("ยืนยันการส่ง? พิมพ์ y แล้วกด Enter: ").strip().lower() != "y":
            print("ยกเลิกการส่ง")
            return
        if at_time:
            wait_until(at_time)
        ledger = ":memory:" if test_to else BASE_DIR / "certificate_delivery_2026.sqlite3"
        send_pending(drafts, ledger)
        return

    logger.info("Using CSV: %s", target_csv)
    header, rows, status_col = _read_csv(target_csv)

    col_email, col_track, col_group, member_cols, col_team, line_cols = resolve_columns(header)
    logger.info(
        "Resolved columns -> Email: [%d] %s | Track: [%d] %s | Group: [%d] %s | Team: [%s] %s | Member Cols: %s | Line Cols: %s",
        col_email,
        header[col_email] if col_email < len(header) else "N/A",
        col_track,
        header[col_track] if col_track < len(header) else "N/A",
        col_group,
        header[col_group] if col_group < len(header) else "N/A",
        str(col_team),
        header[col_team] if col_team is not None and col_team < len(header) else "N/A",
        list(member_cols),
        list(line_cols),
    )

    groups_map = build_groups_map(rows, col_track, col_group)

    if test_to and row_number is None:
        raise ValueError("--test-to must be used together with --row to prevent sending test messages to multiple recipients.")

    # --row is the physical CSV/Excel row number, including the header row.
    selected_indexes = set(range(len(rows)))
    if row_number is not None:
        if row_number < 2 or row_number > len(rows) + 1:
            raise ValueError(
                f"--row {row_number} is out of range. Valid data rows are 2 to {len(rows) + 1} "
                "(row 1 is the header)."
            )
        selected_indexes = {row_number - 2}

    cert_dir = Path(certificate_dir) if certificate_dir else None

    def certificate_for(row):
        if cert_dir is None:
            return None
        if col_team is None or len(row) <= col_team or not row[col_team].strip():
            raise ValueError(
                "Cannot identify the team name column. Ensure the CSV header contains "
                "'ชื่อทีม' or 'Team Name'."
            )
        team_name = row[col_team].strip()
        # Match the PDF filename to the team name, e.g. Team Alpha.pdf.
        candidate = cert_dir / f"{team_name}.pdf"
        if not candidate.is_file():
            raise FileNotFoundError(
                f"Certificate PDF for team '{team_name}' was not found: {candidate}"
            )
        return candidate
    logger.info("Detected %d qualified group(s): %s", len(groups_map), list(groups_map.keys()))

    if preview:
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        count = 0
        for index, row in enumerate(rows, start=1):
            if (index - 1) not in selected_indexes:
                continue
            try:
                res = build_email_for_row(
                    row,
                    col_email=col_email,
                    col_track=col_track,
                    col_group=col_group,
                    member_cols=member_cols,
                    col_team=col_team,
                    line_cols=line_cols,
                    groups_map=groups_map,
                )
            except ValueError as exc:
                logger.error("Preview skipped for CSV row %s: %s", index + 1, exc)
                continue

            if res is None:
                logger.info("Row %d skipped from preview (unqualified / empty group)", index + 1)
                continue

            email, track, group, _subject, html, _plain_text = res
            original_email = email
            if test_to:
                email = test_to
            cert_path = certificate_for(row) if cert_dir is not None else None
            logger.info(
                "Preview recipient: %s (CSV email: %s) | Certificate: %s",
                email, original_email, cert_path.name if cert_path else "not attached"
            )
            safe_email = re.sub(r'[<>:"/\\|?*]', '_', email.strip())
            out_path = PREVIEW_DIR / f"finalist_group_{group}_{track}_{index:02d}_{safe_email}.html"
            out_path.write_text(preview_html(html), encoding="utf-8")
            count += 1
            logger.info("Wrote preview for %s (Group %s) -> %s", email, group, out_path.name)

        # Generate track previews for direct comparison with engineer_track.html
        for trk in ("engineer", "business"):
            _, trk_html, _ = build_finalist_email(
                track=trk,
                group="A",
                members=["นายสมชาย เข็มกลัด", "นายสมหมาย ใจดี"],
                partner_members=["นางสาวสมหญิง จริงใจ", "นางสาวสมศรี มีสุข"],
            )
            trk_path = PREVIEW_DIR / f"finalist_{trk}_track.html"
            trk_path.write_text(preview_html(trk_html), encoding="utf-8")

        logger.info("Generated %d preview HTML files in %s", count, PREVIEW_DIR)
        return

    # Filter pending rows (excluding sent or already skipped)
    pending_items = []
    for index, row in enumerate(rows):
        if index not in selected_indexes:
            continue
        current_status = row[status_col] if status_col < len(row) else ""
        if current_status in (SEND_STATUS_SENT, SEND_STATUS_SKIPPED):
            continue

        res = build_email_for_row(
            row,
            col_email=col_email,
            col_track=col_track,
            col_group=col_group,
            member_cols=member_cols,
            col_team=col_team,
            line_cols=line_cols,
            groups_map=groups_map,
        )
        if res is None:
            # Not qualified -> mark as skipped
            row[status_col] = SEND_STATUS_SKIPPED
            logger.info("Row %d marked as skipped (not qualified / empty group)", index + 2)
            continue

        email, track, group, subject, html, plain_text = res
        cert_path = certificate_for(row) if cert_dir is not None else None
        if test_to:
            email = test_to
        pending_items.append((index, row, (email, track, group, subject, html, plain_text), cert_path))

    if not pending_items:
        logger.info("Nothing to do - every qualified row is already marked sent or skipped.")
        return

    # =========================================================================
    # 📋 Pre-flight confirmation & verification
    # =========================================================================
    sender_display = formataddr((FROM_NAME, FROM_EMAIL)) if FROM_NAME else FROM_EMAIL
    mode_text = f"⏰ ตั้งเวลาส่งอัตโนมัติ: {at_time} น." if at_time else "⚡ ส่งทันที (Immediate)"

    print("\n" + "=" * 70)
    print("📋 สรุปข้อมูลก่อนส่งอีเมล (Pre-flight Confirmation)")
    print("=" * 70)
    print(f"📁 ไฟล์ CSV เป้าหมาย:   {target_csv.name}")
    print(f"📧 อีเมลผู้ส่ง (SMTP):  {SENDER_EMAIL}")
    print(f"🏷️  ชื่อผู้ส่งที่แสดง:   {sender_display}")
    print(f"🌐 เซิร์ฟเวอร์ SMTP:    {SMTP_HOST}:{SMTP_PORT}")
    print(f"👥 จำนวนอีเมลที่จะส่ง:  {len(pending_items)} ฉบับ (คัดกรองเฉพาะผู้ผ่านเข้ารอบ)")
    if row_number is not None:
        print(f"🎯 แถว CSV/Excel ที่เลือก: {row_number} (นับหัวตารางเป็นแถว 1)")
    if test_to:
        print(f"🧪 TEST MODE: ทุกอีเมลจะถูกส่งไปที่ {test_to}")
    if cert_dir is not None:
        print(f"📎 โฟลเดอร์ PDF:          {cert_dir}")
    print(f"⏱️  โหมดการส่ง:          {mode_text}")
    print("-" * 70)
    print(f"รายชื่อผู้รับที่จะส่ง ({len(pending_items)} ฉบับ):")
    for step_num, (_r_idx, _r, (_to_email, _trk, _grp, _subj, _h, _pt), _cert) in enumerate(pending_items, 1):
        _team = _r[col_team].strip() if col_team is not None and len(_r) > col_team else "-"
        _attachment = _cert.name if _cert else "ไม่มี"
        print(f"  [{step_num:02d}] {_to_email:<35} | กลุ่ม {_grp} ({_trk}: {_team}) | PDF: {_attachment}")
    print("=" * 70)

    if not auto_confirm:
        try:
            answer = input("\n👉 ยืนยันข้อมูลถูกต้องและต้องการส่งอีเมลหรือไม่? พิมพ์ 'y' แล้วกด Enter: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\n\n❌ ยกเลิกการส่งอีเมลเรียบร้อยแล้ว\n")
            return

        if answer not in ("y", "yes"):
            print("\n❌ ยกเลิกการส่งอีเมลเรียบร้อยแล้ว (ไม่มีการส่งอีเมลใดๆ ออกไป)\n")
            return

    _write_csv(target_csv, header, rows)

    if at_time:
        wait_until(at_time)

    if not SENDER_EMAIL or not APP_PASSWORD:
        raise RuntimeError(
            "Set GMAIL (or SENDER_EMAIL) and PASS (or APP_PASSWORD) in .env before sending emails."
        )

    if not FROM_EMAIL or "example.com" in FROM_EMAIL.lower():
        raise RuntimeError(
            "❌ ค่า FROM_EMAIL ใน .env ยังเป็นค่าตัวอย่าง (example.com) หรือยังไม่ได้ตั้งค่า!\n"
            "กรุณาเปิดไฟล์ .env แล้วเปลี่ยน FROM_EMAIL เป็นอีเมลจริงที่ยืนยันแล้ว"
        )

    context = ssl.create_default_context()
    server = _connect_smtp(context)
    try:
        server.login(SENDER_EMAIL, APP_PASSWORD)
        logger.info(
            "Connected to SMTP: %s:%s (authenticated as %s)",
            SMTP_HOST,
            SMTP_PORT,
            SENDER_EMAIL,
        )
        logger.info(
            "Sender Display: %s",
            formataddr((FROM_NAME, FROM_EMAIL)) if FROM_NAME else FROM_EMAIL,
        )

        for step, (row_idx, row, (email, track, group, subject, html, plain_text), cert_path) in enumerate(
            pending_items, start=1
        ):
            try:
                ok = send_email(server, email, subject, html, plain_text, certificate_path=cert_path)
            except OSError as exc:
                logger.error(
                    "Stopping - SMTP session broken (%s); remaining rows are unchanged.",
                    exc,
                )
                break

            if not test_to:
                row[status_col] = SEND_STATUS_SENT if ok else SEND_STATUS_ERROR
                _write_csv(target_csv, header, rows)
            else:
                logger.info("TEST MODE: CSV send_status left unchanged for original recipient.")
            if step < len(pending_items):
                logger.info(
                    "Progress: [%d/%d] sent to %s (Group %s, %s). Waiting %.1fs before next...",
                    step,
                    len(pending_items),
                    email,
                    group,
                    track,
                    SEND_DELAY_SECONDS,
                )
                time.sleep(SEND_DELAY_SECONDS)
            else:
                logger.info(
                    "Progress: [%d/%d] sent to %s (Group %s, %s).",
                    step,
                    len(pending_items),
                    email,
                    group,
                    track,
                )

        logger.info("=" * 60)
        logger.info("🎉 ส่งอีเมลเสร็จสิ้นเรียบร้อยทั้งหมด %d ฉบับ!", len(pending_items))
        logger.info("=" * 60)
    finally:
        try:
            server.quit()
        except (OSError, smtplib.SMTPException):
            server.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Send CU-TU Biztania Camp 2026 certificate or finalist announcement emails."
            
    )
    parser.add_argument(
    "--row",
    type=int,
    help="เลือกแถวที่ต้องการส่ง"
    )

    parser.add_argument(
        "--test-to",
        type=str,
        help="กำหนดอีเมลผู้รับสำหรับทดสอบ"
    )
    parser.add_argument(
        "--certificate-dir",
        type=Path,
        default=None,
        help="โฟลเดอร์ PDF ใบเกียรติบัตรที่ตั้งชื่อไฟล์ตรงกับชื่อทีม เช่น Team Alpha.pdf",
    )
    parser.add_argument(
        "csv_file",
        nargs="?",
        default=None,
        help="Path to CSV file (e.g. Test.csv)",
    )
    parser.add_argument(
        "--csv",
        dest="csv_opt",
        type=Path,
        default=None,
        help="Alternative flag to specify path to CSV file",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Generate previews without sending",
    )
    parser.add_argument(
        "--at",
        dest="at_time",
        type=str,
        default=None,
        help="Schedule run time today in HH:MM format (e.g. 18:00)",
    )
    parser.add_argument(
        "-y",
        "--yes",
        dest="auto_confirm",
        action="store_true",
        help="Skip interactive confirmation prompt",
    )
    args = parser.parse_args()

    chosen_csv = args.csv_file or args.csv_opt
    if not chosen_csv:
        print("\n" + "=" * 65)
        print("❌ ข้อผิดพลาด: จำเป็นต้องระบุชื่อไฟล์ CSV ก่อนสั่งรันทุกครั้ง")
        print("=" * 65)
        print("เพื่อความปลอดภัย ป้องกันการส่งผิดไฟล์ ระบบจึงบังคับระบุชื่อไฟล์ CSV")
        print("\nรูปแบบคำสั่ง:")
        print("  python send_emails.py <ชื่อไฟล์ CSV> [ตัวเลือกเสริม]")
        print("\nตัวอย่างการใช้งาน:")
        print("  1) ทดสอบดูพรีวิว (ไม่ส่งจริง):")
        print("     python send_emails.py Test.csv --preview")
        print("\n  2) ส่งทันทีด้วยไฟล์ทดสอบ:")
        print("     python send_emails.py Test.csv")
        print("\n  3) ตั้งเวลาส่งไฟล์ทดสอบตอน 18:00 น.:")
        print("     python send_emails.py Test.csv --at 18:00")
        print("=" * 65 + "\n")
        sys.exit(1)

    if args.test_to and not args.row:
        parser.error("--test-to ต้องใช้คู่กับ --row เพื่อป้องกันการส่งทดสอบหลายฉบับ")
    if args.certificate_dir and not args.certificate_dir.is_dir():
        parser.error(f"ไม่พบโฟลเดอร์ PDF: {args.certificate_dir}")

    csv_path = Path(chosen_csv)
    if not csv_path.is_file():
        print(f"\n❌ ไม่พบไฟล์ CSV: '{csv_path}'")
        print("กรุณาตรวจสอบว่าพิมพ์ชื่อไฟล์ถูกต้อง หรือไฟล์อยู่ในโฟลเดอร์นี้หรือไม่\n")
        sys.exit(1)

    run(csv_path=csv_path, preview=args.preview, at_time=args.at_time, auto_confirm=args.auto_confirm, row_number=args.row, test_to=args.test_to, certificate_dir=args.certificate_dir)
