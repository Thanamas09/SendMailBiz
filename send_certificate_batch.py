"""Preview or send the verified Biztania certificate drafts using project SMTP."""

import argparse
import csv
from email.message import EmailMessage
from email import policy
from email.parser import BytesParser
from email.utils import formataddr, formatdate, make_msgid
from html import escape
from pathlib import Path
import re
import sqlite3
import ssl
import unicodedata
from zipfile import ZipFile


CERTIFICATE_COLUMNS = {"ทีม", "ชื่อ-สกุล", "Email", "ประเภทรางวัล", "ประเภทการแข่งขัน"}
SUBJECT = "เกียรติบัตร CU-TU Biztania Camp 2026"


def read_certificate_roster(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if CERTIFICATE_COLUMNS.issubset(reader.fieldnames or ()):
            return list(reader)
    return None


def filename_key(filename):
    return unicodedata.normalize("NFC", filename.strip()).replace("’", "'").casefold()


def certificate_messages(rows, pdf_dir, test_to=None):
    if not rows:
        raise ValueError("Certificate roster has no data rows.")
    files = {}
    for path in pdf_dir.glob("*.pdf"):
        key = filename_key(path.name)
        if path.is_file() and key in files:
            raise ValueError(f"Ambiguous certificate filename: {path.name}")
        if path.is_file():
            files[key] = path

    grouped = {}
    for row in rows:
        address, team, name, award, track = (
            (row[column] or "").strip()
            for column in ("Email", "ทีม", "ชื่อ-สกุล", "ประเภทรางวัล", "ประเภทการแข่งขัน")
        )
        recipient = (test_to or address).casefold()
        if not re.fullmatch(r"[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+", recipient, re.ASCII):
            raise ValueError(f"Invalid certificate address for team {team!r}")
        if not all((team, name, award)):
            raise ValueError(f"Incomplete certificate row for team {team!r}")
        filename = f"{team}.pdf" if award == "เข้าร่วมการแข่งขัน" else f"[{award}] {team}.pdf"
        path = files.get(filename_key(filename))
        if path is None:
            raise ValueError(f"Missing certificate: {filename}")
        teams, details, attachments = grouped.setdefault(recipient, ({}, {}, {}))
        teams[team] = None
        label = f"{award} - {name}" if award == "รางวัล Best Speaker" else award
        track_text = f" ({track})" if track and track != "-" else ""
        details[f"• {label}{track_text} - ทีม {team}"] = None
        attachments[path] = None

    drafts = {}
    for recipient, (teams, details, attachments) in grouped.items():
        message = EmailMessage()
        message["To"] = recipient
        message["Subject"] = f"[TEST] {SUBJECT}" if test_to else SUBJECT
        message.set_content(
            f"เรียน ทีม {' และทีม '.join(teams)}\n\n"
            "ขอบคุณที่ร่วมเป็นส่วนหนึ่งของการแข่งขัน CU-TU Biztania Camp 2026 "
            "คณะผู้จัดขอส่งเกียรติบัตรตามรายการด้านล่างในรูปแบบไฟล์แนบมากับอีเมลฉบับนี้\n\n"
            + "\n".join(details)
            + "\n\nขอแสดงความนับถือ\nคณะผู้จัดการแข่งขัน CU-TU Biztania Camp 2026\n"
        )
        for path in attachments:
            pdf = path.read_bytes()
            if not pdf.startswith(b"%PDF-"):
                raise ValueError(f"Invalid PDF: {path.name}")
            message.add_attachment(pdf, maintype="application", subtype="pdf", filename=path.name)
        drafts[recipient] = message
    return drafts


def write_certificate_previews(drafts, preview_dir):
    preview_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for recipient, message in drafts.items():
        attachments = ", ".join(part.get_filename() for part in message.iter_attachments())
        body = escape(message.get_body().get_content())
        rows.append(
            f"<details><summary>{escape(recipient)} — {escape(attachments)}</summary>"
            f"<pre>{body}</pre></details>"
        )
    output = preview_dir / "index.html"
    output.write_text(
        '<!doctype html><html lang="th"><meta charset="utf-8">'
        "<title>พรีวิวอีเมลเกียรติบัตร</title>"
        "<style>body{font:16px system-ui;margin:2rem}details{margin:0.8rem 0}"
        "pre{white-space:pre-wrap;font:inherit}</style>"
        f"<h1>พรีวิวอีเมลเกียรติบัตร ({len(drafts)} ฉบับ)</h1>" + "".join(rows),
        encoding="utf-8",
    )
    return output


def load_drafts(path):
    drafts = {}
    with ZipFile(path) as archive:
        for entry in archive.infolist():
            if entry.is_dir() or not entry.filename.endswith(".eml"):
                continue
            message = BytesParser(policy=policy.default).parsebytes(archive.read(entry))
            recipients = message.get_all("To", [])
            if len(recipients) != 1 or len(recipients[0].addresses) != 1:
                raise ValueError(f"Expected one recipient in {entry.filename}")
            address = recipients[0].addresses[0]
            recipient = address.addr_spec.casefold()
            if not address.username or not address.domain or recipient in drafts:
                raise ValueError(f"Invalid or duplicate recipient in {entry.filename}")
            if (message["X-Unsent"] != "1" or not message.get_body()
                    or message["Subject"] != SUBJECT):
                raise ValueError(f"Unexpected draft in {entry.filename}")
            attachments = list(message.iter_attachments())
            if not attachments or any(
                part.get_content_type() != "application/pdf"
                or not part.get_filename()
                or not part.get_payload(decode=True).startswith(b"%PDF-")
                for part in attachments
            ):
                raise ValueError(f"Missing or invalid certificate in {entry.filename}")
            drafts[recipient] = message
    if not drafts:
        raise ValueError("The ZIP contains no certificate drafts.")
    return drafts


def send_pending(drafts, ledger_path):
    from send_emails import APP_PASSWORD, FROM_EMAIL, FROM_NAME, SENDER_EMAIL, _connect_smtp

    if not (SENDER_EMAIL and APP_PASSWORD and FROM_EMAIL):
        raise ValueError("Configure the sender email and app password in the project's .env.")
    ledger = sqlite3.connect(ledger_path, timeout=1)
    try:
        ledger.execute("CREATE TABLE IF NOT EXISTS deliveries (recipient TEXT PRIMARY KEY, status TEXT NOT NULL)")
        existing = dict(ledger.execute("SELECT recipient, status FROM deliveries"))
        uncertain = [address for address in drafts if existing.get(address) == "pending"]
        if uncertain:
            raise ValueError("Check Gmail Sent before retrying an unconfirmed delivery: " + ", ".join(uncertain))
        candidates = [(address, message) for address, message in drafts.items() if address not in existing]
        if not candidates:
            print("All recipients already recorded as sent.")
            return
        with _connect_smtp(ssl.create_default_context()) as server:
            server.login(SENDER_EMAIL, APP_PASSWORD)
            for recipient, message in candidates:
                del message["X-Unsent"]
                for header in ("From", "Sender", "Date", "Message-ID", "Cc", "Bcc", "Reply-To"):
                    del message[header]
                message["From"] = formataddr((FROM_NAME, FROM_EMAIL))
                message["Date"] = formatdate(localtime=True)
                message["Message-ID"] = make_msgid(domain=FROM_EMAIL.rsplit("@", 1)[-1])
                reservation = ledger.execute(
                    "INSERT OR IGNORE INTO deliveries VALUES (?, 'pending')", (recipient,)
                )
                ledger.commit()
                if not reservation.rowcount:
                    raise ValueError(f"Delivery already claimed for {recipient}. Check the other run.")
                server.send_message(message, from_addr=FROM_EMAIL, to_addrs=[recipient])
                ledger.execute("UPDATE deliveries SET status = 'sent' WHERE recipient = ?", (recipient,))
                ledger.commit()
                print(f"SMTP accepted: {recipient}", flush=True)
    finally:
        ledger.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft_zip", type=Path)
    parser.add_argument("--preview", action="store_true", help="Show recipients and attachments")
    parser.add_argument("--send", action="store_true", help="Send each draft to its actual recipient")
    args = parser.parse_args()
    if args.preview and args.send:
        parser.error("Use either --preview or --send.")
    drafts = load_drafts(args.draft_zip)
    for recipient, message in drafts.items():
        filenames = ", ".join(part.get_filename() for part in message.iter_attachments())
        print(f"{recipient} | {filenames}")
    print(f"Recipients in ZIP: {len(drafts)}", flush=True)
    if args.send:
        ledger = Path(__file__).resolve().parent / "certificate_delivery_2026.sqlite3"
        send_pending(drafts, ledger)


if __name__ == "__main__":
    main()
