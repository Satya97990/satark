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
  en: { flags: "Warning signs we found", steps: "What to do now", share: "Share this result", report: "Report this message", type: "Type" },
  hinglish: { flags: "Ye khatre ke nishaan mile", steps: "Ab kya karein", share: "Result share karein", report: "Is message ko report karein", type: "Type" },
  hi: { flags: "हमें ये खतरे के संकेत मिले", steps: "अब क्या करें", share: "नतीजा शेयर करें", report: "इस संदेश की रिपोर्ट करें", type: "प्रकार" },
  kn: { flags: "ನಾವು ಕಂಡ ಎಚ್ಚರಿಕೆ ಸೂಚನೆಗಳು", steps: "ಈಗ ಏನು ಮಾಡಬೇಕು", share: "ಫಲಿತಾಂಶ ಹಂಚಿಕೊಳ್ಳಿ", report: "ಈ ಸಂದೇಶವನ್ನು ವರದಿ ಮಾಡಿ", type: "ಪ್ರಕಾರ" },
  ta: { flags: "நாங்கள் கண்ட எச்சரிக்கை அறிகுறிகள்", steps: "இப்போது என்ன செய்ய வேண்டும்", share: "முடிவைப் பகிரவும்", report: "இந்த செய்தியைப் புகாரளிக்கவும்", type: "வகை" },
  te: { flags: "మేము గుర్తించిన హెచ్చరిక సంకేతాలు", steps: "ఇప్పుడు ఏమి చేయాలి", share: "ఫలితాన్ని షేర్ చేయండి", report: "ఈ సందేశాన్ని రిపోర్ట్ చేయండి", type: "రకం" },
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

  try {
    const res = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text, lang: $("lang").value }),
    });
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
  $("share-btn").textContent = labels.share;
  $("report-open").textContent = labels.report;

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

document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    $("msg").value = EXAMPLES[chip.dataset.example];
    checkMessage($("msg").value);
  });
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
