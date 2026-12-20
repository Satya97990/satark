// Satark trends page: which scam types are going up. Numbers come from /api/trends
// (only counts are stored: verdict, scam type, language, website/WhatsApp. Never the message.)

const $ = (id) => document.getElementById(id);
const fmt = (n) => new Intl.NumberFormat("en-IN").format(n);

const LANG_NAMES = { en: "English", hinglish: "Hinglish", hi: "Hindi", kn: "Kannada", ta: "Tamil", te: "Telugu" };
const CHANNEL_NAMES = { web: "Website", whatsapp: "WhatsApp" };
const SOURCE_NAMES = { text: "Typed or pasted", screenshot: "Screenshot", voice: "Voice" };

function periodName(days) {
  return days === 7 ? "week" : days + " days";
}

function compare(now, before, days) {
  const p = periodName(days);
  if (!now && !before) return "";
  if (!before) return "none in the " + p + " before";
  const d = now - before;
  if (d === 0) return "same as the " + p + " before";
  return fmt(Math.abs(d)) + (d > 0 ? " more" : " fewer") + " than the " + p + " before";
}

function dayName(iso, long) {
  const d = new Date(iso + "T12:00:00");
  return d.toLocaleDateString("en-IN", long ? { weekday: "short", day: "numeric", month: "short" } : { day: "numeric", month: "short" });
}

function cell(row, text, cls, tag) {
  const td = document.createElement(tag || "td");
  td.textContent = text;
  if (cls) td.className = cls;
  row.appendChild(td);
  return td;
}

function mixLine(title, counts, names) {
  const total = Object.values(counts).reduce((a, b) => a + b, 0);
  if (!total) return null;
  const parts = Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .map(([k, n]) => (names[k] || k) + " " + Math.round((n / total) * 100) + "%");
  const p = document.createElement("p");
  const b = document.createElement("strong");
  b.textContent = title + ": ";
  p.append(b, parts.join(" · "));
  return p;
}

// ---------- bars, one per day ----------

function showTip(slot, day, n) {
  const tip = $("tooltip");
  tip.innerHTML = "";
  const strong = document.createElement("strong");
  strong.textContent = fmt(n);
  tip.append(strong, " " + (n === 1 ? "message" : "messages") + ", " + day);
  const chart = $("chart").getBoundingClientRect();
  const r = slot.querySelector(".bar").getBoundingClientRect();
  tip.style.left = Math.min(Math.max(r.left - chart.left + r.width / 2, 70), chart.width - 70) + "px";
  tip.style.top = (r.top - chart.top - 8) + "px"; // just above the bar
  tip.hidden = false;
}

function hideTip() {
  $("tooltip").hidden = true;
}

function drawDays(daily, days) {
  hideTip();
  const bars = $("bars");
  const axis = $("axis");
  bars.innerHTML = "";
  axis.innerHTML = "";
  const max = Math.max(...daily.map((d) => d.flagged), 0);
  const top = daily.findIndex((d) => d.flagged === max && max > 0);
  const step = Math.ceil(daily.length / 6); // about 6 dates under the bars

  daily.forEach((d, i) => {
    const slot = document.createElement("div");
    slot.className = "bar-slot" + (i < daily.length - days ? " old" : "");
    slot.tabIndex = 0;
    slot.setAttribute("role", "img");
    slot.setAttribute("aria-label", dayName(d.day, true) + ": " + d.flagged + " scam or suspicious");
    if (i === top) {
      const cap = document.createElement("span"); // only the highest day gets its number on top
      cap.className = "cap";
      cap.textContent = fmt(d.flagged);
      slot.appendChild(cap);
    }
    const bar = document.createElement("div");
    bar.className = "bar";
    bar.style.height = max ? (d.flagged / max) * 82 + "%" : "0";
    slot.appendChild(bar);
    const label = dayName(d.day, true);
    slot.addEventListener("pointerenter", () => showTip(slot, label, d.flagged));
    slot.addEventListener("focus", () => showTip(slot, label, d.flagged));
    slot.addEventListener("pointerleave", hideTip);
    slot.addEventListener("blur", hideTip);
    bars.appendChild(slot);

    const a = document.createElement("span");
    a.textContent = (daily.length - 1 - i) % step === 0 ? dayName(d.day) : "";
    axis.appendChild(a);
  });

  // same numbers as a table, for screen readers and anyone who wants the exact counts
  const table = $("day-table");
  table.innerHTML = "";
  const head = table.insertRow();
  cell(head, "Day", "", "th");
  cell(head, "Scam or suspicious", "n", "th");
  daily.slice().reverse().forEach((d) => {
    const row = table.insertRow();
    cell(row, dayName(d.day, true));
    cell(row, fmt(d.flagged), "n");
  });
  document.querySelectorAll(".k-days").forEach((el) => (el.textContent = days));
}

// ---------- the page ----------

function render(d) {
  const days = d.days;
  $("title").textContent = days === 7 ? "Scams this week" : "Scams this month";

  $("t-checked").textContent = fmt(d.checks_this_week);
  $("t-flagged").textContent = fmt(d.flagged_this_week);
  $("t-checked-d").textContent = compare(d.checks_this_week, d.checks_last_week, days);
  $("t-flagged-d").textContent = compare(d.flagged_this_week, d.flagged_last_week, days);

  // rising scam types
  const rising = $("rising");
  rising.innerHTML = "";
  d.rising.forEach((r) => {
    const li = document.createElement("li");
    const left = document.createElement("span");
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = r.name;
    const sub = document.createElement("span");
    sub.className = "sub";
    sub.textContent = fmt(r.this_week) + " this " + periodName(days) + ", " + fmt(r.last_week) + " the " + periodName(days) + " before" +
      (r.reports ? ", " + fmt(r.reports) + (r.reports === 1 ? " report" : " reports") : "");
    left.append(name, sub);
    const more = document.createElement("span");
    more.className = "more";
    more.textContent = "+" + fmt(r.change);
    li.append(left, more);
    rising.appendChild(li);
  });
  const empty = $("rising-empty");
  empty.hidden = d.rising.length > 0;
  empty.textContent = d.checks_this_week === 0
    ? "No messages checked in this period yet. Check a message, and it shows up here."
    : "Nothing is clearly rising right now.";

  drawDays(d.daily, days);

  // every scam type
  const table = $("types");
  table.innerHTML = "";
  const head = table.insertRow();
  cell(head, "Scam type", "", "th");
  cell(head, days === 7 ? "This week" : "Last " + days + " days", "n", "th");
  cell(head, days === 7 ? "Week before" : days + " days before", "n", "th");
  cell(head, "Change", "n", "th");
  cell(head, "Reports", "n", "th");
  d.types.forEach((t) => {
    const row = table.insertRow();
    cell(row, t.name);
    cell(row, fmt(t.this_week), "n");
    cell(row, fmt(t.last_week), "n");
    cell(row, t.change > 0 ? "+" + fmt(t.change) : t.change < 0 ? "−" + fmt(-t.change) : "0", "n" + (t.change > 0 ? " up" : ""));
    cell(row, fmt(t.reports), "n");
  });
  table.hidden = d.types.length === 0;
  $("types-empty").hidden = d.types.length > 0;

  // website / WhatsApp, typed / screenshot / voice, languages
  const mix = $("mix");
  mix.innerHTML = "";
  [mixLine("Where", d.by_channel, CHANNEL_NAMES),
   mixLine("How", d.by_source, SOURCE_NAMES),
   mixLine("Language of scam messages", d.by_lang, LANG_NAMES)]
    .filter(Boolean).forEach((p) => mix.appendChild(p));
  if (!mix.children.length) mix.textContent = "Nothing yet in this period.";

  // when counting started, so a short history is not read as a trend
  const since = new Date(d.since + "T00:00:00");
  const start = new Date(Date.now() - 2 * days * 86400000);
  let note = "Updated " + new Date(d.updated).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) + ".";
  if (since > start) {
    note += " Satark started counting on " + since.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" }) +
      ", so the period before is not complete yet.";
  }
  $("note").textContent = note;
}

async function load() {
  const days = Number($("days").value);
  $("body").classList.add("loading"); // keep the old numbers on screen while the new ones load
  try {
    const res = await fetch("/api/trends?days=" + days);
    if (!res.ok) throw new Error("server said " + res.status);
    render(await res.json());
  } catch (err) {
    console.log(err);
    $("note").textContent = "Could not load the numbers. Try again in a minute.";
  } finally {
    $("body").classList.remove("loading");
  }
}

$("days").addEventListener("change", load);
load();
