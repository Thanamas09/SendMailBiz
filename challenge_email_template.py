import os
from email.mime.image import MIMEImage
from pathlib import Path


ASSET_DIR = Path(__file__).resolve().parent
HEADER_PATH = ASSET_DIR / "Header.jpg"

# Hosted Header Image URL on Google Drive CDN to keep email size ultra-lightweight (~17KB instead of 200KB)
HEADER_IMAGE_URL = (
    os.getenv("HEADER_IMAGE_URL") or "https://lh3.googleusercontent.com/d/1FBh9Q3GluIAhx2hle64LGkWYoD6wjm2r"
).strip()

SUBJECT = "CU-TU Biztania Camp 2026: รายละเอียดการแข่งขันรอบ Qualifying Round"
SUBMISSION_URL = "https://forms.gle/RQF6mpbB3k8cjgc2A"
DEADLINE_TEXT = "7 ตุลาคม 2569 เวลา 23.59 น."
INSTAGRAM_URL = "https://www.instagram.com/biztaniacamp/"

TRACKS = {
    "engineer": {
        "label": "Engineering Track",
        "booklet_label": "Competition Booklet (Engineering Track)",
        "booklet_url": "https://drive.google.com/drive/folders/1IvKvwcqC-VjgS7RHfOk6sf0po_LnzAmv?usp=drive_link",
        "accent": "#9b1c2c",
        "openchat_path": ASSET_DIR / "Openchat_Engineer_Track.jpg",
        "openchat_name": "Biztania (CU Engineering Track)",
        "openchat_url": "https://line.me/ti/g2/TVPV01BR6_ZrJjhURLhiAtmW6EWw0QDx6uau3A?utm_source=invitation&utm_medium=link_copy&utm_campaign=default",
    },
    "business": {
        "label": "Business Track",
        "booklet_label": "Competition Booklet (Business Track)",
        "booklet_url": "https://drive.google.com/drive/folders/1Uh4x-f1C-sG7Kfl8Xqrq7mUVit_Bco2O?usp=drive_link",
        "accent": "#173d70",
        "openchat_path": ASSET_DIR / "Openchat_Business_Track.jpg",
        "openchat_name": "Biztania (TU Business Track)",
        "openchat_url": "https://line.me/ti/g2/VLONafzBn4H1nItlGNDRYM_8WLumUvkiWLrPLw?utm_source=invitation&utm_medium=link_copy&utm_campaign=default",
    },
}

HEADER_CID = "biztania_header"
OPENCHAT_CID = "track_openchat"


def normalize_track(track):
    """Map a CSV column D value to ``engineer`` or ``business``."""
    value = str(track).strip().casefold()
    if "engineer" in value:
        return "engineer"
    if "business" in value:
        return "business"
    raise ValueError(f"Unknown competition track: {track!r}")


def build_challenge_email(track):
    """Return ``(subject, html, plain_text)`` for one competition track."""
    key = normalize_track(track)
    spec = TRACKS[key]
    label = spec["label"]
    accent = spec["accent"]
    booklet_label = spec["booklet_label"]
    booklet_url = spec["booklet_url"]
    openchat_url = spec["openchat_url"]
    openchat_name = spec["openchat_name"]
    openchat_href = openchat_url.replace("&", "&amp;")
    header_img_src = HEADER_IMAGE_URL if HEADER_IMAGE_URL else f"cid:{HEADER_CID}"

    subject = SUBJECT
    html = f'''<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="x-apple-disable-message-reformatting">
  <title>{subject}</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f3f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'TH Sarabun New',Helvetica,Arial,sans-serif;color:#172b3a;-webkit-font-smoothing:antialiased;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;mso-hide:all;">
    CU-TU Biztania Camp 2026: รายละเอียดการแข่งขันรอบ Qualifying Round ({label})
  </div>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#f1f3f6;">
    <tr>
      <td align="center" style="padding:28px 12px;">
        <table role="presentation" width="640" cellspacing="0" cellpadding="0" border="0" style="width:100%;max-width:640px;background-color:#ffffff;border-radius:12px;overflow:hidden;box-shadow:0 4px 16px rgba(0,0,0,0.06);border:1px solid #e2e8f0;">
          <tr>
            <td style="padding:0;line-height:0;">
              <img src="{header_img_src}" width="640" alt="CU-TU Biztania Camp 2026" style="display:block;width:100%;max-width:640px;height:auto;border:0;">
            </td>
          </tr>
          <tr>
            <td style="padding:32px 34px 20px;">
              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin-bottom:16px;">
                <tr>
                  <td style="background-color:{accent};border-radius:20px;padding:6px 14px;">
                    <span style="color:#ffffff;font-size:13px;font-weight:700;letter-spacing:0.4px;">{label}</span>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 16px;font-size:16px;line-height:1.8;color:#0f172a;font-weight:700;">
                เรียน ผู้เข้าร่วมการแข่งขัน CU-TU Biztania Camp 2026
              </p>

              <p style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;">
                ขอขอบคุณสำหรับความสนใจและการสมัครเข้าร่วมการแข่งขัน <strong>CU-TU Biztania Camp 2026</strong>
              </p>

              <p style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;">
                ขณะนี้<span style="white-space:nowrap;">การแข่งขัน</span>ในรอบ <strong>Qualifying Round</strong> ได้เริ่มต้นขึ้น<span style="white-space:nowrap;">อย่างเป็นทางการ</span> <span style="white-space:nowrap;">โดยคณะผู้จัด</span><span style="white-space:nowrap;">ได้จัดเตรียม</span> <strong>Competition Booklet</strong> ซึ่งประกอบด้วยรายละเอียดเกี่ยวกับ<span style="white-space:nowrap;">โจทย์การแข่งขัน,</span> <span style="white-space:nowrap;">ข้อกำหนด</span>ของแต่ละ Track, <span style="white-space:nowrap;">รูปแบบการส่งผลงาน,</span> <span style="white-space:nowrap;">เกณฑ์การตัดสิน,</span> กำหนดการ และ<span style="white-space:nowrap;">ข้อมูลสำคัญอื่น ๆ</span>
              </p>

              <p style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;">
                ขอให้ผู้เข้าแข่งขันศึกษารายละเอียดภายใน Competition Booklet อย่างละเอียดก่อน <span style="white-space:nowrap;">ดำเนินการจัดทำผลงาน</span>
              </p>

              <p style="margin:0 0 20px;font-size:15px;line-height:1.8;color:#334155;">
                ผู้เข้าแข่งขันสามารถส่งผลงานผ่าน <strong>Submission Form</strong> ตามลิงก์ด้านล่าง
              </p>

              <!-- Action Links Box -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 22px;background-color:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
                <tr>
                  <td style="padding:18px 20px;">
                    <!-- Booklet Link -->
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td>
                          <p style="margin:0 0 6px;font-size:15px;line-height:1.5;color:#0f172a;font-weight:700;">
                            📄 {booklet_label}:
                          </p>
                          <a href="{booklet_url}" target="_blank" style="font-size:14px;line-height:1.6;color:#2563eb;text-decoration:underline;word-break:break-all;">{booklet_url}</a>
                        </td>
                      </tr>
                    </table>

                    <div style="border-top:1px solid #e2e8f0;margin:14px 0 16px;"></div>

                    <!-- Submission Form Link -->
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td>
                          <p style="margin:0 0 6px;font-size:15px;line-height:1.5;color:#0f172a;font-weight:700;">
                            📝 Submission Form:
                          </p>
                          <a href="{SUBMISSION_URL}" target="_blank" style="font-size:14px;line-height:1.6;color:#2563eb;text-decoration:underline;word-break:break-all;">{SUBMISSION_URL}</a>
                        </td>
                      </tr>
                    </table>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;">
                กรุณาตรวจสอบให้แน่ใจว่าผลงานเป็นไปตาม<span style="white-space:nowrap;">ข้อกำหนด</span>ที่ระบุไว้ และส่งผลงานผ่าน Submission Form ภายในระยะเวลาที่กำหนด
              </p>

              <!-- Deadline Box -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 20px;background-color:#fff5f5;border:1px solid #feb2b2;border-left:5px solid #e53e3e;border-radius:8px;">
                <tr>
                  <td style="padding:14px 18px;">
                    <span style="font-size:15px;line-height:1.6;color:#9b1c1c;font-weight:700;">
                      ⏰ กำหนดส่งผลงาน: {DEADLINE_TEXT}
                    </span>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 8px;font-size:15px;line-height:1.8;color:#334155;">
                หากมีข้อสงสัยเกี่ยวกับโจทย์การแข่งขันหรือรายละเอียดการส่งผลงาน สามารถติดต่อสอบถาม<span style="white-space:nowrap;">คณะผู้จัด</span>ได้ผ่านช่องทางต่อไปนี้
              </p>

              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 22px;">
                <tr>
                  <td style="padding:0 0 4px;font-size:15px;line-height:1.5;color:#334155;">
                    <strong>IG:</strong> <a href="{INSTAGRAM_URL}" target="_blank" style="color:#2563eb;text-decoration:underline;">Biztaniacamp</a>
                  </td>
                </tr>
                <tr>
                  <td style="padding:0;font-size:15px;line-height:1.5;color:#334155;">
                    <strong>Openchat:</strong> <a href="{openchat_href}" target="_blank" style="color:#2563eb;text-decoration:underline;">{openchat_name}</a>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 24px;font-size:15px;line-height:1.8;color:#334155;">
                ขอให้ทุกท่านโชคดีกับการแข่งขัน และคณะผู้จัดหวังเป็นอย่างยิ่งว่าจะได้เห็นแนวคิดและผลงานจากผู้เข้าร่วมทุกทีม
              </p>

              <p style="margin:0 0 4px;font-size:15px;line-height:1.8;color:#334155;">
                ขอแสดงความนับถือ
              </p>
              <p style="margin:0;font-size:15px;line-height:1.8;color:#0f172a;font-weight:700;">
                คณะผู้จัดการแข่งขัน CU-TU Biztania Camp 2026
              </p>
            </td>
          </tr>
          <tr>
            <td style="padding:16px 34px;background-color:{accent};color:#ffffff;font-size:12px;line-height:1.6;">
              CU-TU Biztania Camp 2026<br>TBS TU x INTANIA CU
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>'''

    plain_text = (
        "เรียน ผู้เข้าร่วมการแข่งขัน CU-TU Biztania Camp 2026\n\n"
        "ขอขอบคุณสำหรับความสนใจและการสมัครเข้าร่วมการแข่งขัน CU-TU Biztania Camp 2026\n"
        "ขณะนี้การแข่งขันในรอบ Qualifying Round ได้เริ่มต้นขึ้นอย่างเป็นทางการ โดยคณะผู้จัดได้จัดเตรียม Competition Booklet ซึ่งประกอบด้วยรายละเอียดเกี่ยวกับโจทย์การแข่งขัน, ข้อกำหนดของแต่ละ Track, รูปแบบการส่งผลงาน, เกณฑ์การตัดสิน, กำหนดการ และข้อมูลสำคัญอื่น ๆ\n"
        "ขอให้ผู้เข้าแข่งขันศึกษารายละเอียดภายใน Competition Booklet อย่างละเอียดก่อนดำเนินการจัดทำผลงาน\n"
        "ผู้เข้าแข่งขันสามารถส่งผลงานผ่าน Submission Form ตามลิงก์ด้านล่าง\n\n"
        f"{booklet_label}: {booklet_url}\n"
        f"Submission Form: {SUBMISSION_URL}\n\n"
        "กรุณาตรวจสอบให้แน่ใจว่าผลงานเป็นไปตามข้อกำหนดที่ระบุไว้ และส่งผลงานผ่าน Submission Form ภายในระยะเวลาที่กำหนด\n"
        f"กำหนดส่งผลงาน: {DEADLINE_TEXT}\n\n"
        "หากมีข้อสงสัยเกี่ยวกับโจทย์การแข่งขันหรือรายละเอียดการส่งผลงาน สามารถติดต่อสอบถามคณะผู้จัดได้ผ่านช่องทางต่อไปนี้\n"
        f"IG: Biztaniacamp ({INSTAGRAM_URL})\n"
        f"Openchat: {openchat_name} ({openchat_url})\n\n"
        "ขอให้ทุกท่านโชคดีกับการแข่งขัน และคณะผู้จัดหวังเป็นอย่างยิ่งว่าจะได้เห็นแนวคิดและผลงานจากผู้เข้าร่วมทุกทีม\n\n"
        "ขอแสดงความนับถือ\n"
        "คณะผู้จัดการแข่งขัน CU-TU Biztania Camp 2026"
    )
    return subject, html, plain_text


def attach_inline_images(message, track=None):
    """Attach the shared header image only if not using a hosted URL."""
    if HEADER_IMAGE_URL:
        # Using hosted URL to keep email size ultra-lightweight (~8KB instead of 200KB)
        return
    with HEADER_PATH.open("rb") as image_file:
        image = MIMEImage(image_file.read(), _subtype="jpeg")
    image.add_header("Content-ID", f"<{HEADER_CID}>")
    image.add_header("Content-Disposition", "inline", filename="Header.jpg")
    message.attach(image)
