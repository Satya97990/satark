// Satark frontend - plain js, no framework

const $ = (id) => document.getElementById(id);

const EXAMPLES = {
  arrest: "मैं मुंबई साइबर क्राइम से इंस्पेक्टर बोल रहा हूँ। आपका आधार मनी लॉन्ड्रिंग केस में इस्तेमाल हुआ है। वीडियो कॉल मत काटिए और किसी को मत बताइए, नहीं तो आज ही गिरफ्तारी होगी।",
  otp: "663102 is the OTP for your SBI YONO login. Valid for 3 minutes. Do not share it with anyone. - SBI",
  power: "ಆತ್ಮೀಯ ಗ್ರಾಹಕರೇ, ನಿಮ್ಮ ಹಿಂದಿನ ತಿಂಗಳ ವಿದ್ಯುತ್ ಬಿಲ್ ಅಪ್‌ಡೇಟ್ ಆಗಿಲ್ಲ. ಇಂದು ರಾತ್ರಿ 9:30ಕ್ಕೆ ನಿಮ್ಮ ವಿದ್ಯುತ್ ಸಂಪರ್ಕ ಕಡಿತಗೊಳ್ಳುತ್ತದೆ. ತಕ್ಷಣ ಈ ಅಧಿಕಾರಿಗೆ ಕರೆ ಮಾಡಿ 98XXXXXX21",
  job: "Hi, I am Riya from a hiring team. Earn Rs 3,000 daily just by liking YouTube videos. First task pays Rs 150. Join our Telegram group to start, VIP tasks need a small deposit.",
  upi: "Bhaiya galti se aapke number pe 5000 chale gaye, please wapas kar do, request bheji hai approve kar do.",
};

// headings in the result, in the language of the message
const LABELS = {
  en: { flags: "Warning signs we found", steps: "What to do now", share: "Share this result", report: "Report this message", type: "Type",
        links: "Link check", listen: "Listen", stop: "Stop" },
  hinglish: { flags: "Ye khatre ke nishaan mile", steps: "Ab kya karein", share: "Result share karein", report: "Is message ko report karein", type: "Type",
              links: "Link check", listen: "Sunein", stop: "Band karein" },
  hi: { flags: "हमें ये खतरे के संकेत मिले", steps: "अब क्या करें", share: "नतीजा शेयर करें", report: "इस संदेश की रिपोर्ट करें", type: "प्रकार",
        links: "लिंक की जाँच", listen: "सुनें", stop: "रोकें" },
  kn: { flags: "ನಾವು ಕಂಡ ಎಚ್ಚರಿಕೆ ಸೂಚನೆಗಳು", steps: "ಈಗ ಏನು ಮಾಡಬೇಕು", share: "ಫಲಿತಾಂಶ ಹಂಚಿಕೊಳ್ಳಿ", report: "ಈ ಸಂದೇಶವನ್ನು ವರದಿ ಮಾಡಿ", type: "ಪ್ರಕಾರ",
        links: "ಲಿಂಕ್ ಪರಿಶೀಲನೆ", listen: "ಕೇಳಿ", stop: "ನಿಲ್ಲಿಸಿ" },
  ta: { flags: "நாங்கள் கண்ட எச்சரிக்கை அறிகுறிகள்", steps: "இப்போது என்ன செய்ய வேண்டும்", share: "முடிவைப் பகிரவும்", report: "இந்த செய்தியைப் புகாரளிக்கவும்", type: "வகை",
        links: "இணைப்பு சோதனை", listen: "கேளுங்கள்", stop: "நிறுத்து" },
  te: { flags: "మేము గుర్తించిన హెచ్చరిక సంకేతాలు", steps: "ఇప్పుడు ఏమి చేయాలి", share: "ఫలితాన్ని షేర్ చేయండి", report: "ఈ సందేశాన్ని రిపోర్ట్ చేయండి", type: "రకం",
        links: "లింక్ తనిఖీ", listen: "వినండి", stop: "ఆపండి" },
};

let lastText = "";
let lastResult = null;
let labels = LABELS.en;

// ---------- helpers ----------

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// python gives us span positions in unicode code points,
// so we work on Array.from(text) and not on the js string directly
function highlight(text, ruleSpans, aiSpans) {
  const chars = Array.from(text);
  const marks = new Array(chars.length).fill(null);
  aiSpans.forEach(([a, b]) => { for (let i = a; i < b && i < chars.length; i++) marks[i] = "ai"; });
  ruleSpans.forEach(([a, b]) => { for (let i = a; i < b && i < chars.length; i++) marks[i] = "rule"; });

  // a highlight can end in the middle of a letter (before a matra like ी),
  // so stretch it over the combining marks that follow
  const joiner = /[\p{M}\p{Cf}]/u;
  for (let i = 1; i < chars.length; i++) {
    if (!marks[i] && marks[i - 1] && joiner.test(chars[i])) marks[i] = marks[i - 1];
  }

  let html = "";
  let open = null;
  for (let i = 0; i < chars.length; i++) {
    if (marks[i] !== open) {
      if (open) html += "</mark>";
      if (marks[i]) html += marks[i] === "ai" ? '<mark class="ai">' : "<mark>";
      open = marks[i];
    }
    html += escapeHtml(chars[i]);
  }
  if (open) html += "</mark>";
  return html;
}

function formatNumber(n) {
  return new Intl.NumberFormat("en-IN").format(n);
}

// ---------- check ----------

async function checkMessage(text) {
  const btn = $("check-btn");
  $("form-error").textContent = "";
  btn.disabled = true;
  btn.textContent = "Checking...";
  stopSpeaking();

  try {
    const res = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text, lang: $("lang").value }),
    });
    if (res.status === 429) {
      $("form-error").textContent = "Too many checks in a minute. Please wait a little and try again.";
      return;
    }
    if (!res.ok) throw new Error("server said " + res.status);
    const data = await res.json();
    lastText = text;
    lastResult = data;
    showResult(text, data);
    loadStats();
  } catch (err) {
    console.log(err);
    $("form-error").textContent = "Could not check the message. Check your internet and try again.";
  } finally {
    btn.disabled = false;
    btn.textContent = "Check this message";
  }
}

function showResult(text, data) {
  const box = $("result");
  box.hidden = false;

  // stamp
  const stamp = $("stamp");
  const english = { scam: "Scam", suspicious: "Suspicious", safe: "Looks safe" }[data.verdict];
  stamp.className = "stamp " + data.verdict;
  stamp.innerHTML = escapeHtml(english) +
    (data.lang !== "en" && data.lang !== "hinglish" ? "<small>" + escapeHtml(data.verdict_text) + "</small>" : "");
  void stamp.offsetWidth; // restart the animation
  stamp.classList.add("thud");

  // message with highlighted words
  const ruleSpans = data.flags.flatMap((f) => f.spans);
  $("slip-text").innerHTML = highlight(text, ruleSpans, data.ai_spans || []);

  labels = LABELS[data.lang] || LABELS.en;
  $("flags-title").textContent = labels.flags;
  $("steps-title").textContent = labels.steps;
  $("links-title").textContent = labels.links;
  $("share-btn").textContent = labels.share;
  $("report-open").textContent = labels.report;
  $("listen-btn").textContent = labels.listen;
  $("listen-btn").hidden = !("speechSynthesis" in window);

  $("summary").textContent = data.summary;
  // the rule based summary already says the type, don't repeat it
  const showType = data.type_name && !data.summary.includes(data.type_name);
  $("type-line").textContent = showType ? labels.type + ": " + data.type_name : "";

  // warning signs
  const flags = $("flags");
  flags.innerHTML = "";
  data.flags.forEach((f) => {
    const li = document.createElement("li");
    li.textContent = f.title;
    flags.appendChild(li);
  });
  $("flags-box").hidden = data.flags.length === 0;

  // link check: every link with fake / risky / unknown / real, and why
  const links = $("links");
  links.innerHTML = "";
  (data.links || []).forEach((l) => {
    const li = document.createElement("li");
    li.className = "link " + l.status;
    const top = document.createElement("div");
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.textContent = l.label;
    const host = document.createElement("code");
    host.textContent = l.host;
    top.append(badge, " ", host);
    li.appendChild(top);
    l.reasons.forEach((r) => {
      const p = document.createElement("p");
      p.textContent = r;
      li.appendChild(p);
    });
    links.appendChild(li);
  });
  $("links-box").hidden = !data.links || data.links.length === 0;

  const tip = $("tip");
  tip.textContent = data.tip || "";
  tip.hidden = !data.tip;

  // steps
  const steps = $("steps");
  steps.innerHTML = "";
  data.steps.forEach((s) => {
    const li = document.createElement("li");
    li.appendChild(document.createTextNode(s.text));
    if (s.link) {
      const links = document.createElement("div");
      links.className = "step-links";
      links.appendChild(makeLink(s.link, s.link_label));
      if (s.link2) links.appendChild(makeLink(s.link2, s.link2_label));
      li.appendChild(links);
    }
    steps.appendChild(li);
  });
  $("steps-box").hidden = data.steps.length === 0;

  // report form only makes sense for scam / suspicious
  $("report-open").hidden = data.verdict === "safe";
  $("report-form").hidden = true;
  $("report-status").textContent = "";
  $("consent").checked = false;
  $("report-type").value = data.scam_type || "";

  $("model-line").textContent = "Model " + data.model_version +
    (data.explained_by === "adaption" ? ", explanation written with Adaption AI" : ", explanation from our rules") +
    ", " + data.ms + " ms";

  box.scrollIntoView({ behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
}

function makeLink(href, label) {
  const a = document.createElement("a");
  a.href = href;
  a.textContent = label;
  if (href.startsWith("tel:")) a.className = "call";
  else { a.target = "_blank"; a.rel = "noopener"; }
  return a;
}

// ---------- report ----------

async function sendReport(e) {
  e.preventDefault();
  const status = $("report-status");
  if (!$("consent").checked) {
    status.style.color = "var(--scam)";
    status.textContent = "Tick the box to agree before sending.";
    return;
  }
  try {
    const res = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: lastText, scam_type: $("report-type").value, consent: true }),
    });
    if (!res.ok) throw new Error(res.status);
    status.style.color = "";
    status.textContent = "Report sent. Thank you, this helps Satark catch new scams.";
    $("consent").checked = false;
  } catch (err) {
    status.style.color = "var(--scam)";
    status.textContent = "Could not send the report. Try again in a minute.";
  }
}

// ---------- share ----------

async function shareResult() {
  if (!lastResult) return;
  const verdict = { scam: "a SCAM", suspicious: "suspicious", safe: "safe" }[lastResult.verdict];
  let text = "Satark says this message looks " + verdict;
  if (lastResult.type_name) text += " (" + lastResult.type_name + ")";
  text += ". Check any message here: " + location.origin;
  if (navigator.share) {
    try { await navigator.share({ title: "Satark", text: text }); } catch (e) { /* user closed it */ }
  } else {
    await navigator.clipboard.writeText(text);
    $("share-btn").textContent = "Copied, paste it in WhatsApp";
    setTimeout(() => ($("share-btn").textContent = labels.share), 2500);
  }
}

// ---------- screenshot (read on the phone with tesseract.js) ----------
// The image never leaves the phone. tesseract.js reads the text in the browser
// and we send only the text, same as pasting it. The OCR files (~5-8 MB) load
// from a CDN the first time and then stay cached.

const TESSERACT_JS = "https://cdn.jsdelivr.net/npm/tesseract.js@7.0.0/dist/tesseract.min.js";
const OCR_LANGS = { en: ["eng", "hin"], hi: ["hin", "eng"], kn: ["kan", "eng"], ta: ["tam", "eng"], te: ["tel", "eng"] };
let ocrWorker = null;
let ocrWorkerLangs = "";
let ocrBusy = false;

function toolStatus(msg, isError) {
  const el = $("tool-status");
  el.textContent = msg || "";
  el.classList.toggle("error", !!isError);
}

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = src;
    s.onload = resolve;
    s.onerror = () => reject(new Error("could not load " + src));
    document.head.appendChild(s);
  });
}

async function getOcrWorker(langs) {
  if (!window.Tesseract) await loadScript(TESSERACT_JS);
  if (ocrWorker && ocrWorkerLangs === langs.join("+")) return ocrWorker;
  if (ocrWorker) await ocrWorker.terminate();
  ocrWorker = await Tesseract.createWorker(langs, 1, {
    logger: (m) => {
      if (m.status === "recognizing text") toolStatus("Reading the screenshot... " + Math.round(m.progress * 100) + "%");
      else if (m.status && m.status.startsWith("loading")) toolStatus("Getting the reader ready (only slow the first time)...");
    },
  });
  ocrWorkerLangs = langs.join("+");
  return ocrWorker;
}

// screenshots have extra text around the message: time, battery, "Type a message",
// ticks, the contact name... keep the lines that look like real sentences.
// The phone's own text has to go too. In my real SMS screenshots "Sender can't accept
// replies" was read as "accept a request" and almost every normal message got flagged.
const PHONE_UI = [
  /sender can.?t accept replies|contact them directly|learn more$/i,
  /tap to load preview|results? found|rcs for business|^unread\b|^sending with\b/i,
  /\b(jio|airtel|vi|bsnl)\s*\W?\s*(text|rcs) ?message/i,
  /^\W*(airtel|jio|vi|bsnl)\W*$/i,
  /^\W*((mon|tues|wednes|thurs|fri|satur|sun)day|yesterday|today)\b[\s,]*(\d{1,2}\s+[a-z]{3,9}\.?)?[\s\d,]*\W*(\d{1,2}[:.]\d{2})?\s*$/i,
  /^\W*\d{1,2}:\d{2}\b.{0,12}$/, // status bar "17:32 5G 69"
  /\b[A-Z]{2}-[A-Z0-9]{5,6}(-[SPTG])?\b/, // sender id line like VM-NETMED-S
  /^\W*[A-Z]{6,9}\W*$/, // older sender ids like JXTATANU
  /^\W*report suspected spam|your report helps to protect|detecting spam and unwanted|^\W*report as safe\b/i,
  /this is an authentic notification from|^\W*(\w{1,2}\W+)?copy\s+\W?\d{4,8}\W*$/i, // "Copy 589958" chip under an OTP (icon read as "IJ")
  /^\W*hold on!? you are being( redirected)?\W*$|^\W*redirected\W*$/i, // link preview title, it comes on two lines
  // rcs chats from companies (shop offers etc.) and google's own spam box
  /unsubscribe to stop receiving messages|tap\s+her\S*\s+to\W*open\s+file|^\W*\d+(\.\d+)?\s*[km]b\W*$/i,
  /why this looks like spam|similar messages that you received|identified as spam\.? google keeps|personal information private, safe and|^\W*secure\.\W*$/i,
  /^\W*(\S{1,2}\s+){0,2}incoming call\W*$|^\W*send message\W*$/i, // a call came while taking the screenshot
];

function cleanOcrText(raw) {
  const junk = /^(today|yesterday|message|forwarded|text message|sms|online|typing\.*)$|^type a message/i;
  return raw.split("\n")
    .filter((line) => !PHONE_UI.some((re) => re.test(line.trim())))
    .map((line) => line
      .replace(/\s+\d{1,2}[:.]\d{2}\s*(am|pm)?\s*[✓✔vV/]*\s*$/i, "") // time at the end of a bubble
      .replace(/[|©®]/g, " ")
      .replace(/\s+/g, " ")
      .trim())
    .filter((line) => !junk.test(line) && !/^[\d\s:.%]+(am|pm)?$/i.test(line))
    .filter((line) => !/contact info|last seen/i.test(line) && !/^\+?[\dxX\s-]{8,}$/.test(line)) // chat header
    .filter((line) => (line.replace(/[xX]/g, "").match(/\p{L}/gu) || []).length >= 3) // "+91 98XXX X1234" is not a sentence
    .join(" "); // line breaks in a chat bubble are just wrapping, not real new lines
}

async function readScreenshot(image) {
  if (ocrBusy) return;
  ocrBusy = true;
  $("form-error").textContent = "";
  toolStatus("Reading the screenshot...");
  try {
    const worker = await getOcrWorker(OCR_LANGS[$("in-lang").value] || OCR_LANGS.en);
    const { data } = await worker.recognize(image);
    const text = cleanOcrText(data.text || "");
    if (text.length < 10) {
      toolStatus("Could not read any message in this image. Try a clearer screenshot, or pick the right language.", true);
      return;
    }
    $("msg").value = text;
    // tesseract's telugu model is weak (our test: about 60% of letters wrong)
    toolStatus($("in-lang").value === "te"
      ? "Telugu screenshots are not read well yet. Please check the text above, or paste the message instead."
      : "Text read from the screenshot. You can fix any wrong word above and check again.", $("in-lang").value === "te");
    await checkMessage(text);
  } catch (err) {
    console.log(err);
    toolStatus("Could not read the screenshot. Check your internet and try again.", true);
  } finally {
    ocrBusy = false;
  }
}

// ---------- voice ----------
// Speak: the browser turns speech into text (Chrome on Android and desktop).
// Listen: reads the result aloud with the phone's own voices.

const SPEECH_IN = { en: "en-IN", hi: "hi-IN", kn: "kn-IN", ta: "ta-IN", te: "te-IN" };
const SPEECH_OUT = { en: "en-IN", hinglish: "en-IN", hi: "hi-IN", kn: "kn-IN", ta: "ta-IN", te: "te-IN" };
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognizer = null;

function toggleMic() {
  if (recognizer) {
    recognizer.stop();
    return;
  }
  recognizer = new Recognition();
  recognizer.lang = SPEECH_IN[$("in-lang").value] || "en-IN";
  recognizer.interimResults = true;
  const before = $("msg").value.trim();
  let heard = "";

  recognizer.onresult = (e) => {
    let interim = "";
    heard = "";
    for (let i = 0; i < e.results.length; i++) {
      if (e.results[i].isFinal) heard += e.results[i][0].transcript + " ";
      else interim += e.results[i][0].transcript;
    }
    $("msg").value = (before ? before + " " : "") + heard + interim;
  };
  recognizer.onerror = (e) => {
    const msg = e.error === "not-allowed" ? "Allow the microphone to use voice." : "Could not hear clearly, please try again.";
    toolStatus(msg, true);
  };
  recognizer.onend = () => {
    recognizer = null;
    $("mic-btn").classList.remove("on");
    $("mic-label").textContent = "Speak";
    const text = $("msg").value.trim();
    if (heard.trim() && text.length >= 10) {
      toolStatus("");
      checkMessage(text);
    }
  };
  recognizer.start();
  $("mic-btn").classList.add("on");
  $("mic-label").textContent = "Stop";
  toolStatus("Listening... say what the message or the caller said.");
}

function stopSpeaking() {
  if ("speechSynthesis" in window) speechSynthesis.cancel();
  $("listen-btn").textContent = labels.listen;
}

function listenResult() {
  if (!lastResult) return;
  if (speechSynthesis.speaking) {
    stopSpeaking();
    return;
  }
  const d = lastResult;
  const parts = [d.verdict_text, d.summary, d.tip];
  if (d.steps.length) parts.push(d.steps[0].text);
  const say = new SpeechSynthesisUtterance(parts.filter(Boolean).join(". "));
  say.lang = SPEECH_OUT[d.lang] || "en-IN";
  const voice = speechSynthesis.getVoices().find((v) => v.lang.replace("_", "-").toLowerCase().startsWith(say.lang.slice(0, 2)));
  if (voice) say.voice = voice;
  else toolStatus("This phone has no voice for this language, so it may sound wrong.", true);
  say.rate = 0.9; // a little slower, easier for elders
  say.onend = () => ($("listen-btn").textContent = labels.listen);
  speechSynthesis.speak(say);
  $("listen-btn").textContent = labels.stop;
}

// ---------- stats ----------

async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    const s = await res.json();
    if (s.checked > 0) {
      $("counter").textContent = formatNumber(s.checked) + " messages checked so far, " +
        formatNumber(s.flagged) + " flagged as scam or suspicious.";
    }
  } catch (e) { /* not important */ }
}

// ---------- wire up ----------

$("check-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = $("msg").value.trim();
  if (text.length < 5) {
    $("form-error").textContent = "Paste a message first (at least a few words).";
    return;
  }
  checkMessage(text);
});

document.querySelectorAll(".chip[data-example]").forEach((chip) => {
  chip.addEventListener("click", () => {
    $("msg").value = EXAMPLES[chip.dataset.example];
    checkMessage($("msg").value);
  });
});

$("shot-input").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) readScreenshot(file);
  e.target.value = ""; // so the same file can be picked again
});

// on a laptop you can also paste a screenshot (Ctrl+V) straight into the page
document.addEventListener("paste", (e) => {
  const item = [...(e.clipboardData ? e.clipboardData.items : [])].find((i) => i.type.startsWith("image/"));
  if (item) {
    e.preventDefault();
    readScreenshot(item.getAsFile());
  }
});

$("sample-shot").addEventListener("click", async () => {
  $("in-lang").value = "en";
  const res = await fetch("/static/samples/fake_challan.png");
  readScreenshot(await res.blob());
});

if (Recognition) {
  $("mic-btn").hidden = false;
  $("mic-btn").addEventListener("click", toggleMic);
}
$("listen-btn").addEventListener("click", listenResult);

// if someone picks a reply language, use it for screenshots and voice too
$("lang").addEventListener("change", () => {
  const l = $("lang").value;
  if (SPEECH_IN[l]) $("in-lang").value = l;
  if (l === "hinglish") $("in-lang").value = "en";
});

$("report-open").addEventListener("click", () => {
  $("report-form").hidden = !$("report-form").hidden;
});
$("report-form").addEventListener("submit", sendReport);
$("share-btn").addEventListener("click", shareResult);

// text shared from another app (android share sheet) comes as ?text=
const shared = new URLSearchParams(location.search).get("text");
if (shared) {
  $("msg").value = shared;
  checkMessage(shared);
}

loadStats();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
