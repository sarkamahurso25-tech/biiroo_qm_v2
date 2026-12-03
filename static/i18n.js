const LANGS = {
  om: {
    label: "Afaan Oromoo", speechLang: "om-ET", dir: "ltr",
    systemTitle: "Sirna Bulchiinsa Dabaree Ammayyaa",
    kioskTitle: "Tikeetii Fudhachuu (Kiosk)",
    tvTitle: "TV Screen (Sagalee Waliin)",
    counterTitle: "Kaawuntara (1-30)",
    miniTitle: "Mini Screen",
    printCenterTitle: "Print Center — Maxxansa Tikeetii",
    adminTitle: "Daashboordii fi Bulchiinsa",
    selectDirectorate: "1. Dayrektara Filadhaa",
    selectService: "2. Tajaajila Filadhaa (Click Godhaa)",
    noDirectorates: "Dayrektarri hin galmoofne. Admin irraa uumaa.",
    noServices: "Dayrektara kana jalatti tajaajilli hin jiru.",
    queueNumLabel: "Lakkoofsa Dabaree",
    aheadLabel: "Isin dura kan jiran",
    printFooterNote: "Maaloo tikeetii keessan qabadhaa, lakkoofsa counter isin waamu hordofaa!",
    ticketIssued: "Tikeetiin keessan ba'eera",
    ticketNo: "Lakkoofsa Tikeetii", serviceLabel: "Tajaajila",
    directorateLabel: "Dayrektara", counterLabel: "Counter",
    employeeLabel: "Hojjetaa", waitingCount: "Eeggataa jiru",
    callNext: "Tikeetii Itti Aanu Waami",
    transferNext: "Gara Tajaajila Itti Aanuutti Dabarsi",
    printTicket: "Tikeetii Maxxansi (Print)", testVoiceBtn: "Sagalee Qori (Test)",
    closeBtn: "Cufi", nowServing: "Amma Keessummeeffamaa Jira",
    waitingList: "Tikeetiiwwan Eeggataa Jiran",
    soundToggleOn: "Sagalee: Bani'aa", soundToggleOff: "Sagalee: Cufaa",
    dirNamePlaceholder: "Maqaa Dayrektaraa", addBtn: "Uumi (Create)",
    editBtn: "Gulaali (Edit)", deleteBtn: "Haqi (Delete)",
    srvCodePlaceholder: "Koodii (fkn YSC)", srvNamePlaceholder: "Maqaa Tajaajilaa",
    cntNumPlaceholder: "Lakkoofsa Counter (fkn 1)",
    empPhonePlaceholder: "Bilbila Hojjetaa (fkn 09...)",
    empNamePlaceholder: "Maqaa Hojjetaa",
    addEmpBtn: "Add Employee",
    allDirsOption: "Dayrektara Hunda",
    tvManageTitle: "Bulchiinsa TV Screen Guddaa",
    tvTitlePlaceholder: "Maqaa TV (fkn TV 1)",
    openKiosk: "Kiosk", openTv: "TV Screen", openCounter: "Counter",
    openPrint: "Print Center", openAdmin: "Admin"
  },
  am: {
    label: "አማርኛ", speechLang: "am-ET", dir: "ltr",
    systemTitle: "ዘመናዊ የወረፋ አስተዳደር ስርዓት",
    kioskTitle: "የወረፋ ቁጥር ይውሰዱ (Kiosk)",
    tvTitle: "የቲቪ ስክሪን (+ ድምጽ)",
    counterTitle: "የካውንተር መስኮት (1-30)",
    miniTitle: "ሚኒ ስክሪን",
    printCenterTitle: "Print Center — የቲኬት ማተሚያ ማዕከል",
    adminTitle: "ዳሽቦርድ እና አስተዳደር",
    selectDirectorate: "1. ዳይሬክቶሬት ይምረጡ",
    selectService: "2. አገልግሎት ይምረጡ (ክሊክ ያድርጉ)",
    noDirectorates: "ምንም ዳይሬክቶሬት አልተመዘገበም። በአስተዳደር ይፍጠሩ።",
    noServices: "በዚህ ዳይሬክቶሬት ስር አገልግሎት የለም።",
    queueNumLabel: "የወረፋ ቁጥር",
    aheadLabel: "ከእርስዎ በፊት ያሉ",
    printFooterNote: "እባክዎ በቲኬት ስክሪን በተገኘ በትክክል ስክሪን ቁጥርዎን ይከታተሉ!",
    ticketIssued: "ቲኬትዎ ተሰጥቷል",
    ticketNo: "የቲኬት ቁጥር", serviceLabel: "አገልግሎት",
    directorateLabel: "ዳይሬክቶሬት", counterLabel: "ካውንተር",
    employeeLabel: "ሰራተኛ", waitingCount: "በመጠባበቅ ላይ",
    callNext: "ቀጣይ ቲኬት ጥራ",
    transferNext: "ወደ ቀጣይ አገልግሎት አስተላልፍ",
    printTicket: "ቲኬት አትም (Print)", testVoiceBtn: "ድምጽ ይሞክሩ",
    closeBtn: "ዝጋ", nowServing: "አሁን በማስተናገድ ላይ ያለ",
    waitingList: "በመጠባበቅ ላይ ያሉ ቲኬቶች",
    soundToggleOn: "ድምጽ: ክፍት", soundToggleOff: "ድምጽ: ዝግ",
    dirNamePlaceholder: "የዳይሬክቶሬት ስም", addBtn: "ፍጠር (Create)",
    editBtn: "አስተካክል (Edit)", deleteBtn: "ሰርዝ (Delete)",
    srvCodePlaceholder: "ኮድ (ምሳሌ YSC)", srvNamePlaceholder: "የአገልግሎት ስም",
    cntNumPlaceholder: "የካውንተር ቁጥር (ምሳሌ 1)",
    empPhonePlaceholder: "ስልክ ቁጥር (ምሳሌ 09...)",
    empNamePlaceholder: "የሰራተኛ ስም",
    addEmpBtn: "Add Employee",
    allDirsOption: "ሁሉም ዳይሬክቶሬቶች",
    tvManageTitle: "የትልቅ ቲቪ ስክሪን አስተዳደር",
    tvTitlePlaceholder: "የቲቪ ስም (ምሳሌ TV 1)",
    openKiosk: "ኪዮስክ", openTv: "ቲቪ ስክሪን", openCounter: "ካውንተር",
    openPrint: "Print Center", openAdmin: "አስተዳደር"
  },
  en: {
    label: "English", speechLang: "en-US", dir: "ltr",
    systemTitle: "Modern Queue Management System",
    kioskTitle: "Take Queue Ticket (Kiosk)",
    tvTitle: "TV Display (+ Sound)",
    counterTitle: "Counter Window (1-30)",
    miniTitle: "Mini Screen",
    printCenterTitle: "Print Center — Ticket Printing",
    adminTitle: "Dashboard & Admin",
    selectDirectorate: "1. Select Directorate",
    selectService: "2. Select Service (Click to Issue)",
    noDirectorates: "No directorates found. Create one in Admin.",
    noServices: "No services under this directorate.",
    queueNumLabel: "Queue Number",
    aheadLabel: "People ahead of you",
    printFooterNote: "Please keep your ticket and watch the display screen for your counter number!",
    ticketIssued: "Ticket Issued",
    ticketNo: "Ticket Number", serviceLabel: "Service",
    directorateLabel: "Directorate", counterLabel: "Counter",
    employeeLabel: "Employee", waitingCount: "Waiting",
    callNext: "Call Next Ticket",
    transferNext: "Transfer to Next Service",
    printTicket: "Print Ticket", testVoiceBtn: "Test Voice",
    closeBtn: "Close", nowServing: "Now Serving",
    waitingList: "Waiting Tickets",
    soundToggleOn: "Sound: ON", soundToggleOff: "Sound: OFF",
    dirNamePlaceholder: "Directorate Name", addBtn: "Create",
    editBtn: "Edit", deleteBtn: "Delete",
    srvCodePlaceholder: "Code (e.g. YSC)", srvNamePlaceholder: "Service Name",
    cntNumPlaceholder: "Counter Number (e.g. 1)",
    empPhonePlaceholder: "Employee Phone (e.g. 09...)",
    empNamePlaceholder: "Employee Name",
    addEmpBtn: "Add Employee",
    allDirsOption: "All Directorates",
    tvManageTitle: "Big TV Screen Management",
    tvTitlePlaceholder: "TV Name (e.g. TV 1)",
    openKiosk: "Kiosk", openTv: "TV Screen", openCounter: "Counter",
    openPrint: "Print Center", openAdmin: "Admin"
  },
  so: {
    label: "Af-Soomaali", speechLang: "so-SO", dir: "ltr",
    systemTitle: "Nidaamka Maamulka Safafka Casriga ah",
    kioskTitle: "Qaado Tigidhka Safka (Kiosk)",
    tvTitle: "Shaashadda TV (+ Cod)",
    counterTitle: "Daaqadda Counter-ka (1-30)",
    miniTitle: "Mini Screen",
    printCenterTitle: "Print Center — Daabacaadda Tigidhka",
    adminTitle: "Dashboard & Maamulka",
    selectDirectorate: "1. Dooro Waaxda (Directorate)",
    selectService: "2. Dooro Adeegga (Guji si aad u qaadato)",
    noDirectorates: "Wax waax ah lama helin. Ka samee Admin.",
    noServices: "Adeegyo kuma jiraan waaxdan.",
    queueNumLabel: "Lambarka Safka",
    aheadLabel: "Dadka kaa horreeya",
    printFooterNote: "Fadlan hayso tigidhkaaga oo la soco shaashadda lambarka counter-kaaga!",
    ticketIssued: "Tigidhkaagii waa la bixiyay",
    ticketNo: "Lambarka Tigidhka", serviceLabel: "Adeegga",
    directorateLabel: "Waaxda", counterLabel: "Counter",
    employeeLabel: "Shaqaalaha", waitingCount: "Sugaya",
    callNext: "U yeedh Tigidhka Xiga",
    transferNext: "U wareeji Adeegga Xiga",
    printTicket: "Daabac Tigidhka (Print)", testVoiceBtn: "Tijaabi Codka",
    closeBtn: "Xidh", nowServing: "Hadda Adeegga Wata",
    waitingList: "Tigidhada Sugaya",
    soundToggleOn: "Codka: Shidan", soundToggleOff: "Codka: Dansan",
    dirNamePlaceholder: "Magaca Waaxda", addBtn: "Samee (Create)",
    editBtn: "Wax ka beddel (Edit)", deleteBtn: "Tirtir (Delete)",
    srvCodePlaceholder: "Koodhka (tusaale YSC)", srvNamePlaceholder: "Magaca Adeegga",
    cntNumPlaceholder: "Lambarka Counter-ka (tusaale 1)",
    empPhonePlaceholder: "Telefoonka Shaqaalaha (09...)",
    empNamePlaceholder: "Magaca Shaqaalaha",
    addEmpBtn: "Add Employee",
    allDirsOption: "Dhammaan Waaxyaha",
    tvManageTitle: "Maamulka Shaashadda TV Weyn",
    tvTitlePlaceholder: "Magaca TV-ga (tusaale TV 1)",
    openKiosk: "Kiosk", openTv: "Shaashadda TV", openCounter: "Counter",
    openPrint: "Print Center", openAdmin: "Maamulka"
  },
  ar: {
    label: "العربية", speechLang: "ar-SA", dir: "rtl",
    systemTitle: "نظام إدارة الطوابير الحديث",
    kioskTitle: "إصدار تذكرة الدور (Kiosk)",
    tvTitle: "شاشة التلفاز (+ الصوت)",
    counterTitle: "نافذة الكونتر (1-30)",
    miniTitle: "الشاشة المصغرة",
    printCenterTitle: "Print Center — مركز طباعة التذاكر",
    adminTitle: "لوحة التحكم والإدارة",
    selectDirectorate: "1. اختر الإدارة",
    selectService: "2. اختر الخدمة (انقر للإصدار)",
    noDirectorates: "لا توجد إدارات. يرجى الإضافة من الإدارة.",
    noServices: "لا توجد خدمات ضمن هذه الإدارة.",
    queueNumLabel: "رقم الدور",
    aheadLabel: "المنتظرون أمامك",
    printFooterNote: "يرجى الاحتفاظ بالتذكرة ومتابعة الشاشة لمعرفة رقم الكونتر الخاص بك!",
    ticketIssued: "تم إصدار التذكرة",
    ticketNo: "رقم التذكرة", serviceLabel: "الخدمة",
    directorateLabel: "الإدارة", counterLabel: "الكونتر",
    employeeLabel: "الموظف", waitingCount: "قيد الانتظار",
    callNext: "نداء التذكرة التالية",
    transferNext: "تحويل إلى الخدمة التالية",
    printTicket: "طباعة التذكرة", testVoiceBtn: "اختبار الصوت",
    closeBtn: "إغلاق", nowServing: "يتم خدمته الآن",
    waitingList: "التذاكر المنتظرة",
    soundToggleOn: "الصوت: مفعل", soundToggleOff: "الصوت: متوقف",
    dirNamePlaceholder: "اسم الإدارة", addBtn: "إضافة (Create)",
    editBtn: "تعديل (Edit)", deleteBtn: "حذف (Delete)",
    srvCodePlaceholder: "الرمز (مثال YSC)", srvNamePlaceholder: "اسم الخدمة",
    cntNumPlaceholder: "رقم الكونتر (مثال 1)",
    empPhonePlaceholder: "هاتف الموظف (مثال 09...)",
    empNamePlaceholder: "اسم الموظف",
    addEmpBtn: "Add Employee",
    allDirsOption: "جميع الإدارات",
    tvManageTitle: "إدارة شاشات التلفاز الكبيرة",
    tvTitlePlaceholder: "اسم التلفاز (مثال TV 1)",
    openKiosk: "الكشك", openTv: "شاشة التلفاز", openCounter: "الكونتر",
    openPrint: "Print Center", openAdmin: "الإدارة"
  }
};

function getLang() {
  const p = new URLSearchParams(window.location.search).get("lang");
  if (p && LANGS[p]) { localStorage.setItem("qms_lang", p); return p; }
  return localStorage.getItem("qms_lang") || "om";
}

function setLang(code) {
  if (!LANGS[code]) return;
  localStorage.setItem("qms_lang", code);
  const url = new URL(window.location.href);
  url.searchParams.set("lang", code);
  window.history.replaceState({}, "", url);
  applyLangToPage();
  window.dispatchEvent(new CustomEvent("qmsLangChanged", { detail: { lang: code } }));
}

function getTheme() {
  return localStorage.getItem("qms_theme") || "light";
}

function applyTheme() {
  const isDark = getTheme() === "dark";
  document.body.classList.toggle("dark-mode", isDark);
  const btn = document.getElementById("themeToggleBtn");
  if (btn) btn.textContent = isDark ? "☀️ Light" : "🌙 Dark";
}

function toggleTheme() {
  localStorage.setItem("qms_theme", getTheme() === "dark" ? "light" : "dark");
  applyTheme();
}

function isSoundEnabled() {
  const v = localStorage.getItem("qms_sound");
  return v === null ? true : v === "true";
}

let activeCustomAudio = null;
let sequenceToken = 0;

function stopAllSpokenAudio() {
  sequenceToken += 1;
  if (activeCustomAudio) {
    try {
      activeCustomAudio.onended = null;
      activeCustomAudio.onerror = null;
      activeCustomAudio.pause();
      activeCustomAudio.currentTime = 0;
    } catch (e) {}
    activeCustomAudio = null;
  }
  if ("speechSynthesis" in window) {
    try { window.speechSynthesis.cancel(); } catch (e) {}
  }
}

function toggleSound() {
  const nextEnabled = !isSoundEnabled();
  localStorage.setItem("qms_sound", String(nextEnabled));
  if (!nextEnabled) {
    stopAllSpokenAudio();
  }
  applyLangToPage();
}

function playAudioUrlAndWait(url, token) {
  return new Promise((resolve) => {
    if (token !== sequenceToken) return resolve(false);
    try {
      if (activeCustomAudio) {
        activeCustomAudio.pause();
        activeCustomAudio.currentTime = 0;
      }
      const audio = new Audio(url);
      activeCustomAudio = audio;
      audio.volume = 1.0;
      let done = false;
      const finish = (ok) => {
        if (done) return;
        done = true;
        if (activeCustomAudio === audio) activeCustomAudio = null;
        resolve(ok);
      };
      audio.onended = () => finish(true);
      audio.onerror = () => finish(false);
      audio.play().catch(() => finish(false));
    } catch (e) {
      resolve(false);
    }
  });
}

async function fetchActiveClipForLang(langCode, eventType) {
  try {
    const res = await fetch(
      `/api/audio-clips?lang=${encodeURIComponent(langCode)}&event_type=${encodeURIComponent(eventType)}&active_only=1`
    );
    if (!res.ok) return null;
    const clips = await res.json();
    return (clips && clips[0]) || null;
  } catch (e) {
    return null;
  }
}

async function playRecordedClipForLang(langCode, chimeType, token) {
  if (token !== sequenceToken) return false;
  const eventType = chimeType === "transfer" ? "transfer" : "call";
  let clip = await fetchActiveClipForLang(langCode, eventType);
  if (!clip && eventType !== "call") {
    clip = await fetchActiveClipForLang(langCode, "call");
  }
  if (!clip || !clip.url || token !== sequenceToken) return false;
  return await playAudioUrlAndWait(clip.url, token);
}

// Sagalee duraa ni dhaaba; sagalee record ta'e yookaan upload goone qofa tartiiba am -> om -> so dubbisa
function speakText(_textOrMeta, _langCode = null, chimeType = "call") {
  stopAllSpokenAudio();
  if (!isSoundEnabled()) return;
  const myToken = sequenceToken;
  const sequenceLangs = ["am", "om", "so"];

  (async () => {
    for (const code of sequenceLangs) {
      if (myToken !== sequenceToken) break;
      await playRecordedClipForLang(code, chimeType, myToken);
    }
  })();
}

function renderFooterLangs() {
  const cur = getLang();
  const order = ["om", "am", "en", "so", "ar"];
  return `<div class="footer-langs no-print">` +
    order.map(code =>
      `<span class="${code === cur ? 'active-lang' : ''}" onclick="setLang('${code}')">${LANGS[code].label}</span>`
    ).join(" • ") +
    `</div>`;
}

function applyLangToPage() {
  const code = getLang();
  const t = LANGS[code] || LANGS.om;
  document.documentElement.setAttribute("dir", t.dir);
  document.documentElement.setAttribute("lang", code);
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.getAttribute("data-i18n");
    if (typeof t[k] === "string") el.textContent = t[k];
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach(el => {
    const k = el.getAttribute("data-i18n-placeholder");
    if (t[k]) el.setAttribute("placeholder", t[k]);
  });
  const sel = document.getElementById("langSwitcher");
  if (sel) sel.value = code;
  const sBtn = document.getElementById("soundToggleBtn");
  if (sBtn) sBtn.textContent = isSoundEnabled() ? t.soundToggleOn : t.soundToggleOff;
  const fm = document.getElementById("footerLangMount");
  if (fm) fm.innerHTML = renderFooterLangs();
}

document.addEventListener("DOMContentLoaded", () => {
  const m = document.getElementById("topBarMount");
  if (m) {
    m.innerHTML = `<div class="top-bar"><div class="lang-controls"><select id="langSwitcher" onchange="setLang(this.value)"><option value="om">Afaan Oromoo</option><option value="am">አማርኛ</option><option value="en">English</option><option value="so">Af-Soomaali</option><option value="ar">العربية</option></select><button id="soundToggleBtn" type="button" class="btn-edit" onclick="toggleSound()"></button><button id="themeToggleBtn" type="button" class="btn-secondary" onclick="toggleTheme()"></button></div><div class="nav-links"><a href="/">Cover</a><a href="/kiosk">Kiosk</a><a href="/print">Print Center</a><a href="/counter">Counter</a><a href="/tv">TV</a><a href="/admin">Admin</a></div></div>`;
  }
  if (!document.getElementById("footerLangMount")) {
    const f = document.createElement("div");
    f.id = "footerLangMount";
    document.body.appendChild(f);
  }
  applyLangToPage();
  applyTheme();
});
