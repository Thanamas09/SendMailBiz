"""Preview or send a single certificate email to an explicit test address."""

import argparse
import csv
from email.utils import formataddr
from pathlib import Path
import re
import ssl


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--row", required=True, type=int, help="CSV row, including header")
    parser.add_argument("--test-to", required=True, help="Single test recipient")
    parser.add_argument("--send", action="store_true", help="Send the test via project SMTP")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", args.test_to):
        parser.error("--test-to must be one email address")

    project = Path(__file__).resolve().parent
    with (project / "Export.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    if not 2 <= args.row <= len(rows) + 1:
        parser.error(f"--row must be from 2 to {len(rows) + 1}")

    from send_certificate_batch import certificate_messages

    address = (rows[args.row - 2]["Email"] or "").strip().casefold()
    if not address:
        parser.error(f"Missing email on certificate row {args.row}")
    selected = [row for row in rows if (row["Email"] or "").strip().casefold() == address]
    message = certificate_messages(selected, project / "certificates", args.test_to)[args.test_to.casefold()]
    filenames = ", ".join(part.get_filename() for part in message.iter_attachments())
    print(f"Row {args.row} | To: {args.test_to} | PDF: {filenames}")
    if not args.send:
        print(message.get_body().get_content())
        return

    from send_emails import APP_PASSWORD, FROM_EMAIL, FROM_NAME, SENDER_EMAIL, _connect_smtp

    if not (SENDER_EMAIL and APP_PASSWORD and FROM_EMAIL):
        parser.error("Configure the sender email and app password in the project's .env")
    message["From"] = formataddr((FROM_NAME, FROM_EMAIL))
    with _connect_smtp(ssl.create_default_context()) as server:
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(message, from_addr=FROM_EMAIL, to_addrs=[args.test_to])
    print("Test message accepted by SMTP.")


if __name__ == "__main__":
    main()
