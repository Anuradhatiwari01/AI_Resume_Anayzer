/** A made-up one-page resume, built here so no binary file is kept in the repository. */
const LINES = [
  "Test Person",
  "test.person@example.com  +91 90000 00000",
  "Experience",
  "Software Engineer, Example Labs, 2023 - 2025",
  "- Built REST APIs with FastAPI used by 4 internal teams",
  "- Cut average response time from 900 ms to 250 ms",
  "Education",
  "B.Tech Computer Science, 2022",
  "Skills",
  "Python, FastAPI, PostgreSQL, Git, Linux",
];

export function resumePdf(): Buffer {
  const text = `BT /F1 11 Tf 14 TL 50 780 Td ${LINES.map((line) => `(${line}) Tj T*`).join(" ")} ET`;
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Count 1 /Kids [4 0 R] >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 3 0 R >> >> /Contents 5 0 R >>",
    `<< /Length ${text.length} >>\nstream\n${text}\nendstream`,
  ];

  let pdf = "%PDF-1.4\n";
  const offsets = objects.map((body, index) => {
    const offset = pdf.length;
    pdf += `${index + 1} 0 obj\n${body}\nendobj\n`;
    return offset;
  });
  const table = offsets.map((offset) => `${String(offset).padStart(10, "0")} 00000 n \n`).join("");
  const start = pdf.length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${table}`;
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`;
  return Buffer.from(pdf, "latin1");
}
