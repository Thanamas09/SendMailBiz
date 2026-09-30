"""Send CU-TU Biztania Camp 2026 challenge emails from Test.csv.

CSV columns are read by position: email in column B and competition track in D.
Use ``python send_emails.py --preview`` to create local HTML previews without
sending mail or changing the CSV. A normal run sends pending rows via Gmail SMTP
and records each result in the ``send_status`` column.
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
from pathlib import Path

from dotenv import load_dotenv

from challenge_email_template import (
    HEADER_CID,
    HEADER_PATH,
    OPENCHAT_CID,
    TRACKS,
    attach_inline_images,
    build_challenge_email,
    normalize_track,
)


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

OFFICIAL_CSV_PATH = BASE_DIR / "แบบฟอร์มรับสมัครผู้เข้าแข่งขัน CU-TU Biztania Camp 2026 (Responses) - Edit (1).csv"
TEST_CSV_PATH = BASE_DIR / "Test.csv"
DEFAULT_CSV_PATH = OFFICIAL_CSV_PATH if OFFICIAL_CSV_PATH.exists() else TEST_CSV_PATH

PREVIEW_DIR = BASE_DIR / "preview"
LOG_PATH = BASE_DIR / "send_emails.log"

SENDER_EMAIL = (os.getenv("GMAIL") or os.getenv("SENDER_EMAIL") or "").strip()
APP_PASSWORD = (os.getenv("PASS") or os.getenv("APP_PASSWORD") or "").strip().replace(" ", "")
SMTP_EHLO_NAME = "localhost.localdomain"

# CSV columns (0-indexed): B = email, D = competition track.
COL_EMAIL = 1
COL_TRACK = 3

SEND_STATUS_HEADERS = ("send_status", "sent")
SEND_STATUS_SENT = "sent"
SEND_STATUS_ERROR = "error"
SEND_STATUS_SKIPPED = "skipped"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(LOG_PATH, encoding="utf-8")],
)
logger = logging.getLogger(__name__)


def build_email_for_row(row):
    """Return recipient, normalized track, subject, HTML, and plain text."""
    if len(row) <= max(COL_EMAIL, COL_TRACK):
        raise ValueError("row does not contain columns B (email) and D (track)")

    email = row[COL_EMAIL].strip()
    if not email:
        raise ValueError("email address in column B is blank")

    track = normalize_track(row[COL_TRACK])
    subject, html, plain_text = build_challenge_email(track)
    return email, track, subject, html, plain_text


def _preview_html(html, track):
    """Replace CID image references so previews display as standalone HTML."""
    key = normalize_track(track)
    images = (
        (HEADER_CID, HEADER_PATH),
        (OPENCHAT_CID, TRACKS[key]["openchat_path"]),
    )
    for content_id, path in images:
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        html = html.replace(
            f"cid:{content_id}", f"data:image/jpeg;base64,{encoded}"
        )
    return html


def send_email(server, to_email, track, subject, html, plain_text):
    """Send one message with a plain-text alternative and inline track images."""
    msg = MIMEMultipart("related")
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email
    msg["Subject"] = subject

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(plain_text, "plain", "utf-8"))
    alt.attach(MIMEText(html, "html", "utf-8"))
    msg.attach(alt)
    attach_inline_images(msg, track)

    try:
        server.sendmail(SENDER_EMAIL, to_email, msg.as_string())
    except smtplib.SMTPRecipientsRefused as e:
        logger.error("Recipient refused for %s: %s", to_email, e)
        return False

    logger.info("Sent to %s (%s)", to_email, track)
    return True


def _read_csv(path):
    """Read the CSV and find or add a send_status column."""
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
    """Connect using Gmail STARTTLS on 587, then SSL on 465 as a fallback."""
    server = None
    ehlo_code = None
    ehlo_response = None
    try:
        server = smtplib.SMTP(
            "smtp.gmail.com", 587, local_hostname=SMTP_EHLO_NAME, timeout=25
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
            "Gmail SMTP on port 587 failed (%s; peer=%s; EHLO code=%s; "
            "response=%r); trying SSL on port 465.",
            starttls_error,
            peer,
            ehlo_code,
            _smtp_response_text(ehlo_response),
        )

    try:
        server = smtplib.SMTP_SSL(
            "smtp.gmail.com",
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
                "Connected to smtp.gmail.com:465, but the server did not "
                f"advertise SMTP AUTH (peer={peer}; EHLO code={ehlo_code}; "
                f"response={_smtp_response_text(ehlo_response)!r}; "
                f"extensions={features}). "
                "Check the SMTP host and whether a proxy, antivirus, VPN, or "
                "network firewall is intercepting SMTP traffic."
            )
        return server
    except (OSError, smtplib.SMTPException) as ssl_error:
        if server is not None:
            server.close()
        raise RuntimeError(
            "Could not connect to Gmail SMTP: port 587 (STARTTLS) failed "
            f"with {starttls_error}; port 465 (SSL) failed with {ssl_error}. "
            f"Port 587 EHLO response was {_smtp_response_text(ehlo_response)!r}."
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

        # Live in-place countdown on terminal every second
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


def run(csv_path=None, preview=False, at_time=None):
    """Preview or send every row that is not already sent or skipped."""
    if at_time:
        wait_until(at_time)

    target_csv = Path(csv_path) if csv_path else DEFAULT_CSV_PATH
    logger.info("Using CSV: %s", target_csv)
    header, rows, status_col = _read_csv(target_csv)

    if preview:
        PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
        for index, row in enumerate(rows, start=1):
            try:
                email, track, _subject, html, _plain_text = build_email_for_row(row)
            except ValueError as exc:
                logger.error("Preview skipped for CSV row %s: %s", index + 1, exc)
                continue
            safe_email = re.sub(r'[<>:"/\\|?*]', '_', email.strip())
            out_path = PREVIEW_DIR / f"{track}_{index:02d}_{safe_email}.html"
            out_path.write_text(_preview_html(html, track), encoding="utf-8")
            logger.info("Wrote preview for %s -> %s", email, out_path)
        return

    pending = [
        row for row in rows
        if row[status_col] not in (SEND_STATUS_SENT, SEND_STATUS_SKIPPED)
    ]
    if not pending:
        logger.info("Nothing to do - every row is already marked sent or skipped.")
        return

    if not SENDER_EMAIL or not APP_PASSWORD:
        raise RuntimeError(
            "Set GMAIL (or SENDER_EMAIL) and PASS (or APP_PASSWORD) in .env before sending emails."
        )

    context = ssl.create_default_context()
    server = _connect_smtp(context)
    try:
        server.login(SENDER_EMAIL, APP_PASSWORD)

        for index, row in enumerate(pending, start=1):
            try:
                email, track, subject, html, plain_text = build_email_for_row(row)
            except ValueError as exc:
                logger.error("Skipping CSV row %s: %s", index + 1, exc)
                row[status_col] = SEND_STATUS_ERROR
                _write_csv(target_csv, header, rows)
                continue

            try:
                ok = send_email(server, email, track, subject, html, plain_text)
            except OSError as exc:
                logger.error(
                    "Stopping - SMTP session broken (%s); remaining rows are unchanged.",
                    exc,
                )
                break

            row[status_col] = SEND_STATUS_SENT if ok else SEND_STATUS_ERROR
            _write_csv(target_csv, header, rows)
            time.sleep(1)
    finally:
        try:
            server.quit()
        except (OSError, smtplib.SMTPException):
            server.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Send CU-TU Biztania Camp 2026 challenge emails.")
    parser.add_argument("--preview", action="store_true", help="Generate previews without sending")
    parser.add_argument("--csv", type=Path, default=None, help="Path to CSV file (defaults to official responses CSV)")
    parser.add_argument("--at", dest="at_time", type=str, default=None, help="Schedule run time today in HH:MM format (e.g. 18:00)")
    args = parser.parse_args()

    run(csv_path=args.csv, preview=args.preview, at_time=args.at_time)
