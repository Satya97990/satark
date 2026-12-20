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
// (the "was this right?" words are the same ones the WhatsApp bot uses)
const LABELS = {
  en: { flags: "Warning signs we found", steps: "What to do now", share: "Share this result", report: "Report this message", type: "Type",
        links: "Link check", listen: "Listen", stop: "Stop",
        fbQ: "Was this right?", yes: "Yes", no: "No", really: "What is it really?", lScam: "It is a scam", lSafe: "Not a scam",
        fbConsent: "Can Satark save this message to learn from it? Only the message is saved. If it has your name or account number, don't tick this.",
        send: "Send", pick: "Pick one first.", thanks: "Thank you! This helps Satark get better.", complaint: "Lost money? Make a complaint" },
  hinglish: { flags: "Ye khatre ke nishaan mile", steps: "Ab kya karein", share: "Result share karein", report: "Is message ko report karein", type: "Type",
              links: "Link check", listen: "Sunein", stop: "Band karein",
              fbQ: "Kya ye sahi tha?", yes: "Haan", no: "Nahi", really: "Asal mein ye kya hai?", lScam: "Ye scam hai", lSafe: "Scam nahi hai",
              fbConsent: "Kya Satark ye message save kare taaki seekh sake? Sirf message save hoga. Agar isme aapka naam ya account number hai, to tick mat karo.",
              send: "Bhejo", pick: "Pehle ek chuno.", thanks: "Shukriya! Isse Satark aur behtar banega.", complaint: "Paise gaye? Complaint likho" },
  hi: { flags: "हमें ये खतरे के संकेत मिले", steps: "अब क्या करें", share: "नतीजा शेयर करें", report: "इस संदेश की रिपोर्ट करें", type: "प्रकार",
        links: "लिंक की जाँच", listen: "सुनें", stop: "रोकें",
        fbQ: "क्या यह सही था?", yes: "हाँ", no: "नहीं", really: "असल में यह क्या है?", lScam: "यह धोखा है", lSafe: "धोखा नहीं है",
        fbConsent: "क्या सतर्क इस संदेश को सीखने के लिए सेव करे? सिर्फ संदेश सेव होगा। अगर इसमें आपका नाम या खाता नंबर है, तो टिक न करें।",
        send: "भेजें", pick: "पहले एक चुनें।", thanks: "धन्यवाद! इससे सतर्क और बेहतर बनेगा।", complaint: "पैसे गए? शिकायत लिखें" },
  kn: { flags: "ನಾವು ಕಂಡ ಎಚ್ಚರಿಕೆ ಸೂಚನೆಗಳು", steps: "ಈಗ ಏನು ಮಾಡಬೇಕು", share: "ಫಲಿತಾಂಶ ಹಂಚಿಕೊಳ್ಳಿ", report: "ಈ ಸಂದೇಶವನ್ನು ವರದಿ ಮಾಡಿ", type: "ಪ್ರಕಾರ",
        links: "ಲಿಂಕ್ ಪರಿಶೀಲನೆ", listen: "ಕೇಳಿ", stop: "ನಿಲ್ಲಿಸಿ",
        fbQ: "ಇದು ಸರಿಯೇ?", yes: "ಹೌದು", no: "ಇಲ್ಲ", really: "ನಿಜವಾಗಿ ಇದು ಏನು?", lScam: "ಇದು ವಂಚನೆ", lSafe: "ವಂಚನೆ ಅಲ್ಲ",
        fbConsent: "ಕಲಿಯಲು ಈ ಸಂದೇಶವನ್ನು ಸತರ್ಕ್ ಉಳಿಸಲೇ? ಸಂದೇಶ ಮಾತ್ರ ಉಳಿಯುತ್ತದೆ. ಇದರಲ್ಲಿ ನಿಮ್ಮ ಹೆಸರು ಅಥವಾ ಖಾತೆ ಸಂಖ್ಯೆ ಇದ್ದರೆ, ಟಿಕ್ ಮಾಡಬೇಡಿ.",
        send: "ಕಳುಹಿಸಿ", pick: "ಮೊದಲು ಒಂದನ್ನು ಆರಿಸಿ.", thanks: "ಧನ್ಯವಾದ! ಇದರಿಂದ ಸತರ್ಕ್ ಇನ್ನೂ ಉತ್ತಮವಾಗುತ್ತದೆ.", complaint: "ಹಣ ಹೋಯಿತೇ? ದೂರು ಬರೆಯಿರಿ" },
  ta: { flags: "நாங்கள் கண்ட எச்சரிக்கை அறிகுறிகள்", steps: "இப்போது என்ன செய்ய வேண்டும்", share: "முடிவைப் பகிரவும்", report: "இந்த செய்தியைப் புகாரளிக்கவும்", type: "வகை",
        links: "இணைப்பு சோதனை", listen: "கேளுங்கள்", stop: "நிறுத்து",
        fbQ: "இது சரியா?", yes: "ஆம்", no: "இல்லை", really: "உண்மையில் இது என்ன?", lScam: "இது மோசடி", lSafe: "மோசடி இல்லை",
        fbConsent: "கற்றுக்கொள்ள இந்த செய்தியை சதர்க் சேமிக்கலாமா? செய்தி மட்டும் சேமிக்கப்படும். இதில் உங்கள் பெயர் அல்லது கணக்கு எண் இருந்தால், டிக் செய்யாதீர்கள்.",
        send: "அனுப்பு", pick: "முதலில் ஒன்றைத் தேர்ந்தெடுக்கவும்.", thanks: "நன்றி! இது சதர்க்கை மேம்படுத்த உதவும்.", complaint: "பணம் போனதா? புகார் எழுதுங்கள்" },
  te: { flags: "మేము గుర్తించిన హెచ్చరిక సంకేతాలు", steps: "ఇప్పుడు ఏమి చేయాలి", share: "ఫలితాన్ని షేర్ చేయండి", report: "ఈ సందేశాన్ని రిపోర్ట్ చేయండి", type: "రకం",
        links: "లింక్ తనిఖీ", listen: "వినండి", stop: "ఆపండి",
        fbQ: "ఇది సరైనదా?", yes: "అవును", no: "కాదు", really: "నిజానికి ఇది ఏమిటి?", lScam: "ఇది మోసం", lSafe: "మోసం కాదు",
        fbConsent: "నేర్చుకోవడానికి ఈ సందేశాన్ని సతర్క్ సేవ్ చేయాలా? సందేశం మాత్రమే సేవ్ అవుతుంది. ఇందులో మీ పేరు లేదా ఖాతా నంబర్ ఉంటే, టిక్ చేయకండి.",
        send: "పంపండి", pick: "ముందు ఒకటి ఎంచుకోండి.", thanks: "ధన్యవాదాలు! దీంతో సతర్క్ ఇంకా మెరుగవుతుంది.", complaint: "డబ్బు పోయిందా? ఫిర్యాదు రాయండి" },
};

let lastText = "";
let lastResult = null;
let lastSource = "text";
let labels = LABELS.en;
let inputSource = "text"; // where the text in the box came from: text / screenshot / voice
let shotQr = [];          // QR codes from the last screenshot, sent again if the text is fixed and checked again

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

function scrollBehavior() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth";
}

// ---------- check ----------

async function checkMessage(text, opts = {}) {
  const btn = $("check-btn");
  $("form-error").textContent = "";
  btn.disabled = true;
  btn.textContent = "Checking...";
  stopSpeaking();

  try {
    const res = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: text, lang: $("lang").value, qr: opts.qr || [], source: opts.source || "text" }),
    });
    if (res.status === 429) {
      $("form-error").textContent = "Too many checks in a minute. Please wait a little and try again.";
      return;
    }
    if (!res.ok) throw new Error("server said " + res.status);
    const data = await res.json();
    // the server adds the links from a QR code to the text, the highlights are for that text
    lastText = data.text || text;
    lastSource = opts.source || "text";
    lastResult = data;
    showResult(lastText, data);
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
  $("complaint-open").textContent = labels.complaint;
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

  // QR codes from the screenshot: who gets the money, or which website it opens
  const qrList = $("qr-list");
  qrList.innerHTML = "";
  (data.qr || []).forEach((q) => {
    const li = document.createElement("li");
    li.className = "link qr-" + q.kind;
    const top = document.createElement("div");
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.textContent = { upi: "UPI payment", url: "Website" }[q.kind] || "Text";
    top.appendChild(badge);
    const what = q.kind === "upi" ? q.upi_id : q.kind === "url" ? q.host : "";
    if (what) {
      const code = document.createElement("code");
      code.textContent = what;
      top.append(" ", code);
    }
    li.appendChild(top);
    const p = document.createElement("p");
    p.textContent = q.text;
    li.appendChild(p);
    qrList.appendChild(li);
  });
  $("qr-title").textContent = data.qr_title || "QR code";
  $("qr-box").hidden = !data.qr || data.qr.length === 0;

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

  // report form and complaint helper only make sense for scam / suspicious
  $("report-open").hidden = data.verdict === "safe";
  $("complaint-open").hidden = data.verdict === "safe";
  $("report-form").hidden = true;
  $("report-status").textContent = "";
  $("consent").checked = false;
  $("report-type").value = data.scam_type || "";
  $("help").hidden = true;

  resetFeedback(data);

  $("model-line").textContent = "Model " + data.model_version +
    (data.explained_by === "adaption" ? ", explanation written with Adaption AI" : ", explanation from our rules") +
    ", " + data.ms + " ms";

  box.scrollIntoView({ behavior: scrollBehavior(), block: "start" });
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

// ---------- was this right? ----------
// Yes / No is saved only as a count. The message itself is saved only if the box is ticked,
// and it goes in a review list first (pipeline/retrain_from_feedback.py), not straight into training.

function resetFeedback(data) {
  $("fb-q").textContent = labels.fbQ;
  $("fb-yes").textContent = labels.yes;
  $("fb-no").textContent = labels.no;
  $("fb-really").textContent = labels.really;
  $("fb-l-scam").textContent = labels.lScam;
  $("fb-l-safe").textContent = labels.lSafe;
  $("fb-consent-text").textContent = labels.fbConsent;
  $("fb-send").textContent = labels.send;

  $("fb").hidden = false;
  $("fb-form").hidden = true;
  $("fb-status").textContent = "";
  $("fb-consent").checked = false;
  // "No" on a scam result most likely means it was safe, and the other way round
  const opposite = data.verdict === "scam" ? "safe" : data.verdict === "safe" ? "scam" : null;
  document.querySelectorAll('input[name="fb-label"]').forEach((r) => (r.checked = r.value === opposite));
}

async function sendFeedback(correct) {
  if (!lastResult) return;
  const status = $("fb-status");
  const picked = document.querySelector('input[name="fb-label"]:checked');
  if (!correct && !picked) {
    status.style.color = "var(--scam)";
    status.textContent = labels.pick;
    return;
  }
  const consent = !correct && $("fb-consent").checked;
  try {
    const res = await fetch("/api/feedback", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        correct: correct,
        verdict: lastResult.verdict,
        scam_type: lastResult.scam_type,
        lang: lastResult.lang,
        label: correct ? null : picked.value,
        consent: consent,
        text: consent ? lastText : "",
        source: lastSource,
      }),
    });
    if (!res.ok) throw new Error(res.status);
    $("fb").hidden = true;
    $("fb-form").hidden = true;
    status.style.color = "";
    status.textContent = labels.thanks;
  } catch (err) {
    status.style.color = "var(--scam)";
    status.textContent = "Could not send. Try again in a minute.";
  }
}

// ---------- complaint helper ----------
// For people who already lost money. The steps are from 1930 / cybercrime.gov.in,
// and the complaint text is made in English (police stations and the portal take English).
// Nothing in this form is sent to our server, it stays on the phone.

const HELP = {
  en: {
    title: "Lost money or shared your details?",
    s1: "Call 1930 now. It works day and night. The sooner you call, the better the chance to stop the money.",
    s2: "Call your bank (the number on your card or passbook). Block your card, UPI and net banking.",
    s3: "File a complaint on cybercrime.gov.in, or at your nearest police station. Write down the complaint number you get.",
    s4: "Keep proof: screenshots of the chat, the caller's number, and the transaction ID (UTR) from your bank SMS or UPI app. Don't delete anything.",
    write: "Write your complaint",
    note: "Fill what you know. Satark makes the complaint text for you to copy into cybercrime.gov.in or take to the police. Nothing here is sent to us.",
    name: "Your name", mobile: "Your mobile number", when: "When did it happen?", amount: "Money lost (₹)",
    mode: "How was the money sent?", bank: "Your bank or UPI app", utr: "Transaction ID / UTR",
    to: "Money went to (UPI ID or account)", scammer: "Scammer's phone number, website or ID", story: "What happened? In your own words",
    make: "Make complaint text", copy: "Copy", share: "Share", copied: "Copied",
    modes: { upi: "UPI", bank: "Net banking / IMPS / NEFT", card: "Debit or credit card", wallet: "Wallet", none: "No money was sent" },
  },
  hinglish: {
    title: "Paise gaye ya details de di?",
    s1: "Abhi 1930 pe call karo. Ye din-raat chalta hai. Jitni jaldi call karoge, paise rukne ka utna zyada chance hai.",
    s2: "Apne bank ko call karo (card ya passbook pe likha number). Card, UPI aur net banking block karwao.",
    s3: "cybercrime.gov.in pe complaint karo, ya paas ke police station mein. Jo complaint number mile, use likh lo.",
    s4: "Saboot rakho: chat ke screenshots, call karne wale ka number, aur bank SMS ya UPI app se transaction ID (UTR). Kuch bhi delete mat karo.",
    write: "Apni complaint likho",
    note: "Jo pata hai wo bharo. Satark complaint ka text bana dega, jise aap cybercrime.gov.in mein copy kar sakte ho ya police ko de sakte ho. Ye humein nahi bheja jaata.",
    name: "Aapka naam", mobile: "Aapka mobile number", when: "Kab hua?", amount: "Kitne paise gaye (₹)",
    mode: "Paise kaise bheje?", bank: "Aapka bank ya UPI app", utr: "Transaction ID / UTR",
    to: "Paise kisko gaye (UPI ID ya account)", scammer: "Scammer ka number, website ya ID", story: "Kya hua? Apne shabdon mein",
    make: "Complaint ka text banao", copy: "Copy karo", share: "Share karo", copied: "Copy ho gaya",
    modes: { upi: "UPI", bank: "Net banking / IMPS / NEFT", card: "Debit ya credit card", wallet: "Wallet", none: "Paise nahi gaye" },
  },
  hi: {
    title: "पैसे चले गए या जानकारी दे दी?",
    s1: "अभी 1930 पर कॉल करें। यह दिन-रात चलता है। जितनी जल्दी कॉल करेंगे, पैसे रुकने की संभावना उतनी ज़्यादा है।",
    s2: "अपने बैंक को कॉल करें (कार्ड या पासबुक पर लिखा नंबर)। कार्ड, UPI और नेट बैंकिंग ब्लॉक करवाएं।",
    s3: "cybercrime.gov.in पर शिकायत करें, या पास के पुलिस स्टेशन में। जो शिकायत नंबर मिले, उसे लिख लें।",
    s4: "सबूत रखें: चैट के स्क्रीनशॉट, कॉल करने वाले का नंबर, और बैंक SMS या UPI ऐप से ट्रांज़ैक्शन ID (UTR)। कुछ भी डिलीट न करें।",
    write: "अपनी शिकायत लिखें",
    note: "जो पता है वह भरें। सतर्क शिकायत का टेक्स्ट बना देगा, जिसे आप cybercrime.gov.in में कॉपी कर सकते हैं या पुलिस को दे सकते हैं। यह हमें नहीं भेजा जाता।",
    name: "आपका नाम", mobile: "आपका मोबाइल नंबर", when: "कब हुआ?", amount: "कितने पैसे गए (₹)",
    mode: "पैसे कैसे भेजे?", bank: "आपका बैंक या UPI ऐप", utr: "ट्रांज़ैक्शन ID / UTR",
    to: "पैसे किसको गए (UPI ID या खाता)", scammer: "ठग का नंबर, वेबसाइट या ID", story: "क्या हुआ? अपने शब्दों में",
    make: "शिकायत का टेक्स्ट बनाएं", copy: "कॉपी करें", share: "शेयर करें", copied: "कॉपी हो गया",
    modes: { upi: "UPI", bank: "नेट बैंकिंग / IMPS / NEFT", card: "डेबिट या क्रेडिट कार्ड", wallet: "वॉलेट", none: "पैसे नहीं गए" },
  },
  kn: {
    title: "ಹಣ ಹೋಗಿದೆಯೇ ಅಥವಾ ವಿವರ ಕೊಟ್ಟಿದ್ದೀರಾ?",
    s1: "ಈಗಲೇ 1930 ಗೆ ಕರೆ ಮಾಡಿ. ಇದು ಹಗಲು-ರಾತ್ರಿ ಕೆಲಸ ಮಾಡುತ್ತದೆ. ಎಷ್ಟು ಬೇಗ ಕರೆ ಮಾಡುತ್ತೀರೋ, ಹಣ ತಡೆಯುವ ಅವಕಾಶ ಅಷ್ಟು ಹೆಚ್ಚು.",
    s2: "ನಿಮ್ಮ ಬ್ಯಾಂಕ್‌ಗೆ ಕರೆ ಮಾಡಿ (ಕಾರ್ಡ್ ಅಥವಾ ಪಾಸ್‌ಬುಕ್‌ನಲ್ಲಿರುವ ನಂಬರ್). ಕಾರ್ಡ್, UPI ಮತ್ತು ನೆಟ್ ಬ್ಯಾಂಕಿಂಗ್ ಬ್ಲಾಕ್ ಮಾಡಿಸಿ.",
    s3: "cybercrime.gov.in ನಲ್ಲಿ ಅಥವಾ ಹತ್ತಿರದ ಪೊಲೀಸ್ ಠಾಣೆಯಲ್ಲಿ ದೂರು ನೀಡಿ. ಸಿಗುವ ದೂರು ಸಂಖ್ಯೆಯನ್ನು ಬರೆದಿಟ್ಟುಕೊಳ್ಳಿ.",
    s4: "ಸಾಕ್ಷಿ ಇಟ್ಟುಕೊಳ್ಳಿ: ಚಾಟ್ ಸ್ಕ್ರೀನ್‌ಶಾಟ್‌ಗಳು, ಕರೆ ಮಾಡಿದವರ ನಂಬರ್, ಮತ್ತು ಬ್ಯಾಂಕ್ SMS ಅಥವಾ UPI ಆ್ಯಪ್‌ನ ವಹಿವಾಟು ID (UTR). ಏನನ್ನೂ ಅಳಿಸಬೇಡಿ.",
    write: "ನಿಮ್ಮ ದೂರು ಬರೆಯಿರಿ",
    note: "ನಿಮಗೆ ಗೊತ್ತಿರುವುದನ್ನು ತುಂಬಿ. ಸತರ್ಕ್ ದೂರಿನ ಪಠ್ಯವನ್ನು ಮಾಡಿಕೊಡುತ್ತದೆ, ಅದನ್ನು cybercrime.gov.in ಗೆ ಕಾಪಿ ಮಾಡಬಹುದು ಅಥವಾ ಪೊಲೀಸರಿಗೆ ಕೊಡಬಹುದು. ಇದು ನಮಗೆ ಕಳುಹಿಸಲ್ಪಡುವುದಿಲ್ಲ.",
    name: "ನಿಮ್ಮ ಹೆಸರು", mobile: "ನಿಮ್ಮ ಮೊಬೈಲ್ ನಂಬರ್", when: "ಯಾವಾಗ ನಡೆಯಿತು?", amount: "ಕಳೆದುಕೊಂಡ ಹಣ (₹)",
    mode: "ಹಣ ಹೇಗೆ ಕಳುಹಿಸಿದಿರಿ?", bank: "ನಿಮ್ಮ ಬ್ಯಾಂಕ್ ಅಥವಾ UPI ಆ್ಯಪ್", utr: "ವಹಿವಾಟು ID / UTR",
    to: "ಹಣ ಯಾರಿಗೆ ಹೋಯಿತು (UPI ID ಅಥವಾ ಖಾತೆ)", scammer: "ವಂಚಕನ ನಂಬರ್, ವೆಬ್‌ಸೈಟ್ ಅಥವಾ ID", story: "ಏನಾಯಿತು? ನಿಮ್ಮ ಮಾತುಗಳಲ್ಲಿ",
    make: "ದೂರಿನ ಪಠ್ಯ ಮಾಡಿ", copy: "ಕಾಪಿ ಮಾಡಿ", share: "ಹಂಚಿಕೊಳ್ಳಿ", copied: "ಕಾಪಿ ಆಯಿತು",
    modes: { upi: "UPI", bank: "ನೆಟ್ ಬ್ಯಾಂಕಿಂಗ್ / IMPS / NEFT", card: "ಡೆಬಿಟ್ ಅಥವಾ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್", wallet: "ವಾಲೆಟ್", none: "ಹಣ ಹೋಗಿಲ್ಲ" },
  },
  ta: {
    title: "பணம் போய்விட்டதா அல்லது விவரங்களைக் கொடுத்துவிட்டீர்களா?",
    s1: "இப்போதே 1930-ஐ அழையுங்கள். இது இரவு பகல் எப்போதும் இயங்கும். எவ்வளவு சீக்கிரம் அழைக்கிறீர்களோ, பணத்தைத் தடுக்கும் வாய்ப்பு அவ்வளவு அதிகம்.",
    s2: "உங்கள் வங்கியை அழையுங்கள் (கார்டு அல்லது பாஸ்புக்கில் உள்ள எண்). கார்டு, UPI மற்றும் நெட் பேங்கிங்கை முடக்குங்கள்.",
    s3: "cybercrime.gov.in-ல் அல்லது அருகிலுள்ள காவல் நிலையத்தில் புகார் செய்யுங்கள். கிடைக்கும் புகார் எண்ணை எழுதி வைத்துக்கொள்ளுங்கள்.",
    s4: "ஆதாரங்களை வைத்திருங்கள்: சாட் ஸ்கிரீன்ஷாட்கள், அழைத்தவரின் எண், வங்கி SMS அல்லது UPI ஆப்பில் உள்ள பரிவர்த்தனை ID (UTR). எதையும் நீக்காதீர்கள்.",
    write: "உங்கள் புகாரை எழுதுங்கள்",
    note: "தெரிந்ததை நிரப்புங்கள். சதர்க் புகார் உரையை உருவாக்கும், அதை cybercrime.gov.in-ல் நகலெடுத்து ஒட்டலாம் அல்லது காவல்துறையிடம் கொடுக்கலாம். இது எங்களுக்கு அனுப்பப்படாது.",
    name: "உங்கள் பெயர்", mobile: "உங்கள் மொபைல் எண்", when: "எப்போது நடந்தது?", amount: "இழந்த பணம் (₹)",
    mode: "பணம் எப்படி அனுப்பப்பட்டது?", bank: "உங்கள் வங்கி அல்லது UPI ஆப்", utr: "பரிவர்த்தனை ID / UTR",
    to: "பணம் யாருக்குப் போனது (UPI ID அல்லது கணக்கு)", scammer: "மோசடி செய்தவரின் எண், இணையதளம் அல்லது ID", story: "என்ன நடந்தது? உங்கள் வார்த்தைகளில்",
    make: "புகார் உரையை உருவாக்கு", copy: "நகலெடு", share: "பகிர்", copied: "நகலெடுக்கப்பட்டது",
    modes: { upi: "UPI", bank: "நெட் பேங்கிங் / IMPS / NEFT", card: "டெபிட் அல்லது கிரெடிட் கார்டு", wallet: "வாலட்", none: "பணம் போகவில்லை" },
  },
  te: {
    title: "డబ్బు పోయిందా లేదా వివరాలు ఇచ్చేశారా?",
    s1: "ఇప్పుడే 1930కి కాల్ చేయండి. ఇది రాత్రింబవళ్లు పనిచేస్తుంది. ఎంత త్వరగా కాల్ చేస్తే, డబ్బు ఆపే అవకాశం అంత ఎక్కువ.",
    s2: "మీ బ్యాంక్‌కి కాల్ చేయండి (కార్డ్ లేదా పాస్‌బుక్‌పై ఉన్న నంబర్). కార్డ్, UPI, నెట్ బ్యాంకింగ్ బ్లాక్ చేయించండి.",
    s3: "cybercrime.gov.inలో లేదా దగ్గరి పోలీస్ స్టేషన్‌లో ఫిర్యాదు చేయండి. వచ్చే ఫిర్యాదు నంబర్‌ని రాసి పెట్టుకోండి.",
    s4: "ఆధారాలు ఉంచుకోండి: చాట్ స్క్రీన్‌షాట్‌లు, కాల్ చేసిన వారి నంబర్, బ్యాంక్ SMS లేదా UPI యాప్‌లోని లావాదేవీ ID (UTR). ఏదీ డిలీట్ చేయకండి.",
    write: "మీ ఫిర్యాదు రాయండి",
    note: "మీకు తెలిసింది నింపండి. సతర్క్ ఫిర్యాదు టెక్స్ట్ తయారు చేస్తుంది, దాన్ని cybercrime.gov.inలో కాపీ చేయవచ్చు లేదా పోలీసులకు ఇవ్వవచ్చు. ఇది మాకు పంపబడదు.",
    name: "మీ పేరు", mobile: "మీ మొబైల్ నంబర్", when: "ఎప్పుడు జరిగింది?", amount: "పోయిన డబ్బు (₹)",
    mode: "డబ్బు ఎలా పంపారు?", bank: "మీ బ్యాంక్ లేదా UPI యాప్", utr: "లావాదేవీ ID / UTR",
    to: "డబ్బు ఎవరికి వెళ్లింది (UPI ID లేదా ఖాతా)", scammer: "మోసగాడి నంబర్, వెబ్‌సైట్ లేదా ID", story: "ఏం జరిగింది? మీ మాటల్లో",
    make: "ఫిర్యాదు టెక్స్ట్ తయారు చేయండి", copy: "కాపీ", share: "షేర్", copied: "కాపీ అయింది",
    modes: { upi: "UPI", bank: "నెట్ బ్యాంకింగ్ / IMPS / NEFT", card: "డెబిట్ లేదా క్రెడిట్ కార్డ్", wallet: "వాలెట్", none: "డబ్బు పోలేదు" },
  },
};

function helpText() {
  if (lastResult && HELP[lastResult.lang]) return HELP[lastResult.lang];
  return HELP[$("lang").value] || HELP.en;
}

function openHelp() {
  const t = helpText();
  $("help-title").textContent = t.title;
  ["s1", "s2", "s3", "s4"].forEach((k) => ($("help-" + k).textContent = t[k]));
  $("help-write").textContent = t.write;
  $("help-note").textContent = t.note;
  document.querySelectorAll("[data-h]").forEach((el) => (el.textContent = t[el.dataset.h]));
  [...$("h-mode").options].forEach((o) => { if (o.value) o.textContent = t.modes[o.value]; });
  $("help-make").textContent = t.make;
  $("help-copy").textContent = t.copy;
  $("help-share").textContent = t.share;
  $("help").hidden = false;
  $("help").scrollIntoView({ behavior: scrollBehavior(), block: "start" });
}

const MODE_EN = HELP.en.modes;

function complaintText() {
  const v = (id) => $(id).value.trim();
  const name = v("h-name");
  const lines = ["Subject: Complaint about online fraud", "", "To,", "The Cyber Crime Cell / Station House Officer", ""];

  let intro = name ? "I, " + name + (v("h-mobile") ? " (mobile " + v("h-mobile") + ")," : ",") : "I";
  lines.push(intro + " want to report an online fraud.", "");

  if (v("h-story")) lines.push("What happened:", v("h-story"), "");

  const facts = [];
  if (v("h-when")) {
    const d = new Date(v("h-when"));
    facts.push(["Date and time", isNaN(d) ? v("h-when") :
      d.toLocaleString("en-IN", { day: "numeric", month: "long", year: "numeric", hour: "numeric", minute: "2-digit" })]);
  }
  const amount = Number(v("h-amount"));
  if (amount > 0) facts.push(["Money lost", "Rs " + formatNumber(amount)]);
  if (v("h-mode")) facts.push(["Paid by", MODE_EN[v("h-mode")]]);
  if (v("h-bank")) facts.push(["My bank / UPI app", v("h-bank")]);
  if (v("h-utr")) facts.push(["Transaction ID / UTR", v("h-utr")]);
  if (v("h-to")) facts.push(["Money went to (UPI ID / account)", v("h-to")]);
  if (v("h-scammer")) facts.push(["Scammer's number / website / ID", v("h-scammer")]);
  if (v("h-mobile") && !name) facts.push(["My mobile number", v("h-mobile")]); // with a name it is in the first line
  if (facts.length) {
    facts.forEach(([k, val]) => lines.push(k + ": " + val));
    lines.push("");
  }

  // the message they checked on Satark, as proof
  if (lastResult && lastResult.verdict !== "safe" && lastText) {
    lines.push("The message I received:", '"' + lastText.trim() + '"');
    const type = lastResult.type_name_en ? ": " + lastResult.type_name_en : "";
    lines.push("(Satark, a scam-check app, marked it as " + (lastResult.verdict === "scam" ? "a scam" : "suspicious") + type + ".)", "");
  }

  const lost = amount > 0 || ["upi", "bank", "card", "wallet"].includes(v("h-mode"));
  lines.push("I have kept the screenshots of the messages" + (lost ? " and the payment" : "") + ".");
  lines.push(lost ? "Please help me stop the money and get it back, and take action against the people who did this."
                  : "Please take action against the people who did this.");
  lines.push("", "Thank you,");
  if (name) lines.push(name);
  lines.push(new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" }));
  return lines.join("\n");
}

function makeComplaint(e) {
  e.preventDefault();
  $("help-text").value = complaintText();
  $("help-out").hidden = false;
  $("help-text").scrollIntoView({ behavior: scrollBehavior(), block: "center" });
}

async function copyComplaint() {
  const t = helpText();
  try {
    await navigator.clipboard.writeText($("help-text").value);
  } catch (err) {
    $("help-text").select(); // old browsers: at least select it so they can copy by hand
    document.execCommand("copy");
  }
  $("help-copy").textContent = t.copied;
  setTimeout(() => ($("help-copy").textContent = t.copy), 2500);
}

async function shareComplaint() {
  if (navigator.share) {
    try { await navigator.share({ text: $("help-text").value }); } catch (err) { /* closed */ }
  } else {
    copyComplaint();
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
    .filter((line) => !/^(?=\S*\d)[\w'’:.]{3,7}\s?(am|pm)$/i.test(line)) // a bubble time read wrong, like "1'1:U3 am"
    .filter((line) => !/contact info|last seen/i.test(line) && !/^\+?[\dxX\s-]{8,}$/.test(line)) // chat header
    .filter((line) => (line.replace(/[xX]/g, "").match(/\p{L}/gu) || []).length >= 3) // "+91 98XXX X1234" is not a sentence
    .join(" "); // line breaks in a chat bubble are just wrapping, not real new lines
}

// ---------- QR codes in the screenshot ----------
// "Scan this QR to receive your refund" is a common trick: a UPI QR can only take money
// from the person who scans it. Chrome on Android has a QR reader built in (BarcodeDetector),
// other browsers get jsQR from the CDN the first time. Also done on the phone, like the OCR.

const JSQR_JS = "https://cdn.jsdelivr.net/npm/jsqr@1.4.0/dist/jsQR.js";

async function findQrCodes(bitmap) {
  // returns [{ data, box }] with the box in the image's own pixels
  try {
    if ("BarcodeDetector" in window) {
      const formats = await BarcodeDetector.getSupportedFormats();
      if (formats.includes("qr_code")) {
        const found = await new BarcodeDetector({ formats: ["qr_code"] }).detect(bitmap);
        const seen = new Set();
        return found.filter((c) => c.rawValue && !seen.has(c.rawValue) && seen.add(c.rawValue)).slice(0, 5)
          .map((c) => ({ data: c.rawValue, box: c.boundingBox }));
      }
    }
    if (!window.jsQR) await loadScript(JSQR_JS);
    // big screenshots are slow for jsQR, 2000 px is enough for a QR on a phone screen
    const scale = Math.min(1, 2000 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const code = jsQR(pixels.data, pixels.width, pixels.height, { inversionAttempts: "attemptBoth" });
    if (!code || !code.data) return [];
    const pts = ["topLeftCorner", "topRightCorner", "bottomLeftCorner", "bottomRightCorner"].map((k) => code.location[k]);
    const xs = pts.map((pt) => pt.x / scale);
    const ys = pts.map((pt) => pt.y / scale);
    const x = Math.min(...xs);
    const y = Math.min(...ys);
    return [{ data: code.data, box: { x: x, y: y, width: Math.max(...xs) - x, height: Math.max(...ys) - y } }];
  } catch (err) {
    console.log("qr", err);
    return []; // no QR reader is fine, the text check still works
  }
}

function hideQrCodes(bitmap, found) {
  // tesseract reads the QR pattern as junk letters ("[=] नगर My hu ps"), so paint it white first
  const canvas = document.createElement("canvas");
  canvas.width = bitmap.width;
  canvas.height = bitmap.height;
  const ctx = canvas.getContext("2d");
  ctx.drawImage(bitmap, 0, 0);
  ctx.fillStyle = "#fff";
  found.forEach(({ box }) => {
    const pad = box.width * 0.12 + 4;
    ctx.fillRect(box.x - pad, box.y - pad, box.width + 2 * pad, box.height + 2 * pad);
  });
  return canvas;
}

async function readScreenshot(image) {
  if (ocrBusy) return;
  ocrBusy = true;
  $("form-error").textContent = "";
  toolStatus("Reading the screenshot...");
  try {
    let found = [];
    let ocrImage = image;
    try {
      const bitmap = await createImageBitmap(image);
      found = await findQrCodes(bitmap);
      if (found.length) ocrImage = hideQrCodes(bitmap, found);
    } catch (err) {
      console.log("qr", err); // an old browser without createImageBitmap, read the text only
    }
    const qr = found.map((f) => f.data);
    const worker = await getOcrWorker(OCR_LANGS[$("in-lang").value] || OCR_LANGS.en);
    const { data } = await worker.recognize(ocrImage);
    const text = cleanOcrText(data.text || "");
    if (text.length < 10 && !qr.length) {
      toolStatus("Could not read any message in this image. Try a clearer screenshot, or pick the right language.", true);
      return;
    }
    $("msg").value = text.length >= 10 ? text : "";
    inputSource = "screenshot";
    shotQr = qr;
    // tesseract's telugu model is weak (our test: about 60% of letters wrong)
    const te = $("in-lang").value === "te";
    let note = te
      ? "Telugu screenshots are not read well yet. Please check the text above, or paste the message instead."
      : "Text read from the screenshot. You can fix any wrong word above and check again.";
    if (qr.length) note = "Found a QR code in the image, it is checked too. " + note;
    toolStatus(note, te);
    await checkMessage($("msg").value, { qr: qr, source: "screenshot" });
  } catch (err) {
    console.log(err);
    toolStatus("Could not read the screenshot. Check your internet and try again.", true);
  } finally {
    ocrBusy = false;
  }
}

// ---------- voice notes and call recordings ----------
// The Speak button needs someone talking live. For a WhatsApp voice note or a saved call
// recording, the audio file goes to our server, Whisper (on Groq) turns it into text,
// and the audio is thrown away. Only the text is checked, same as typing it.

const GROQ_FORMATS = /\.(flac|mp3|mp4|mpeg|mpga|m4a|ogg|oga|opus|wav|webm)$/i;
const MAX_AUDIO_UPLOAD = 24 * 1024 * 1024; // groq takes up to 25 MB
const MAX_AUDIO_SECONDS = 300;             // the first 5 minutes is enough to catch the trick
let voiceBusy = false;

function audioSeconds(file) {
  // length of the recording, or null if the browser can't tell
  return new Promise((resolve) => {
    const a = document.createElement("audio");
    const url = URL.createObjectURL(file);
    let done = false;
    const finish = (v) => {
      if (done) return;
      done = true;
      URL.revokeObjectURL(url);
      resolve(v);
    };
    a.preload = "metadata";
    a.onloadedmetadata = () => finish(Number.isFinite(a.duration) ? a.duration : null);
    a.onerror = () => finish(null);
    setTimeout(() => finish(null), 5000);
    a.src = url;
  });
}

async function toWav16k(file, maxSeconds) {
  // decode on the phone at 16 kHz mono (what Whisper uses anyway) and keep only the start.
  // Used for formats Groq does not take (.amr, .aac, .3gp) and for long recordings.
  const Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  let ctx;
  try { ctx = new Offline(1, 16000, 16000); } catch (e) { ctx = new Offline(1, 22050, 22050); } // old safari
  const buf = await file.arrayBuffer();
  const audio = await new Promise((resolve, reject) => ctx.decodeAudioData(buf, resolve, reject));
  const rate = audio.sampleRate;
  const n = Math.min(audio.length, maxSeconds * rate);
  const mono = new Float32Array(n);
  for (let c = 0; c < audio.numberOfChannels; c++) {
    const ch = audio.getChannelData(c);
    for (let i = 0; i < n; i++) mono[i] += ch[i] / audio.numberOfChannels;
  }
  // 16 bit PCM wav file
  const out = new DataView(new ArrayBuffer(44 + n * 2));
  const word = (pos, s) => { for (let i = 0; i < s.length; i++) out.setUint8(pos + i, s.charCodeAt(i)); };
  word(0, "RIFF"); out.setUint32(4, 36 + n * 2, true); word(8, "WAVE");
  word(12, "fmt "); out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, rate, true); out.setUint32(28, rate * 2, true); out.setUint16(32, 2, true); out.setUint16(34, 16, true);
  word(36, "data"); out.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) {
    const s = Math.max(-1, Math.min(1, mono[i]));
    out.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return { blob: new Blob([out], { type: "audio/wav" }), cut: audio.length > n };
}

async function readVoiceNote(file) {
  if (voiceBusy) return;
  voiceBusy = true;
  $("form-error").textContent = "";
  try {
    if (file.size > 150 * 1024 * 1024) {
      toolStatus("This recording is too big. A few minutes of it is enough, please cut it and try again.", true);
      return;
    }
    toolStatus("Getting the recording ready...");
    const name = file.name || "voice-note.ogg";
    let upload = file;
    let uploadName = name;
    let cut = false;
    const secs = await audioSeconds(file);
    if (!GROQ_FORMATS.test(name) || file.size > MAX_AUDIO_UPLOAD || (secs && secs > MAX_AUDIO_SECONDS + 5)) {
      try {
        const wav = await toWav16k(file, MAX_AUDIO_SECONDS);
        upload = wav.blob;
        uploadName = "voice-note.wav";
        cut = wav.cut;
      } catch (err) {
        console.log(err);
        if (!GROQ_FORMATS.test(name) || file.size > MAX_AUDIO_UPLOAD) {
          toolStatus("This phone could not open this audio file. Try an mp3, m4a or opus file, or type what was said.", true);
          return;
        }
        // could not cut it, the file as it is will do
      }
    }

    toolStatus("Listening to the recording... (a few seconds)");
    const form = new FormData();
    form.append("file", upload, uploadName);
    form.append("lang", $("in-lang").value);
    const res = await fetch("/api/transcribe", { method: "POST", body: form });
    const problems = {
      400: "This recording looks empty.",
      413: "This recording is too big. Please send a shorter one.",
      429: "Too many voice notes right now. Please wait a minute and try again.",
      503: "Voice notes are switched off right now. Please type what was said.",
    };
    if (problems[res.status]) {
      toolStatus(problems[res.status], true);
      return;
    }
    if (!res.ok) throw new Error("server said " + res.status);
    const text = ((await res.json()).text || "").trim();
    if (text.length < 5) {
      toolStatus("Could not hear any words in this recording.", true);
      return;
    }
    $("msg").value = text;
    inputSource = "voice";
    shotQr = [];
    toolStatus("This is what we heard. You can fix any wrong word above and check again." +
      (cut ? " Only the first 5 minutes were used." : ""));
    await checkMessage(text, { source: "voice" });
  } catch (err) {
    console.log(err);
    toolStatus("Could not read the recording. Check your internet and try again.", true);
  } finally {
    voiceBusy = false;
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
      inputSource = "voice";
      shotQr = [];
      checkMessage(text, { source: "voice" });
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
  const parts = [d.verdict_text, d.summary];
  if (d.qr && d.qr.length) parts.push(d.qr[0].text); // "this QR is for paying money to ..."
  parts.push(d.tip);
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

// ---------- stats and optional features ----------

async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    const s = await res.json();
    if (s.checked > 0) {
      $("counter").textContent = formatNumber(s.checked) + (s.checked === 1 ? " message" : " messages") + " checked so far, " +
        formatNumber(s.flagged) + " flagged as scam or suspicious.";
    }
  } catch (e) { /* not important */ }
}

async function loadFeatures() {
  // voice notes need a Groq key and the WhatsApp number needs the bot set up,
  // so the server tells us what is switched on
  try {
    const f = await (await fetch("/api/features")).json();
    $("voice-tool").hidden = !f.voice_notes;
    if (f.whatsapp_number) {
      const n = f.whatsapp_number;
      $("wa-link").href = "https://wa.me/" + n + "?text=" + encodeURIComponent("Hi");
      $("wa-link").textContent = /^91\d{10}$/.test(n) ? "+91 " + n.slice(2, 7) + " " + n.slice(7) : "+" + n;
      $("wa-line").hidden = false;
    }
  } catch (e) { /* the page works without these */ }
}

// ---------- wire up ----------

$("check-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = $("msg").value.trim();
  if (text.length < 5 && !shotQr.length) {
    $("form-error").textContent = "Paste a message first (at least a few words).";
    return;
  }
  checkMessage(text, { qr: shotQr, source: inputSource });
});

// a new message typed or pasted in the box is not the screenshot or voice note any more
$("msg").addEventListener("paste", () => {
  inputSource = "text";
  shotQr = [];
});
$("msg").addEventListener("input", () => {
  if (!$("msg").value.trim()) {
    inputSource = "text";
    shotQr = [];
  }
});

document.querySelectorAll(".chip[data-example]").forEach((chip) => {
  chip.addEventListener("click", () => {
    $("msg").value = EXAMPLES[chip.dataset.example];
    inputSource = "text";
    shotQr = [];
    checkMessage($("msg").value);
  });
});

$("shot-input").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) readScreenshot(file);
  e.target.value = ""; // so the same file can be picked again
});

$("voice-input").addEventListener("change", (e) => {
  const file = e.target.files[0];
  if (file) readVoiceNote(file);
  e.target.value = "";
});

// on a laptop you can also paste a screenshot (Ctrl+V) straight into the page
document.addEventListener("paste", (e) => {
  const item = [...(e.clipboardData ? e.clipboardData.items : [])].find((i) => i.type.startsWith("image/"));
  if (item) {
    e.preventDefault();
    readScreenshot(item.getAsFile());
  }
});

async function loadSample(path) {
  $("in-lang").value = "en";
  const res = await fetch(path);
  readScreenshot(await res.blob());
}
$("sample-shot").addEventListener("click", () => loadSample("/static/samples/fake_challan.png"));
$("sample-qr").addEventListener("click", () => loadSample("/static/samples/qr_refund.png"));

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

$("fb-yes").addEventListener("click", () => sendFeedback(true));
$("fb-no").addEventListener("click", () => {
  $("fb-form").hidden = false;
  $("fb-status").textContent = "";
});
$("fb-form").addEventListener("submit", (e) => {
  e.preventDefault();
  sendFeedback(false);
});

$("complaint-open").addEventListener("click", openHelp);
$("help-link").addEventListener("click", (e) => {
  e.preventDefault();
  openHelp();
});
$("help-form").addEventListener("submit", makeComplaint);
$("help-copy").addEventListener("click", copyComplaint);
$("help-share").addEventListener("click", shareComplaint);

// text shared from another app (android share sheet) comes as ?text=
const shared = new URLSearchParams(location.search).get("text");
if (shared) {
  $("msg").value = shared;
  checkMessage(shared);
}

loadStats();
loadFeatures();

if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}
