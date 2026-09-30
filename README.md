# CU-TU Biztania Camp 2026 - Email Sender System

ระบบส่งอีเมลอัตโนมัติสำหรับแจ้งรายละเอียดโจทย์การแข่งขันรอบ Qualifying Round ของค่าย **CU-TU Biztania Camp 2026** โดยสามารถจำแนกสายการแข่งขัน (Engineering Track vs Business Track) จากไฟล์ CSV พร้อมผูกลิงก์ Competition Booklet, LINE OpenChat และกำหนดส่งงานอย่างถูกต้อง

---

## 🛠️ โครงสร้างโปรเจกต์

- `send_emails.py`: สคริปต์หลักในการอ่านข้อมูลจาก CSV, สร้างพรีวิว, เชื่อมต่อ Gmail SMTP และส่งอีเมลจริง
- `challenge_email_template.py`: แม่แบบอีเมล HTML + Plain text ที่ออกแบบให้รองรับทุกอุปกรณ์ (Responsive & Mobile-friendly)
- `schedule_send.py`: สคริปต์ตั้งเวลานับถอยหลังเพื่อส่งอีเมลอัตโนมัติตามเวลาที่กำหนด (Pure Python)
- `Header.jpg`: แบนเนอร์หัวอีเมล
- `Openchat_*.jpg`: รูปภาพ OpenChat ประจำ Track
- `.env.example`: ตัวอย่างการตั้งค่า credentials สำหรับ Gmail

---

## 🚀 การติดตั้งและตั้งค่า

1. ติดตั้ง dependencies:
   ```bash
   pip install python-dotenv
   ```

2. สร้างไฟล์ `.env` จาก `.env.example`:
   ```bash
   cp .env.example .env
   ```
   จากนั้นแก้ไขข้อมูลบัญชี Gmail ใน `.env`:
   ```env
   GMAIL=your_email@gmail.com
   PASS=your_16_character_app_password
   ```

---

## 📖 วิธีการใช้งาน

### 1. โหมดดูตัวอย่าง (Preview)
สร้างไฟล์พรีวิว HTML ลงในโฟลเดอร์ `preview/` โดยไม่ส่งอีเมลจริง:
```bash
python send_emails.py --preview
```

### 2. โหมดส่งอีเมลทันที (Send Immediately)
```bash
python send_emails.py
```
*ระบบจะทยอยส่งอีเมลและบันทึกสถานะ `sent` ในคอลัมน์สุดท้ายของไฟล์ CSV ทันที*

### 3. โหมดตั้งเวลาส่ง (Scheduled Send)
ตั้งเวลานับถอยหลังและเริ่มส่งอัตโนมัติเมื่อถึงเวลาที่กำหนด (เช่น 18:00 น.):
```bash
python schedule_send.py
# หรือระบุเวลาที่ต้องการ
python schedule_send.py 18:00
```
หรือใช้ผ่านคำสั่งหลัก:
```bash
python send_emails.py --at 18:00
```
