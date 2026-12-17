// OCR test: read each screenshot with tesseract.js, same library and same
// language models (4.0.0_best_int) that the app loads in the browser.
const { createWorker } = require("tesseract.js");
const fs = require("fs");
const path = require("path");

// tesseract.js in node wants all language files in one folder
const TESSDATA = path.join(__dirname, "tessdata");
fs.mkdirSync(TESSDATA, { recursive: true });
for (const l of ["eng", "hin", "kan", "tam", "tel"]) {
  const src = path.join(__dirname, "node_modules/@tesseract.js-data", l, "4.0.0_best_int", l + ".traineddata.gz");
  const dst = path.join(TESSDATA, l + ".traineddata.gz");
  if (!fs.existsSync(dst)) fs.copyFileSync(src, dst);
}

// same clean-up as app/static/app.js
function cleanOcrText(raw) {
  const junk = /^(today|yesterday|message|forwarded|text message|sms|online|typing\.*)$|^type a message/i;
  return raw.split("\n")
    .map((line) => line
      .replace(/\s+\d{1,2}[:.]\d{2}\s*(am|pm)?\s*[✓✔vV/]*\s*$/i, "")
      .replace(/[|©®]/g, " ")
      .replace(/\s+/g, " ")
      .trim())
    .filter((line) => !junk.test(line) && !/^[\d\s:.%]+(am|pm)?$/i.test(line))
    .filter((line) => !/contact info|last seen/i.test(line) && !/^\+?[\dxX\s-]{8,}$/.test(line)) // chat header
    .filter((line) => (line.replace(/[xX]/g, "").match(/\p{L}/gu) || []).length >= 3) // "+91 98XXX X1234" is not a sentence
    .join("\n");
}

const OCR_LANGS = { en: ["eng", "hin"], hinglish: ["eng", "hin"], hi: ["hin", "eng"], kn: ["kan", "eng"], ta: ["tam", "eng"], te: ["tel", "eng"] };

(async () => {
  const [itemsFile, dir, outFile] = process.argv.slice(2);
  const items = JSON.parse(fs.readFileSync(itemsFile, "utf8"));
  const workers = {};
  const out = [];
  for (const it of items) {
    const langs = OCR_LANGS[it.lang || "en"];
    const key = langs.join("+");
    if (!workers[key]) workers[key] = await createWorker(langs, 1, { langPath: TESSDATA, cachePath: path.join(__dirname, "tcache") });
    const t0 = Date.now();
    const { data } = await workers[key].recognize(path.join(dir, it.file));
    const text = cleanOcrText(data.text);
    out.push({ ...it, ocr_raw: data.text, ocr: text, ms: Date.now() - t0 });
    console.log(it.file, (Date.now() - t0) + "ms", JSON.stringify(text).slice(0, 160));
  }
  for (const w of Object.values(workers)) await w.terminate();
  fs.writeFileSync(outFile, JSON.stringify(out, null, 1));
})();
