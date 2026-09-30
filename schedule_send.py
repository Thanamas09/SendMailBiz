"""Python Email Scheduler for CU-TU Biztania Camp 2026.

Run directly in Python:
    python schedule_send.py
Or specify another time:
    python schedule_send.py 18:00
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
    target_time = "18:00"
    if len(sys.argv) > 1 and not sys.argv[1].startswith("-"):
        target_time = sys.argv[1].strip()

    print("=" * 65)
    print("  CU-TU Biztania Camp 2026 - Python Email Scheduler")
    print(f"  Target Run Time: {target_time} (Today)")
    print("=" * 65)
    print("Python countdown running... Press Ctrl + C to cancel at any time.\n")

    try:
        run(at_time=target_time)
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Scheduler cancelled by user. No emails were sent.")
    except Exception as exc:
        print(f"\n\n[ERROR] An error occurred: {exc}")


if __name__ == "__main__":
    main()
