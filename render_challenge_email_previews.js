// Build browser previews from the same HTML template used for the email body.
const fs = require("node:fs");
const path = require("node:path");

const root = __dirname;
const source = fs.readFileSync(path.join(root, "challenge_email_template.py"), "utf8");
const match = source.match(/html = f'''([\s\S]*?)'''\n\n    plain_text/);
if (!match) throw new Error("Could not find the HTML template in challenge_email_template.py");

const subject = "CU-TU Biztania Camp 2026: รายละเอียดการแข่งขันรอบ Qualifying Round";
const submissionUrl = "https://forms.gle/RQF6mpbB3k8cjgc2A";
const deadlineText = "7 ตุลาคม 2569 เวลา 23.59 น.";
const instagramUrl = "https://www.instagram.com/biztaniacamp/";

const tracks = [
  {
    key: "engineer",
    label: "Engineering Track",
    bookletLabel: "Competition Booklet (Engineering Track)",
    bookletUrl: "https://drive.google.com/drive/folders/1IvKvwcqC-VjgS7RHfOk6sf0po_LnzAmv?usp=drive_link",
    accent: "#9b1c2c",
    openchatName: "Biztania (CU Engineering Track)",
    openchatUrl: "https://line.me/ti/g2/TVPV01BR6_ZrJjhURLhiAtmW6EWw0QDx6uau3A?utm_source=invitation&utm_medium=link_copy&utm_campaign=default",
  },
  {
    key: "business",
    label: "Business Track",
    bookletLabel: "Competition Booklet (Business Track)",
    bookletUrl: "https://drive.google.com/drive/folders/1Uh4x-f1C-sG7Kfl8Xqrq7mUVit_Bco2O?usp=drive_link",
    accent: "#173d70",
    openchatName: "Biztania (TU Business Track)",
    openchatUrl: "https://line.me/ti/g2/VLONafzBn4H1nItlGNDRYM_8WLumUvkiWLrPLw?utm_source=invitation&utm_medium=link_copy&utm_campaign=default",
  },
];

const headerData = fs.readFileSync(path.join(root, "Header.jpg")).toString("base64");
const previewDir = path.join(root, "preview");
fs.mkdirSync(previewDir, { recursive: true });

for (const track of tracks) {
  const html = match[1]
    .replaceAll("{HEADER_CID}", "biztania_header")
    .replaceAll("{subject}", subject)
    .replaceAll("{label}", track.label)
    .replaceAll("{accent}", track.accent)
    .replaceAll("{booklet_label}", track.bookletLabel)
    .replaceAll("{booklet_url}", track.bookletUrl)
    .replaceAll("{SUBMISSION_URL}", submissionUrl)
    .replaceAll("{DEADLINE_TEXT}", deadlineText)
    .replaceAll("{INSTAGRAM_URL}", instagramUrl)
    .replaceAll("{openchat_name}", track.openchatName)
    .replaceAll("{openchat_href}", track.openchatUrl.replaceAll("&", "&amp;"))
    .replaceAll("{header_img_src}", "https://lh3.googleusercontent.com/d/1FBh9Q3GluIAhx2hle64LGkWYoD6wjm2r")
    .replace('src="cid:biztania_header"', `src="data:image/jpeg;base64,${headerData}"`);
  const out = path.join(previewDir, `${track.key}_track.html`);
  fs.writeFileSync(out, html, "utf8");
  process.stdout.write(`${out}\n`);
}
