# CU-TU Biztania Camp 2026 - Email Sender System

ระบบส่งอีเมลอัตโนมัติสำหรับค่าย **CU-TU Biztania Camp 2026** รองรับการอ่านข้อมูลผู้เข้าแข่งขันจากไฟล์ CSV, สร้างไฟล์ HTML Preview เพื่อตรวจสอบก่อนส่งจริง, ส่งอีเมลผ่าน Gmail SMTP, ตั้งเวลาส่งล่วงหน้า และบันทึกสถานะการส่ง (`sent` / `skipped` / `error`) กลับลงไฟล์ CSV อัตโนมัติ

---

## โครงสร้างไฟล์ในโปรเจกต์

| ไฟล์ | หน้าที่ |
| --- | --- |
| `send_emails.py` | สคริปต์หลักสำหรับอ่าน CSV, สร้าง Preview และส่งอีเมลผ่าน SMTP |
| `schedule_send.py` | สคริปต์ตั้งเวลานับถอยหลังเพื่อส่งอีเมลอัตโนมัติ (เช่น `18:00`) |
| `finalist_email_template.py` | ตัวอย่างเทมเพลตอีเมลรอบ Final (HTML + Plain Text + รูปภาพ Inline CID) |
| `challenge_email_template.py` | ตัวอย่างเทมเพลตอีเมลรอบ Challenge |
| `render_challenge_email_previews.js` | สคริปต์สร้าง Preview (ของรอบ Challenge) |
| `Header.jpg` | รูปแบนเนอร์หัวอีเมล Biztania Camp 2026 |
| `Openchat.jpg` | รูป QR Code LINE OpenChat (ตัวอย่างสำหรับแนบในอีเมล) |
| `.env.example` | ไฟล์ตัวอย่างการตั้งค่า SMTP (ห้ามใส่รหัสผ่านจริงในไฟล์นี้) |
| `requirements.txt` | รายการ Python packages ที่ต้องติดตั้ง |
| `.gitignore` | รายการไฟล์ที่ไม่ให้ขึ้น Git (`.env`, `*.csv`, `preview/`, `*.log` ฯลฯ) |

---

## การติดตั้งและตั้งค่าเริ่มต้น

1. **ติดตั้ง Python Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **สร้างไฟล์ `.env` จาก `.env.example`**
   คัดลอก `.env.example` แล้วเปลี่ยนชื่อเป็น `.env` จากนั้นกรอกข้อมูลบัญชี SMTP ที่ใช้ส่งจริง:
   ```env
   GMAIL=your_gmail@gmail.com
   PASS=your_16_digit_app_password
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   FROM_NAME=CU-TU Biztania Camp 2026
   ```

---

## วิธีการใช้งานพื้นฐาน

> ระบบบังคับระบุชื่อไฟล์ CSV ทุกครั้งเพื่อป้องกันการส่งผิดไฟล์

### 1. สร้าง Preview เพื่อตรวจสอบก่อนส่งจริง (ไม่ส่งอีเมล)
```bash
python send_emails.py "ชื่อไฟล์.csv" --preview
```
ไฟล์ตัวอย่าง `.html` จะถูกสร้างในโฟลเดอร์ `preview/` สามารถดับเบิลคลิกเปิดดูในเบราว์เซอร์ได้ทันที

### 2. ส่งอีเมลทันที
```bash
python send_emails.py "ชื่อไฟล์.csv"
```
ระบบจะบันทึกสถานะ `sent` ลงในคอลัมน์ `send_status` ของไฟล์ CSV อัตโนมัติ (หากรันซ้ำ แถวที่ส่งแล้วจะถูกข้ามโดยอัตโนมัติ)

### 3. ตั้งเวลาส่งล่วงหน้า
```bash
python schedule_send.py "ชื่อไฟล์.csv" 18:00
# หรือ
python send_emails.py "ชื่อไฟล์.csv" --at 18:00
```

### 4. ตรวจและส่งอีเมลทดสอบจาก CSV ทีละแถว

รันจาก Terminal ในโฟลเดอร์ `SendMailBiz` เปลี่ยน `--row 4` เป็นเลขแถวใน `Export.csv` โดยนับหัวตารางเป็นแถว 1 และใส่อีเมลทดสอบของคุณใน `--test-to` หากอีเมลใน CSV เดียวกันมีหลายรายการ ระบบจะรวมเกียรติบัตรไว้ในฉบับเดียว

**ดูพรีวิวใน Terminal โดยยังไม่ส่ง**

```powershell
python -X utf8 .\test_certificate_email.py --row 4 --test-to "tbbbossmath@gmail.com"
```

**ส่งทดสอบจริงไปยังอีเมลที่ระบุใน `--test-to`**

```powershell
python -X utf8 .\test_certificate_email.py --row 4 --test-to "tbbbossmath@gmail.com" --send
```
