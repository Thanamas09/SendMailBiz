"""Python Email Scheduler for CU-TU Biztania Camp 2026.

Run with required CSV file:
    python schedule_send.py Test.csv
    python schedule_send.py Test.csv 18:00
    python schedule_send.py "แบบฟอร์มรับสมัครผู้เข้าแข่งขัน CU-TU Biztania Camp 2026 (Responses) - Edit (1).csv" 18:00
"""

import sys
from pathlib import Path

# Ensure UTF-8 output on Windows console
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from send_emails import run


def main():
    if len(sys.argv) < 2 or sys.argv[1].strip() in ("-h", "--help"):
        print("\n" + "=" * 65)
        print("❌ ข้อผิดพลาด: จำเป็นต้องระบุชื่อไฟล์ CSV ก่อนสั่งรัน")
        print("=" * 65)
        print("รูปแบบคำสั่ง:")
        print("  python schedule_send.py <ชื่อไฟล์ CSV> [เวลาส่ง HH:MM]")
        print("\nตัวอย่างการใช้งาน:")
        print("  1) ตั้งเวลาส่งไฟล์ Test ตอน 18:00 (เวลาเริ่มต้น):")
        print("     python schedule_send.py Test.csv")
        print("\n  2) ตั้งเวลาส่งไฟล์ Test โดยระบุเวลาเอง:")
        print("     python schedule_send.py Test.csv 18:30")
        print("\n  3) ตั้งเวลาส่งไฟล์จริงตอน 18:00 น.:")
        print('     python schedule_send.py "แบบฟอร์มรับสมัครผู้เข้าแข่งขัน CU-TU Biztania Camp 2026 (Responses) - Edit (1).csv" 18:00')
        print("=" * 65 + "\n")
        sys.exit(1)

    csv_arg = sys.argv[1].strip()
    csv_path = Path(csv_arg)
    if not csv_path.is_file():
        print(f"\n❌ ไม่พบไฟล์ CSV: '{csv_path}'")
        print("กรุณาตรวจสอบว่าพิมพ์ชื่อไฟล์ถูกต้อง หรือไฟล์อยู่ในโฟลเดอร์นี้หรือไม่\n")
        sys.exit(1)

    target_time = "18:00"
    if len(sys.argv) > 2 and not sys.argv[2].startswith("-"):
        target_time = sys.argv[2].strip()

    print("=" * 65)
    print("  CU-TU Biztania Camp 2026 - Python Email Scheduler")
    print(f"  Target CSV:      {csv_path.name}")
    print(f"  Target Run Time: {target_time} (Today)")
    print("=" * 65)
    print("Python countdown running... Press Ctrl + C to cancel at any time.\n")

    try:
        run(csv_path=csv_path, at_time=target_time)
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Scheduler cancelled by user. No emails were sent.")
    except Exception as exc:
        print(f"\n\n[ERROR] An error occurred: {exc}")


if __name__ == "__main__":
    main()
