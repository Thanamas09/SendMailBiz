"""Builds the HTML for interview-result emails, Lan Gear Camp 26.

Two cases:
  generate_email_html_passed      - passed at least one department (full or partial)
  generate_email_html_failed_all  - failed every department applied to

Both share one page layout via _page_shell(). Styling lives in _HEAD as
CSS classes so light/dark mode and repeated styles aren't duplicated
per element (@media (prefers-color-scheme: dark) overrides the base
class rules).
"""

LOGO_URL = "cid:logo"  # inline attachment, see send_interview_emails.py
OPENCHAT_URL = "https://line.me/ti/g2/nx2gDqOr2udwg1DankVN2YiFu3ynRiR3D8Cxcg?utm_source=invitation&utm_medium=link_copy&utm_campaign=default"
CAMP_SIGNATURE = "ค่ายลานเกียร์ ครั้งที่ 26"
ACTIVITY_DEPARTMENT = "กิจกรรม"
COOP_DEPARTMENT = "ประสาน"
COOP_RESCHEDULE_STUDENT_IDS = {} # {"6938098021", "6930330021", "6933141321", "6938020021", "6930302521"}
PR_CONTENT_CREATOR_DEPARTMENT = "PR (Content Creator)"
PR_CONTENT_CREATOR_RESCHEDULE_STUDENT_ID = "6930260821"
SECURITY_DEPARTMENT = "Security"
SECURITY_RESCHEDULE_STUDENT_ID = "6932252121"
ACTIVITY_LINE_GROUP_URL = "https://line.me/ti/g/_gbkmSaY6D"
ACTIVITY_AVAILABILITY_URL = "https://docs.google.com/spreadsheets/d/1Y0-6ne2uei4h3n7wVnEkqdMjrPijynLH0V4XP95f-CI/edit?usp=sharing"

_HEAD = """<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<meta name="color-scheme" content="light dark">
<meta name="supported-color-schemes" content="light dark">
<style>
  body, td, p, span { font-family: Arial, Helvetica, sans-serif; }
  .card { background-color: #ffffff; border-radius: 16px; }
  .heading { color: #0f172a; font-weight: 700; }
  .text-body { color: #334155; }
  .text-muted { color: #94a3b8; }
  .text-label { color: #64748b; }
  .link { color: #2563eb; text-decoration: none; }
  .box { background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 12px; }
  .badge {
    display: inline-block; font-size: 12px; font-weight: 700; letter-spacing: .04em;
    text-transform: uppercase; padding: 6px 14px; border-radius: 999px;
  }
  .badge-pass { background-color: #dcfce7; color: #166534; }
  .badge-fail { background-color: #fee2e2; color: #991b1b; }
  .warning-box { background-color: #fef2f2; border: 1px solid #fecaca; border-radius: 12px; }
  .warning-text { color: #991b1b; }
  .note-box { background-color: #fffbeb; border: 1px solid #fde68a; border-radius: 12px; }
  .note-text { color: #92400e; }

  @media (prefers-color-scheme: dark) {
    .card { background-color: #0f172a !important; }
    .heading { color: #f1f5f9 !important; }
    .text-body { color: #cbd5e1 !important; }
    .box { background-color: #1e293b !important; border-color: #334155 !important; }
    .link { color: #60a5fa !important; }
    .badge-pass { background-color: #14532d !important; color: #bbf7d0 !important; }
    .badge-fail { background-color: #7f1d1d !important; color: #fecaca !important; }
    .warning-box { background-color: #450a0a !important; border-color: #7f1d1d !important; }
    .warning-text { color: #fca5a5 !important; }
    .note-box { background-color: #451a03 !important; border-color: #854d0e !important; }
    .note-text { color: #fde68a !important; }
  }
</style>
</head>"""


def _department_label(department, include_activity_mc=False):
    """Format a department name for display."""
    prefix = "ฝ่าย " if any(char.isascii() and char.isalpha() for char in department) else "ฝ่าย"
    suffix = " (MC)" if include_activity_mc and department == ACTIVITY_DEPARTMENT else ""
    return f"{prefix}{department}{suffix}"


def _format_rank_list(ranks):
    """Turn a list of rank dicts into a Thai sentence, e.g. 'อันดับที่ 1 ฝ่ายA และ อันดับที่ 2 ฝ่ายB'."""
    labels = [
        f"อันดับที่ {r['rank']} {_department_label(r['department'], include_activity_mc=True)}"
        for r in sorted(ranks, key=lambda x: x["rank"])
    ]
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + " และ " + labels[-1]


def _format_department_list(departments):
    labels = [_department_label(department) for department in departments]
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + " และ" + labels[-1]


def build_rank_box(rank, department, interview_type, location, time_str, passed, is_last, student_id=""):
    """Render one rank as a table row. Passed ranks show full interview
    details; failed ranks show a compact red "not selected" notice instead."""
    border = "" if is_last else "border-bottom:1px solid #e2e8f0;"

    if not passed:
        return f"""
    <tr><td style="padding:20px 24px;{border}">
      <p class="heading" style="margin:0 0 10px;font-size:15px;">อันดับที่ {rank} {_department_label(department, include_activity_mc=True)}</p>
      <span class="badge badge-fail">ไม่ผ่านการคัดเลือก</span>
      <p class="text-body" style="margin:10px 0 0;font-size:13px;line-height:1.7;">
        ไม่ผ่านการคัดเลือกให้ไปสัมภาษณ์ในฝ่ายนี้</p>
    </td></tr>"""

    if department == COOP_DEPARTMENT and student_id in COOP_RESCHEDULE_STUDENT_IDS:
        return f"""
    <tr><td style="padding:20px 24px;{border}">
      <p class="heading" style="margin:0 0 10px;font-size:15px;">อันดับที่ {rank} {_department_label(department, include_activity_mc=True)}</p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        <strong><u>หมายเหตุ</strong></u> เนื่องจากทางเราไม่สามารถจัดสล็อตเวลาให้ตรงกับสล็อตเวลาที่น้องสะดวกมาสัมภาษณ์ได้
        ทางเราจะมีการติดต่อน้องกลับไปอีกครั้ง เพื่อสอบถามสล็อตเวลาสัมภาษณ์ใหม่ หากมีข้อสงสัยเพิ่มเติมให้ติดต่อมาที่ IG: <a href="https://instagram.com/coopcolumbiacoronaconan25">coopcolumbiacoronaconan25</a></p>
      <p class="text-body" style="margin:0;font-size:14px;line-height:1.7;">
        ขออภัยในความไม่สะดวกครับ/ค่ะ<br>
        ฝ่ายประสาน ค่ายลานเกียร์ ครั้งที่ 26</p>
    </td></tr>"""

    if (
        department == PR_CONTENT_CREATOR_DEPARTMENT
        and student_id == PR_CONTENT_CREATOR_RESCHEDULE_STUDENT_ID
    ):
        return f"""
    <tr><td style="padding:20px 24px;{border}">
      <p class="heading" style="margin:0 0 10px;font-size:15px;">อันดับที่ {rank} {_department_label(department, include_activity_mc=True)}</p>
      <p class="text-body" style="margin:0 0 10px;font-size:14px;line-height:1.7;">
        <strong><u>หมายเหตุ</strong></u> เนื่องจากทางเราไม่สามารถจัดสล็อตเวลาให้ตรงกับสล็อตเวลาที่น้องสะดวกมาสัมภาษณ์ได้ 
        หากน้องต้องการนัดเวลาสัมภาษณ์นอกรอบ สามารถติดต่อเพื่อแจ้งวันและเวลาที่สะดวกโดยเร็วที่สุดได้ทาง</p>
      <ul class="text-body" style="margin:0;padding-left:20px;font-size:14px;line-height:1.7;">
        <li>Email: <a class="link" href="mailto:prlarngearcamp26th@gmail.com">prlarngearcamp26th@gmail.com</a></li>
        <li>โทร: <a class="link" href="tel:0614419456">061-441-9456</a></li>
        <li>ID Line: 0614419456 (แอดเบอร์)</li>
      </ul>
    </td></tr>"""

    if department == SECURITY_DEPARTMENT and student_id == SECURITY_RESCHEDULE_STUDENT_ID:
        return f"""
    <tr><td style="padding:20px 24px;{border}">
      <p class="heading" style="margin:0 0 10px;font-size:15px;">อันดับที่ {rank} {_department_label(department, include_activity_mc=True)}</p>
      <p class="text-body" style="margin:0 0 10px;font-size:14px;line-height:1.7;">
        <strong><u>หมายเหตุ</strong></u> เนื่องจากทางเราไม่สามารถจัดสล็อตเวลาให้ตรงกับสล็อตเวลาที่น้องสะดวกมาสัมภาษณ์ได้
        หากน้องต้องการนัดเวลาสัมภาษณ์นอกรอบ สามารถติดต่อเพื่อแจ้งวันและเวลาที่สะดวกโดยเร็วที่สุดได้ทาง</p>
      <ul class="text-body" style="margin:0;padding-left:20px;font-size:14px;line-height:1.7;">
        <li>Email: <a class="link" href="mailto:seclarngear26@gmail.com">seclarngear26@gmail.com</a></li>
      </ul>
    </td></tr>"""

    if department == ACTIVITY_DEPARTMENT:
        return f"""
    <tr><td style="padding:20px 24px;{border}">
      <p class="heading" style="margin:0 0 10px;font-size:15px;">อันดับที่ {rank} {_department_label(department, include_activity_mc=True)}</p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        ถึง ผู้สมัคร <strong>Audition MC of Larngear</strong> ครั้งที่ 26,</p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        ขอบคุณน้อง ๆ ที่ให้ความสนใจและสมัครเข้าร่วม <strong>Audition MC of Larngear</strong> ครั้งที่ 26 ในปีนี้ 🙇🏻‍♀️🙇🏻‍♂️</p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        ขอให้น้องเข้า<a class="link" href="{ACTIVITY_LINE_GROUP_URL}">ไลน์กลุ่มเพื่อยืนยันสิทธิ์ในการสัมภาษณ์</a>
        และในลำดับถัดไปของการคัดเลือก พี่ ๆ อยากขอความร่วมมือกับน้องในการนัดสัมภาษณ์ เพื่อทำความรู้จักเพิ่มเติม
        ทั้งในด้านประสบการณ์ ความคาดหวัง และเป้าหมายในการสมัคร เพื่อให้มั่นใจว่า MC of Larngear ครั้งที่ 26
        จะเหมาะสมกับน้องมากที่สุด 🫵🏻🫵🏻‼️</p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        โดยสามารถ<strong>จองวันและเวลา</strong>ที่สะดวกได้ผ่านลิงก์ด้านล่าง โดยรายละเอียดเกี่ยวกับสถานที่และเวลา
        รวมถึงช่องทางการติดต่อพี่ ๆ จะอยู่ในลิงก์ดังกล่าวด้วยเช่นกัน</p>
      <p style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        <a class="link" href="{ACTIVITY_AVAILABILITY_URL}">MC of Larngear26th Audition Slot</a></p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        การจองเป็นแบบ first come first served กรุณาอย่าแก้ไขหรือลบชื่อผู้ที่จองไว้ก่อนแล้ว
        และขอให้<strong>จองภายในวันที่ 23 สิงหาคม ก่อนเวลา 22:00 น.</strong></p>
      <p class="text-body" style="margin:0 0 14px;font-size:14px;line-height:1.7;">
        ขอความร่วมมือน้อง ๆ มาถึงหน้าห้องสัมภาษณ์ก่อนเวลาที่จองไว้ประมาณ 15 นาที เพื่อเป็นการยืนยันและเตรียมตัว
        ทั้งนี้ หากมีปัญหาหรือข้อสงสัยใด ๆ สามารถติดต่อพี่ ๆ ได้ผ่านทางกลุ่มไลน์</p>
      <p class="text-body" style="margin:0;font-size:14px;line-height:1.7;">
        เราหวังว่าจะได้พบน้อง ๆ เร็ว ๆ นี้ และขอให้โชคดีในการสัมภาษณ์นะ 🥳 ✨✨<br>
        MC OF LARNGEAR 25th 🙇🏻‍♀️🙇🏻‍♂️</p>
    </td></tr>"""

    type_label = "Onsite" if interview_type == "onsite" else "Online"
    location_label = "สถานที่" if interview_type == "onsite" else "ลิงก์"
    location_html = (
        location if interview_type == "onsite"
        else f'<a class="link" href="{location}">{location}</a>'
    )
    return f"""
    <tr><td style="padding:20px 24px;{border}">
      <p class="heading" style="margin:0 0 10px;font-size:15px;">อันดับที่ {rank} {_department_label(department, include_activity_mc=True)}</p>
      <p class="text-label" style="margin:0 0 8px;font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.03em;">รายละเอียดการสัมภาษณ์</p>
      <table role="presentation" cellpadding="0" cellspacing="0" class="text-body" style="font-size:14px;">
        <tr><td class="text-label" style="padding:2px 0;width:70px;">รูปแบบ</td><td style="padding:2px 0;">: {type_label}</td></tr>
        <tr><td class="text-label" style="padding:2px 0;">{location_label}</td><td style="padding:2px 0;">: {location_html}</td></tr>
        <tr><td class="text-label" style="padding:2px 0;">เวลา</td><td style="padding:2px 0;">: {time_str}</td></tr>
      </table>
    </td></tr>"""


def build_notice_boxes(ranks):
    """Render onsite/online reminder notices for whichever formats appear
    among the ranks the applicant actually passed (failed ranks have no
    interview to prep for, so they're excluded here)."""
    passed_ranks = [
        r for r in ranks
        if r["passed"] and r["department"] != ACTIVITY_DEPARTMENT
    ]
    has_onsite = any(r["interview_type"] == "onsite" for r in passed_ranks)
    has_online = any(r["interview_type"] == "online" for r in passed_ranks)
    notices = []
    if has_onsite:
        notices.append("<strong>สำหรับการ<u>สัมภาษณ์ออนไซต์</u></strong> กรุณามารายงานตัวหน้าห้องสัมภาษณ์ก่อนเวลา 10 นาที")
    if has_online:
        notices.append(
            "<strong>สำหรับการ<u>สัมภาษณ์ออนไลน์</u></strong> กรุณาตั้งชื่อเป็น<br>ชื่อเล่น_ชั้นปี_ตำแหน่ง (ตัวอย่าง: ก้อง_1_ประสาน)"
            "<br>หมายเหตุ: โปรดเช็กอุปกรณ์ที่ใช้ในการสัมภาษณ์ให้พร้อม เช่น ไมโครโฟน กล้องหน้า"
        )
    if not notices:
        return ""
    items = "".join(
        f'<p class="text-body" style="margin:0 0 10px;font-size:13px;line-height:1.7;">{n}</p>' for n in notices
    )
    return f"""
    <tr><td style="padding:20px 32px 0;">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="box">
        <tr><td style="padding:18px 20px 4px;">{items}</td></tr>
      </table>
    </td></tr>"""


def _page_shell(badge_label, badge_class, fullname, nickname, faculty, middle_html):
    """Shared page layout: logo, status badge, greeting, {middle_html}, closing signature.

    `middle_html` must be one or more complete, self-contained <tr><td>...</td></tr>
    blocks. It's inserted as a sibling of the greeting row (not nested inside it),
    so each block it contains needs to open and close its own <tr>/<td>.
    """
    return f"""<!DOCTYPE html>
<html lang="th">{_HEAD}
<body style="margin:0;padding:0;background-color:#020617;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#020617;">
    <tr><td align="center" style="padding:48px 16px;">
      <table role="presentation" width="600" cellpadding="0" cellspacing="0" class="card" style="max-width:600px;width:100%;overflow:hidden;">

        <tr><td align="center" style="background-color:#0f172a;padding:36px 24px;">
          <img src="{LOGO_URL}" alt="Logo" width="120" style="display:block;margin:0 auto;">
        </td></tr>

        <tr><td align="center" style="padding:28px 32px 0;">
          <span class="badge {badge_class}">{badge_label}</span>
        </td></tr>

        <tr><td style="padding:20px 32px 0;">
          <p class="text-muted" style="margin:0 0 4px;font-size:12px;">เรียน</p>
          <p class="heading" style="margin:0 0 16px;font-size:18px;">
            {fullname} (น้อง{nickname} #1 {faculty})</p>
        </td></tr>

        {middle_html}

        <tr><td style="padding:28px 32px 32px;">
          <p class="heading" style="margin:0;font-size:13px;line-height:1.8;">
            ขอแสดงความนับถือ<br><strong>{CAMP_SIGNATURE}</strong></p>
        </td></tr>

      </table>
    </td></tr>
  </table>
</body></html>"""


def generate_email_html_passed(fullname, nickname, faculty, ranks, no_interview_departments=()):
    """Build an interview-result email with a block for every interviewed rank."""
    ranked = sorted(ranks, key=lambda x: x["rank"])
    rank_rows = "".join(build_rank_box(**r, is_last=(r is ranked[-1])) for r in ranked)
    passed_ranks = [r for r in ranks if r["passed"]]
    has_passed = bool(passed_ranks)
    rank_summary = _format_rank_list(passed_ranks) if has_passed else ""

    subject = "ผลการคัดเลือกรอบสัมภาษณ์ - ค่ายลานเกียร์ ครั้งที่ 26"

    intro = (
        f"ขอแสดงความยินดีกับน้องที่ผ่านการคัดเลือกรอบแรกในฝ่ายที่สมัคร {rank_summary} "
        "และได้รับสิทธิ์เข้ารับการสัมภาษณ์ในรอบถัดไป <strong><u>โดยมีรายละเอียดดังนี้</u></strong>"
        if has_passed
        else "ผลการคัดเลือกในฝ่ายที่สมัครมีรายละเอียดดังนี้"
    )
    interview_notices = f"""
        {build_notice_boxes(ranks)}

        <tr><td style="padding:20px 32px 0;">
          <p class="text-body" style="margin:0;font-size:13px;line-height:1.8;">
            <strong><u>หากไม่สะดวก</u></strong>เข้าร่วมการสัมภาษณ์ในวันและเวลาดังกล่าว ให้ติดต่อพี่ฝ่ายใน
            <a class="link" href="{OPENCHAT_URL}"><u>Openchat นี้</u></a>
            ในช่องซับแชทของฝ่ายนั้น ๆ</p>
        </td></tr>

        <tr><td style="padding:20px 32px 0;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="warning-box">
            <tr><td style="padding:16px 20px;">
              <p class="warning-text" style="margin:0;font-size:13px;line-height:1.7;">
                <strong>หากไม่มีการตอบกลับอีเมลฉบับนี้</strong> จะถือว่าผู้สมัครยืนยันเวลาและรูปแบบการสัมภาษณ์ตามรายละเอียดที่ชี้แจงข้างต้น
                หากไม่เข้าร่วมสัมภาษณ์ตามเวลาที่ระบุจะถือว่าผู้สมัครสละสิทธิ์โดยทันที</p>
            </td></tr>
          </table>
        </td></tr>

        <tr><td style="padding:20px 32px 0;">
          <p class="text-body" style="margin:0;font-size:13px;line-height:1.8;">
            หากมีข้อสงสัยหรือต้องการข้อมูลเพิ่มเติมเกี่ยวกับการสัมภาษณ์ <strong><u>โปรดติดต่อทางซับแชทของฝ่าย</u></strong></p>
        </td></tr>""" if has_passed else ""
    no_interview_note = ""
    if no_interview_departments:
        departments = _format_department_list(no_interview_departments)
        no_interview_note = f"""
        <tr><td style="padding:20px 32px 0;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="note-box">
            <tr><td style="padding:16px 20px;">
              <p class="note-text" style="margin:0;font-size:13px;line-height:1.7;">
                <strong><u>หมายเหตุ</u></strong> สำหรับ{departments} <u>ไม่มีการสัมภาษณ์</u>
                น้องสามารถรอการประกาศผลการคัดเลือกของฝ่ายดังกล่าวได้ใน <strong>วันที่ 28 สิงหาคม</strong></p>
            </td></tr>
          </table>
        </td></tr>"""

    middle_html = f"""
        {no_interview_note}

        <tr><td style="padding:20px 32px 0;">
          <p class="text-body" style="margin:0;font-size:14px;line-height:1.8;">
            {intro}</p>
        </td></tr>

        <tr><td style="padding:20px 32px 0;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" class="box">
            {rank_rows}
          </table>
        </td></tr>

        {interview_notices}"""

    html = _page_shell(
        badge_label="ผ่านการคัดเลือกรอบแรก" if has_passed else "ไม่ผ่านการคัดเลือก",
        badge_class="badge-pass" if has_passed else "badge-fail",
        fullname=fullname, nickname=nickname, faculty=faculty, middle_html=middle_html,
    )
    return subject, html


def generate_email_html_failed_all(fullname, nickname, faculty):
    """Build the rejection email for an applicant who failed every department they applied to."""
    subject = "ผลการคัดเลือกรอบสัมภาษณ์ - ค่ายลานเกียร์ ครั้งที่ 26"

    body_paragraphs = [
        "ขอขอบคุณเป็นอย่างยิ่งที่ให้ความสนใจและสละเวลาในการสมัครเข้ามาเป็นส่วนหนึ่งของค่ายลานเกียร์ ครั้งที่ 26 ในฐานะสมาชิกฝ่าย",
        "หลังจากการพิจารณาอย่างรอบคอบจากผู้สมัครจำนวนมาก ทางทีมงานขอแจ้งให้ทราบว่าน้อง<u>ไม่ได้รับการคัดเลือกเข้าสู่รอบสัมภาษณ์</u>ในครั้งนี้",
        "อย่างไรก็ตามทางทีมงานขอชื่นชมในความตั้งใจที่อยากเข้ามาเป็นส่วนหนึ่ง ความตั้งใจในการพัฒนาตนเอง และความสนใจที่มีต่อค่าย "
        "แม้เราจะไม่มีโอกาสได้ร่วมงานกันในฐานะสมาชิกฝ่าย แต่พี่ ๆ หวังเป็นอย่างยิ่งว่าจะได้ร่วมสร้างประสบการณ์ดี ๆ กับน้อง "
        "<strong>ในฐานะพี่บ้าน ผ่านกิจกรรมต่าง ๆ ภายในค่าย</strong>",
        "ขอขอบคุณอีกครั้งสำหรับความสนใจและการสมัครเข้าร่วมฝ่ายในค่ายลานเกียร์ ครั้งที่ 26",
    ]
    paragraphs_html = "".join(
        f'<p class="text-body" style="margin:0 0 16px;font-size:14px;line-height:1.8;">{p}</p>'
        for p in body_paragraphs
    )
    middle_html = f"""
        <tr><td style="padding:20px 32px 0;">
          {paragraphs_html}
        </td></tr>"""

    html = _page_shell(
        badge_label="ไม่ผ่านการคัดเลือกรอบแรก", badge_class="badge-fail",
        fullname=fullname, nickname=nickname, faculty=faculty, middle_html=middle_html,
    )
    return subject, html
