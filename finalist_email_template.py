import base64
import os
import re
from email.mime.image import MIMEImage
from pathlib import Path


ASSET_DIR = Path(__file__).resolve().parent
HEADER_PATH = ASSET_DIR / "Header.jpg"
OPENCHAT_PATH = ASSET_DIR / "Openchat.jpg"

HEADER_CID = "biztania_header"
OPENCHAT_CID = "finalist_openchat"

# Hosted Image URLs (ใส่ลิงก์รูปภาพเพื่อให้โหลดจาก URL โดยตรง ไม่ต้องแนบไฟล์ส่งจากเครื่อง)
HEADER_IMAGE_URL = os.getenv("HEADER_IMAGE_URL", "https://files.catbox.moe/4560h5.jpg").strip()
OPENCHAT_IMAGE_URL = os.getenv("OPENCHAT_IMAGE_URL", "https://files.catbox.moe/k92paw.jpg").strip()

SUBJECT = "CU-TU Biztania Camp 2026: ประกาศผลผู้ผ่านการคัดเลือกรอบ Final และผลการจับคู่ทีม"
FORM_URL = "https://forms.gle/ZLE8NfDqzHxTWwg99"
OPENCHAT_URL = (
    "https://line.me/ti/g2/biGihbBDPpfbomyMuwgjBZDaVFf0bzCDUQwPug"
    "?utm_source=invitation&utm_medium=link_copy&utm_campaign=default"
)
INSTAGRAM_URL = "https://www.instagram.com/biztaniacamp/"
DEADLINE_TEXT = "13 ตุลาคม 2569 เวลา 23.59 น."

TRACKS = {
    "engineer": {
        "label": "Engineering Track",
        "full_name": "นิสิตคณะวิศวกรรมศาสตร์ จุฬาลงกรณ์มหาวิทยาลัย",
        "partner_label": "Business Track",
        "partner_full_name": "นักศึกษาคณะพาณิชยศาสตร์และการบัญชี มหาวิทยาลัยธรรมศาสตร์",
        "accent": "#9b1c2c",
    },
    "business": {
        "label": "Business Track",
        "full_name": "นักศึกษาคณะพาณิชยศาสตร์และการบัญชี มหาวิทยาลัยธรรมศาสตร์",
        "partner_label": "Engineering Track",
        "partner_full_name": "นิสิตคณะวิศวกรรมศาสตร์ จุฬาลงกรณ์มหาวิทยาลัย",
        "accent": "#173d70",
    },
}


def normalize_track(track):
    """Map a competition track string to 'engineer' or 'business'."""
    value = str(track).strip().casefold()
    if "engineer" in value or "วิศว" in value:
        return "engineer"
    if "business" in value or "พาณิชย์" in value or "บัญชี" in value:
        return "business"
    raise ValueError(f"Unknown competition track: {track!r}")


def _format_members_str(members):
    if not members:
        return ""
    if isinstance(members, str):
        members = [m.strip() for m in re.split(r"[,;\n]", members) if m.strip()]
    cleaned = [str(m).strip() for m in members if str(m).strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    return ", ".join(cleaned[:-1]) + " และ " + cleaned[-1]


def build_finalist_email(
    track,
    group="A",
    members=None,
    partner_track=None,
    partner_members=None,
    team_name=None,
    partner_team_name=None,
    partner_line_id=None,
    partner_contact_name=None,
):
    """Return (subject, html, plain_text) matching the exact visual style of the challenge email template."""
    key = normalize_track(track)
    spec = TRACKS[key]
    label = spec["label"]
    accent = spec["accent"]
    group_str = str(group).strip() if group else "-"

    openchat_href = OPENCHAT_URL.replace("&", "&amp;")
    form_href = FORM_URL.replace("&", "&amp;")

    members_str = _format_members_str(members)

    p_key = "business" if key == "engineer" else "engineer"
    p_spec = TRACKS[p_key]
    p_label = p_spec["label"]
    p_accent = p_spec["accent"]
    p_members_str = _format_members_str(partner_members)

    if partner_team_name:
        partner_team_display = partner_team_name
    else:
        partner_team_display = f"{p_label}"

    team_salutation = f" (ทีม {team_name})" if team_name else ""
    qualify_team_text = f"ทีม <strong>{team_name}</strong> " if team_name else "ทีมของท่าน "

    header_img_src = HEADER_IMAGE_URL if HEADER_IMAGE_URL else f"cid:{HEADER_CID}"
    openchat_img_src = OPENCHAT_IMAGE_URL if OPENCHAT_IMAGE_URL else f"cid:{OPENCHAT_CID}"

    html = f'''<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="x-apple-disable-message-reformatting">
  <title>{SUBJECT}</title>
</head>
<body style="margin:0;padding:0;background-color:#f1f3f6;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'TH Sarabun New',Helvetica,Arial,sans-serif;color:#172b3a;-webkit-font-smoothing:antialiased;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;color:transparent;mso-hide:all;">
    CU-TU Biztania Camp 2026: ประกาศผลผู้ผ่านการคัดเลือกรอบ Final และผลการจับคู่ทีม ({label})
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
                <span style="white-space:nowrap;">เรียน ผู้เข้าร่วมการแข่งขัน</span> <span style="white-space:nowrap;">CU-TU Biztania Camp 2026</span>{team_salutation}
              </p>

              <p style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;">
                <span style="white-space:nowrap;">ขณะนี้การคัดเลือก</span><span style="white-space:nowrap;">ในรอบ Qualifying Round</span> <span style="white-space:nowrap;">ได้สิ้นสุดลงแล้ว</span> <span style="white-space:nowrap;">โดยคณะผู้จัดขอแจ้งให้ทราบว่า</span> {qualify_team_text}<span style="white-space:nowrap;">ได้ผ่านการคัดเลือก</span> <span style="white-space:nowrap;">เข้าสู่รอบ Final</span> <span style="white-space:nowrap;">เป็นที่เรียบร้อยแล้ว</span>
              </p>

              <p style="margin:0 0 10px;font-size:15px;line-height:1.8;color:#334155;">
                <span style="white-space:nowrap;">ในการแข่งขันรอบ Final นี้</span> <span style="white-space:nowrap;">จะเป็นการร่วมมือกัน</span><span style="white-space:nowrap;">ระหว่างผู้เข้าแข่งขันจาก 2 ส่วน ได้แก่</span>
              </p>
              <ul style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;padding-left:24px;">
                <li><span style="white-space:nowrap;"><strong>Engineering Track</strong></span> <span style="white-space:nowrap;">(คณะวิศวกรรมศาสตร์</span> <span style="white-space:nowrap;">จุฬาลงกรณ์มหาวิทยาลัย)</span></li>
                <li><span style="white-space:nowrap;"><strong>Business Track</strong></span> <span style="white-space:nowrap;">(คณะพาณิชยศาสตร์</span><wbr><span style="white-space:nowrap;">และการบัญชี</span> <span style="white-space:nowrap;">มหาวิทยาลัยธรรมศาสตร์)</span></li>
              </ul>
              <p style="margin:0 0 14px;font-size:15px;line-height:1.8;color:#334155;">
                <span style="white-space:nowrap;">โดยคณะผู้จัดได้ดำเนินการ</span><span style="white-space:nowrap;">จับคู่ให้เรียบร้อยแล้ว</span> <span style="white-space:nowrap;">เพื่อให้รวมเป็นหนึ่งทีม</span> <span style="white-space:nowrap;">ในการร่วมสร้างสรรค์</span> <span style="white-space:nowrap;">และนำเสนอผลงาน</span><span style="white-space:nowrap;">รอบชิงชนะเลิศร่วมกัน</span>
              </p>

              <p style="margin:0 0 20px;font-size:15px;line-height:1.8;color:#334155;">
                <span style="white-space:nowrap;">ผู้เข้าแข่งขันสามารถ</span><span style="white-space:nowrap;">ตรวจสอบผลการจับคู่ทีม</span> <span style="white-space:nowrap;">และดำเนินการกรอกข้อมูล</span><span style="white-space:nowrap;">พร้อมเข้าร่วม OpenChat</span> <span style="white-space:nowrap;">ตามรายละเอียดด้านล่าง</span>
              </p>

              <!-- Action Links Box -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 22px;background-color:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
                <tr>
                  <td style="padding:18px 20px;">
                    
                    <!-- Team Pairing Box -->
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td>
                          <p style="margin:0 0 8px;font-size:15px;line-height:1.5;color:#0f172a;font-weight:700;">
                            <span style="white-space:nowrap;">🏆 ผลการจับคู่ทีม</span> <span style="white-space:nowrap;">รอบ Final:</span>
                          </p>
                          <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="font-size:14px;line-height:1.8;color:#334155;">
                            <tr>
                              <td style="padding:4px 8px 4px 0;width:115px;font-weight:700;color:#0f172a;white-space:nowrap;">1. ผลการจับคู่:</td>
                              <td style="padding:4px 0;font-weight:700;color:{accent};font-size:15px;">Team {group_str}</td>
                            </tr>
                            {f'''<tr>
                              <td style="padding:4px 8px 4px 0;font-weight:700;color:#0f172a;white-space:nowrap;">2. ชื่อทีมตัวเอง:</td>
                              <td style="padding:4px 0;font-weight:700;color:{accent};">{team_name}</td>
                            </tr>''' if team_name else f'''<tr>
                              <td style="padding:4px 8px 4px 0;font-weight:700;color:#0f172a;white-space:nowrap;">2. สายการแข่งขัน:</td>
                              <td style="padding:4px 0;">{label}</td>
                            </tr>'''}
                            <tr>
                              <td style="padding:4px 8px 4px 0;font-weight:700;color:#0f172a;vertical-align:top;white-space:nowrap;">3. ชื่อทีมของคู่:</td>
                              <td style="padding:4px 0;font-weight:700;color:{p_accent};">{partner_team_display}</td>
                            </tr>
                          </table>
                        </td>
                      </tr>
                    </table>

                    <div style="border-top:1px solid #e2e8f0;margin:14px 0 16px;"></div>

                    <!-- Form Link -->
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td>
                          <p style="margin:0 0 6px;font-size:15px;line-height:1.5;color:#0f172a;font-weight:700;">
                            <span style="white-space:nowrap;">📝 แบบฟอร์มเก็บข้อมูล</span><span style="white-space:nowrap;">ผู้ผ่านเข้ารอบ:</span>
                          </p>
                          <a href="{form_href}" target="_blank" style="font-size:14px;line-height:1.6;color:#2563eb;text-decoration:underline;word-break:break-all;">{FORM_URL}</a>
                        </td>
                      </tr>
                    </table>

                    <div style="border-top:1px solid #e2e8f0;margin:14px 0 16px;"></div>

                    <!-- OpenChat Link & QR Code -->
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0">
                      <tr>
                        <td>
                          <p style="margin:0 0 6px;font-size:15px;line-height:1.5;color:#0f172a;font-weight:700;">
                            <span style="white-space:nowrap;">💬 LINE OpenChat</span> <span style="white-space:nowrap;">(รอบ Final):</span>
                          </p>
                          <a href="{openchat_href}" target="_blank" style="font-size:14px;line-height:1.6;color:#2563eb;text-decoration:underline;">Biztania Camp 2026 (Final Round)</a>
                          
                          <!-- QR Code Image -->
                          <div style="text-align:center;padding-top:16px;">
                            <a href="{openchat_href}" target="_blank" style="text-decoration:none;display:inline-block;">
                              <img src="{openchat_img_src}" width="200" height="200" alt="LINE OpenChat QR Code" style="display:block;margin:0 auto;width:200px;height:200px;border-radius:10px;border:1px solid #e2e8f0;">
                            </a>
                          </div>
                        </td>
                      </tr>
                    </table>

                    </td>
                </tr>
              </table>

              <!-- Notice Box -->
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 20px;background-color:#fff5f5;border:1px solid #feb2b2;border-left:5px solid #e53e3e;border-radius:8px;">
                <tr>
                  <td style="padding:14px 18px;">
                    <span style="font-size:15px;line-height:1.6;color:#9b1c1c;font-weight:700;">
                      <span style="white-space:nowrap;">⏰ กำหนดปิดฟอร์มเก็บข้อมูล:</span> <span style="white-space:nowrap;">13 ตุลาคม 2569</span> <span style="white-space:nowrap;">เวลา 23.59 น.</span>
                    </span>
                  </td>
                </tr>
              </table>

              <p style="margin:0 0 8px;font-size:15px;line-height:1.8;color:#334155;">
                <span style="white-space:nowrap;">หากมีข้อสงสัย</span><span style="white-space:nowrap;">หรือต้องการสอบถาม</span><span style="white-space:nowrap;">รายละเอียดเพิ่มเติม</span> <span style="white-space:nowrap;">สามารถติดต่อคณะผู้จัดงาน</span><span style="white-space:nowrap;">ได้โดยตรงผ่านทาง</span>
              </p>

              <table role="presentation" cellspacing="0" cellpadding="0" border="0" style="margin:0 0 22px;">
                <tr>
                  <td style="padding:0;font-size:15px;line-height:1.5;color:#334155;">
                    <strong>IG:</strong> <a href="{INSTAGRAM_URL}" target="_blank" style="color:#2563eb;text-decoration:underline;">Biztaniacamp</a>
                  </td>
                </tr>
              </table>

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
        f"CU-TU Biztania Camp 2026: ประกาศผลผู้ผ่านการคัดเลือกรอบ Final และผลการจับคู่ทีม\n\n"
        f"เรียน ผู้เข้าร่วมการแข่งขัน CU-TU Biztania Camp 2026{team_salutation}\n\n"
        f"ขณะนี้การคัดเลือกในรอบ Qualifying Round ได้สิ้นสุดลงแล้ว โดยคณะผู้จัดขอแจ้งให้ทราบว่า {qualify_team_text.replace('<strong>', '').replace('</strong>', '')}ได้ผ่านการคัดเลือกเข้าสู่รอบ Final เป็นที่เรียบร้อยแล้ว\n\n"
        f"🏆 ผลการจับคู่ทีมรอบ Final:\n"
        f"1. ผลการจับคู่: Team {group_str}\n"
        + (f"2. ชื่อทีมตัวเอง: {team_name}\n" if team_name else f"2. สายการแข่งขัน: {label}\n")
        + f"3. ชื่อทีมของคู่: {partner_team_display}\n\n"
        + f"📝 แบบฟอร์มเก็บข้อมูลผู้ผ่านเข้ารอบ:\n{FORM_URL}\n\n"
        f"⏰ กำหนดปิดฟอร์มเก็บข้อมูล: {DEADLINE_TEXT}\n\n"
        f"💬 LINE OpenChat (รอบ Final):\n{OPENCHAT_URL}\n\n"
        f"หากมีข้อสงสัยเพิ่มเติม สามารถติดต่อคณะผู้จัดได้ผ่านทาง:\n"
        f"IG: Biztaniacamp ({INSTAGRAM_URL})\n\n"
        f"ขอแสดงความนับถือ\n"
        f"คณะผู้จัดการแข่งขัน CU-TU Biztania Camp 2026"
    )

    return SUBJECT, html, plain_text


def attach_inline_images(message):
    """Attach Header.jpg and Openchat.jpg as MIME inline attachments if not using hosted URLs."""
    if not HEADER_IMAGE_URL and HEADER_PATH.is_file():
        with HEADER_PATH.open("rb") as f:
            img_header = MIMEImage(f.read(), _subtype="jpeg")
        img_header.add_header("Content-ID", f"<{HEADER_CID}>")
        img_header.add_header("Content-Disposition", "inline", filename="Header.jpg")
        message.attach(img_header)

    if not OPENCHAT_IMAGE_URL and OPENCHAT_PATH.is_file():
        with OPENCHAT_PATH.open("rb") as f:
            img_openchat = MIMEImage(f.read(), _subtype="jpeg")
        img_openchat.add_header("Content-ID", f"<{OPENCHAT_CID}>")
        img_openchat.add_header("Content-Disposition", "inline", filename="Openchat.jpg")
        message.attach(img_openchat)


def preview_html(html):
    """Replace CID image references with Base64 data URIs for browser preview (if CID is used)."""
    images = [
        (HEADER_CID, HEADER_PATH),
        (OPENCHAT_CID, OPENCHAT_PATH),
    ]
    for cid, path in images:
        if path.is_file() and f"cid:{cid}" in html:
            b64 = base64.b64encode(path.read_bytes()).decode("ascii")
            html = html.replace(f"cid:{cid}", f"data:image/jpeg;base64,{b64}")
    return html
