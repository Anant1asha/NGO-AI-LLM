function escapeVmHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export async function fetchVerifiedModulesCatalog(
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { status: "offline", verified_count: 0, hitl_pending_count: 0, verified_modules: [], hitl_pending: [] };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/verified-modules`);
    if (!res || !res.ok) {
      return { status: "error", verified_count: 0, hitl_pending_count: 0, verified_modules: [], hitl_pending: [] };
    }
    return await res.json();
  } catch (_err) {
    return { status: "offline", verified_count: 0, hitl_pending_count: 0, verified_modules: [], hitl_pending: [] };
  }
}

export async function fetchThreePlaneLoopStatus(
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return {
      status: "offline",
      live_counts: { colab_queue: 0, kaggle_queue: 0, hitl_review_queue: 0, approved_releases: 0, verified_offline_modules: 0 },
    };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/platform/3plane-status`);
    if (!res || !res.ok) {
      return {
        status: "error",
        live_counts: { colab_queue: 0, kaggle_queue: 0, hitl_review_queue: 0, approved_releases: 0, verified_offline_modules: 0 },
      };
    }
    return await res.json();
  } catch (_err) {
    return {
      status: "offline",
      live_counts: { colab_queue: 0, kaggle_queue: 0, hitl_review_queue: 0, approved_releases: 0, verified_offline_modules: 0 },
    };
  }
}

export async function fetchThreePlaneJobs(
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { status: "offline", counts: { colab_queue: 0, kaggle_queue: 0, colab_done: 0, colab_failed: 0 }, jobs: [] };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/platform/jobs`);
    if (!res || !res.ok) {
      return { status: "error", counts: { colab_queue: 0, kaggle_queue: 0, colab_done: 0, colab_failed: 0 }, jobs: [] };
    }
    return await res.json();
  } catch (_err) {
    return { status: "offline", counts: { colab_queue: 0, kaggle_queue: 0, colab_done: 0, colab_failed: 0 }, jobs: [] };
  }
}

export async function fetchGurukulStats(
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { status: "offline", total_items: 0, subjects: [] };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/gurukul/stats`);
    if (!res || !res.ok) {
      return { status: "error", total_items: 0, subjects: [] };
    }
    return await res.json();
  } catch (_err) {
    return { status: "offline", total_items: 0, subjects: [] };
  }
}

export async function promoteHitlModule(
  filename,
  action = "promote",
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { status: "offline", error: "FETCH_UNAVAILABLE" };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/verified-modules/promote`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename, action }),
    });
    const data = await res.json();
    return { ok: Boolean(res.ok), httpStatus: res.status, ...data };
  } catch (_err) {
    return { ok: false, status: "offline", error: "NETWORK_ERROR" };
  }
}

export async function promoteAllValidHitlModules(
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { ok: false, status: "offline", promoted_count: 0, blocked_count: 0 };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/verified-modules/promote-batch`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    const data = await res.json();
    return { ok: Boolean(res.ok), httpStatus: res.status, ...data };
  } catch (_err) {
    return { ok: false, status: "offline", promoted_count: 0, blocked_count: 0 };
  }
}

export async function enqueueThreePlaneJob(
  payload = {},
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { ok: false, status: "offline", error: "FETCH_UNAVAILABLE" };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/platform/enqueue-job`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    return { ok: Boolean(res.ok), httpStatus: res.status, ...data };
  } catch (_err) {
    return { ok: false, status: "offline", error: "NETWORK_ERROR" };
  }
}

export async function processColabQueue(
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null
) {
  if (typeof fetchFn !== "function") {
    return { ok: false, status: "offline", processed_count: 0 };
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/platform/process-colab-queue`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    const data = await res.json();
    return { ok: Boolean(res.ok), httpStatus: res.status, ...data };
  } catch (_err) {
    return { ok: false, status: "offline", processed_count: 0 };
  }
}

export function renderGurukulCurriculumCard(statsData = {}) {
  const total = Number(statsData.total_items || 0);
  const subjects = Array.isArray(statsData.subjects) ? statsData.subjects : [];
  const pills = subjects
    .slice(0, 8)
    .map((s) => {
      const label = escapeVmHtml(`${s.subject || "Subject"} (G${s.grade || "K-12"}): ${Number(s.count || 0)}`);
      return `<span style="display:inline-block;padding:4px 10px;border-radius:999px;background:#e0f2fe;color:#0369a1;font-size:0.85rem;font-weight:600;">${label}</span>`;
    })
    .join(" ");
  return `<section class="aasha-card gurukul-curriculum-card" data-testid="gurukul-curriculum-card" style="padding:14px;border:1px solid #cbd5e1;border-radius:12px;background:#fff;">
    <h3 style="margin:0 0 6px 0;">Gurukul SQLite Curriculum (${total} items)</h3>
    <div style="display:flex;gap:6px;flex-wrap:wrap;">${pills || '<span style="color:#475569;">Run gurukul_dataset_ingestor.py to populate Gurukul items.</span>'}</div>
  </section>`;
}

export function renderVerifiedModulesCatalogCard(catalog = {}, apiBase = "") {
  const base = String(apiBase || "").replace(/\/+$/, "");
  const modules = Array.isArray(catalog.verified_modules) ? catalog.verified_modules : [];
  const pendingList = Array.isArray(catalog.hitl_pending) ? catalog.hitl_pending : [];
  const pendingCount = Number(catalog.hitl_pending_count ?? pendingList.length ?? 0);
  const rows = modules.length
    ? modules
        .map((mod) => {
          const fname = escapeVmHtml(mod.filename || "module.html");
          const shaShort = escapeVmHtml(String(mod.sha256 || "").slice(0, 12));
          const kb = Math.max(1, Math.round(Number(mod.size_bytes || 0) / 1024));
          const isKpack = mod.artifact_type === "kpack" || /\.kpack$/i.test(String(mod.filename || ""));
          const launchPath = String(mod.launch_url || `/verified-modules/${encodeURIComponent(mod.filename || "")}`);
          const href = escapeVmHtml(`${base}${launchPath}`);
          const actionEl = isKpack
            ? `<button type="button" class="aasha-verified-launch aasha-kpack-launch" data-action="launch-kpack-module" data-launch-url="${href}" data-filename="${fname}" style="display:inline-flex;align-items:center;min-height:44px;min-width:44px;padding:8px 14px;border-radius:10px;border:none;background:#1d4ed8;color:#fff;font-weight:700;cursor:pointer;">Open .kpack</button>`
            : `<a class="aasha-verified-launch" href="${href}" style="display:inline-flex;align-items:center;min-height:44px;min-width:44px;padding:8px 14px;border-radius:10px;background:#0f766e;color:#fff;text-decoration:none;font-weight:700;">Launch</a>`;
          return `<li style="margin:8px 0;display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span><strong>${fname}</strong> ${isKpack ? '<span style="font-size:0.75rem;padding:2px 6px;border-radius:6px;background:#dbeafe;color:#1e40af;font-weight:700;">v6 .kpack</span> ' : ""}(${kb} KiB | sha256:${shaShort})</span>
            ${actionEl}
          </li>`;
        })
        .join("")
    : `<li style="color:#475569;">No promoted offline modules yet. Queue a /harvest or /gpubuild job or promote from HITL below.</li>`;

  const pendingRows = pendingList
    .slice(0, 8)
    .map((fname) => {
      const safeName = escapeVmHtml(fname);
      return `<li style="margin:6px 0;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
        <span style="font-size:0.9rem;">${safeName}</span>
        <button type="button" data-action="promote-hitl-module" data-filename="${safeName}" style="min-height:44px;min-width:44px;padding:6px 12px;border-radius:8px;border:none;background:#0369a1;color:#fff;font-weight:700;cursor:pointer;">Verify & Promote</button>
      </li>`;
    })
    .join("");

  return `<section class="aasha-card verified-modules-hub" data-testid="verified-modules-hub" style="padding:14px;border:1px solid #cbd5e1;border-radius:12px;background:#fff;">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
      <h3 style="margin:0;">Verified Offline Modules (${modules.length})</h3>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        ${pendingCount > 0 ? `<button type="button" data-action="promote-all-hitl-modules" style="min-height:44px;min-width:44px;padding:8px 14px;border-radius:10px;border:none;background:#0369a1;color:#fff;font-weight:700;cursor:pointer;">Promote All Valid</button>` : ""}
        <button type="button" data-action="refresh-verified-modules" style="min-height:44px;min-width:44px;padding:8px 14px;border-radius:10px;border:1px solid #0f766e;background:#f0fdfa;color:#0f766e;font-weight:700;cursor:pointer;">Refresh</button>
      </div>
    </div>
    <p style="margin:6px 0;color:#334155;">HITL Review Pending: <strong>${pendingCount}</strong></p>
    <ul style="list-style:none;padding:0;margin:8px 0 0 0;">${rows}</ul>
    ${pendingRows ? `<details style="margin-top:10px;"><summary style="cursor:pointer;font-weight:700;color:#0f172a;">HITL Queue (${pendingList.length} pending)</summary><ul style="list-style:none;padding:0;margin:8px 0 0 0;">${pendingRows}</ul></details>` : ""}
    <div data-testid="kpack-player-container" style="margin-top:12px;"></div>
  </section>`;
}

export function renderThreePlaneLoopStatusCard(statusData = {}, jobsData = {}) {
  const counts = statusData.live_counts || {};
  const statusLabel = escapeVmHtml(String(statusData.status || "offline").toUpperCase());
  const rawJobs = Array.isArray(jobsData?.jobs) ? jobsData.jobs : (Array.isArray(statusData?.recent_jobs) ? statusData.recent_jobs : []);
  const jobRows = rawJobs
    .slice(0, 5)
    .map((j) => {
      const topic = escapeVmHtml(j.topic || j.keyword || j.job_id || "Module Job");
      const target = escapeVmHtml(String(j.target || "colab").toUpperCase());
      const st = escapeVmHtml(String(j.status || j.bucket || "queued").toUpperCase());
      return `<li style="display:flex;justify-content:space-between;gap:8px;padding:4px 0;border-top:1px solid #e2e8f0;font-size:0.85rem;"><span><strong>${topic}</strong> (${target})</span><span>${st}</span></li>`;
    })
    .join("");
  return `<section class="aasha-card three-plane-status" data-testid="three-plane-status" style="padding:14px;border:1px solid #cbd5e1;border-radius:12px;background:#f8fafc;">
    <h3 style="margin:0 0 8px 0;">3-Plane Autonomous Loop Status (${statusLabel})</h3>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;">
      <div><strong>Colab Queue:</strong> ${Number(counts.colab_queue || 0)}</div>
      <div><strong>Kaggle Queue:</strong> ${Number(counts.kaggle_queue || 0)}</div>
      <div><strong>HITL Pending:</strong> ${Number(counts.hitl_review_queue || 0)}</div>
      <div><strong>Approved:</strong> ${Number(counts.approved_releases || 0)}</div>
      <div><strong>Verified Dist:</strong> ${Number(counts.verified_offline_modules || 0)}</div>
    </div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;align-items:center;">
      <input type="text" name="jobTopic" placeholder="Chapter topic (e.g. Friction Class 8)" aria-label="Chapter topic" style="min-height:44px;padding:8px 10px;border:1px solid #94a3b8;border-radius:8px;flex:1 1 180px;" />
      <select name="jobTarget" aria-label="Target plane" style="min-height:44px;padding:8px 10px;border:1px solid #94a3b8;border-radius:8px;">
        <option value="colab">Colab Harvest</option>
        <option value="kaggle">Kaggle GPU</option>
      </select>
      <button type="button" data-action="enqueue-3plane-job" style="min-height:44px;min-width:44px;padding:8px 14px;border-radius:8px;border:none;background:#0f766e;color:#fff;font-weight:700;cursor:pointer;">Queue Job</button>
      <button type="button" data-action="process-colab-queue" style="min-height:44px;min-width:44px;padding:8px 14px;border-radius:8px;border:1px solid #0f766e;background:#f0fdfa;color:#0f766e;font-weight:700;cursor:pointer;">Run Queue</button>
    </div>
    ${jobRows ? `<ul data-testid="three-plane-jobs-list" style="list-style:none;padding:0;margin:10px 0 0 0;">${jobRows}</ul>` : ""}
  </section>`;
}



export async function submitKpackDiagnosticAttempt({
  kpack = {},
  question = {},
  selectedOptIdx = -1,
  hintUsedCount = 0,
  studentId = "student_local_01",
  apiBase = "",
  fetchFn = typeof fetch === "function" ? fetch : null,
} = {}) {
  const opts = Array.isArray(question.options_en) ? question.options_en : [];
  const correctIdx = Number(question.correct_index ?? 0);
  const misconceptions = Array.isArray(question.misconceptions_en) ? question.misconceptions_en : [];
  const selectedResponse = selectedOptIdx >= 0 && selectedOptIdx < opts.length ? String(opts[selectedOptIdx]) : "";
  const chapterId = String(kpack.chapter_id || "UNKNOWN_CHAPTER");
  const qId = String(question.question_id || `${chapterId}-DIAG-1`);
  const nodeId = String(question.tln_node_id || `${chapterId}:TLN-1`);
  const ev = {
    id: `${studentId}:${chapterId}:${qId}:${Date.now()}`,
    chapter_id: chapterId,
    atomic_node_id: nodeId,
    tln_id: chapterId,
    question_id: qId,
    assessment_id: `${chapterId}:kpack_diag`,
    selected_response: selectedResponse,
    hint_used: Number(hintUsedCount || 0) > 0,
    time_spent: 15,
    question: {
      id: qId,
      options: opts.map((t, idx) => ({
        t: String(t),
        c: idx === correctIdx,
        m: idx === correctIdx ? "" : String(misconceptions[idx] || "Review the textbook concept and retry."),
      })),
    },
  };

  const queueOffline = () => {
    try {
      const raw = globalThis.localStorage?.getItem("aasha_kpack_teas_outbox") || "[]";
      const arr = JSON.parse(raw);
      arr.push(ev);
      globalThis.localStorage?.setItem("aasha_kpack_teas_outbox", JSON.stringify(arr));
    } catch {}
    return { ok: false, offlineQueued: true, chapterId, questionId: qId };
  };

  if (typeof fetchFn !== "function") {
    return queueOffline();
  }
  try {
    const base = String(apiBase || "").replace(/\/+$/, "");
    const res = await fetchFn(`${base}/api/sync/quiz-results`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ studentId, events: [ev] }),
    });
    if (!res || !res.ok) {
      return queueOffline();
    }
    const data = await res.json();
    return { ok: true, offlineQueued: false, chapterId, questionId: qId, ...data };
  } catch {
    return queueOffline();
  }
}

export function renderKpackViewerHtml(
  kpack = {},
  { lang = "en", tier = "tier_1_foundational", hintSteps = {}, answers = {}, teasReceipt = null } = {}
) {
  const safeLang = ["en", "hi", "hinglish"].includes(lang) ? lang : "en";
  const safeTier = ["tier_1_foundational", "tier_2_standard", "tier_3_advanced"].includes(tier)
    ? tier
    : "tier_1_foundational";
  const title = escapeVmHtml(kpack.title || kpack.chapter_id || "AASHA v6 .kpack");
  const meta = `${escapeVmHtml(kpack.board || "NCERT")} | Class ${escapeVmHtml(kpack.grade || "")} | ${escapeVmHtml(kpack.subject || "")} | ${escapeVmHtml(kpack.release_status || "APPROVED")}`;
  const nodes = Array.isArray(kpack.tln_nodes) ? kpack.tln_nodes : [];
  const diags = Array.isArray(kpack.diagnostic_questions) ? kpack.diagnostic_questions : [];
  const labs = Array.isArray(kpack.interactive_labs) ? kpack.interactive_labs : [];

  const langBtn = (code, label) =>
    `<button type="button" data-action="kpack-set-lang" data-lang="${code}" style="min-height:44px;padding:6px 12px;border-radius:8px;border:1px solid #1d4ed8;background:${safeLang === code ? "#1d4ed8" : "#fff"};color:${safeLang === code ? "#fff" : "#1d4ed8"};font-weight:700;cursor:pointer;">${label}</button>`;
  const tierBtn = (code, label) =>
    `<button type="button" data-action="kpack-set-tier" data-tier="${code}" style="min-height:44px;padding:6px 12px;border-radius:8px;border:1px solid #0f766e;background:${safeTier === code ? "#0f766e" : "#fff"};color:${safeTier === code ? "#fff" : "#0f766e"};font-weight:700;cursor:pointer;">${label}</button>`;

  const nodeCards = nodes
    .map((n) => {
      const nTitle = safeLang === "hi" ? (n.title_hi || n.title_en) : (n.title_en || n.title_hi);
      const tierObj = (n.tier_scripts_5min && n.tier_scripts_5min[safeTier]) || {};
      const scriptText = tierObj[safeLang] || tierObj.en || "";
      const analogy = (n.retry_analogy && (n.retry_analogy[safeLang === "hi" ? "hi" : "en"] || n.retry_analogy.en)) || "";
      return `<article style="padding:10px;border:1px solid #e2e8f0;border-radius:10px;margin-top:8px;background:#f8fafc;">
        <h4 style="margin:0 0 6px 0;color:#0f172a;">${escapeVmHtml(nTitle || n.node_id)}</h4>
        <p style="margin:0 0 6px 0;color:#1e293b;">${escapeVmHtml(scriptText)}</p>
        ${analogy ? `<p style="margin:0;font-size:0.88rem;color:#475569;"><strong>Analogy:</strong> ${escapeVmHtml(analogy)}</p>` : ""}
      </article>`;
    })
    .join("");

  const diagCards = diags
    .map((q) => {
      const qId = String(q.question_id || "");
      const qText = safeLang === "hi" ? (q.hi || q.en) : (q.en || q.hi);
      const opts = Array.isArray(q.options_en) ? q.options_en : [];
      const hints = Array.isArray(q.hints_en) ? q.hints_en : [];
      const misconceptions = Array.isArray(q.misconceptions_en) ? q.misconceptions_en : [];
      const shownHints = Math.min(hints.length, Math.max(0, Number(hintSteps[qId] || 0)));
      const selectedIdx = Object.prototype.hasOwnProperty.call(answers, qId) ? Number(answers[qId]) : -1;
      const isCorrect = selectedIdx >= 0 && selectedIdx === Number(q.correct_index ?? 0);
      const feedbackHtml =
        selectedIdx >= 0
          ? `<p data-testid="kpack-diag-feedback-${escapeVmHtml(qId)}" style="margin:6px 0 0 0;font-weight:700;color:${isCorrect ? "#15803d" : "#b91c1c"};">${
              isCorrect
                ? "Correct! Grounded in the textbook concept."
                : escapeVmHtml(misconceptions[selectedIdx] || "Not quite — try a progressive hint and review the analogy.")
            }</p>`
          : "";
      const optButtons = opts
        .map(
          (opt, idx) =>
            `<button type="button" data-action="answer-kpack-diag" data-qid="${escapeVmHtml(qId)}" data-opt-idx="${idx}" style="display:block;width:100%;text-align:left;min-height:44px;margin-top:6px;padding:8px 12px;border-radius:8px;border:1px solid ${selectedIdx === idx ? "#1d4ed8" : "#cbd5e1"};background:${selectedIdx === idx ? "#eff6ff" : "#fff"};cursor:pointer;">${escapeVmHtml(opt)}</button>`
        )
        .join("");
      const hintsHtml = hints
        .slice(0, shownHints)
        .map((h) => `<li style="margin:4px 0;color:#334155;">${escapeVmHtml(h)}</li>`)
        .join("");
      return `<article style="padding:10px;border:1px solid #cbd5e1;border-radius:10px;margin-top:10px;background:#fff;">
        <p style="margin:0 0 6px 0;font-weight:700;">${escapeVmHtml(qText)}</p>
        ${optButtons}
        ${feedbackHtml}
        ${
          hints.length
            ? `<div style="margin-top:8px;">
                <button type="button" data-action="reveal-kpack-hint" data-qid="${escapeVmHtml(qId)}" style="min-height:44px;padding:6px 12px;border-radius:8px;border:1px solid #d97706;background:#fffbeb;color:#b45309;font-weight:700;cursor:pointer;">Hint (${shownHints}/${hints.length})</button>
                ${hintsHtml ? `<ul style="margin:6px 0 0 18px;padding:0;">${hintsHtml}</ul>` : ""}
              </div>`
            : ""
        }
      </article>`;
    })
    .join("");

  const labChips = labs
    .map((l) => `<span style="display:inline-block;padding:4px 8px;border-radius:6px;background:#f0fdfa;border:1px solid #99f6e4;color:#0f766e;font-size:0.82rem;margin:4px 4px 0 0;">${escapeVmHtml(l.title || l.lab_id)}</span>`)
    .join("");

  return `<div data-testid="kpack-player" style="padding:14px;border:2px solid #1d4ed8;border-radius:12px;background:#fff;">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
      <div>
        <h3 style="margin:0;">${title}</h3>
        <p style="margin:4px 0 0 0;font-size:0.85rem;color:#475569;">${meta}</p>
      </div>
      <button type="button" data-action="close-kpack-player" style="min-height:44px;min-width:44px;padding:6px 12px;border-radius:8px;border:1px solid #94a3b8;background:#f8fafc;cursor:pointer;font-weight:700;">Close</button>
    </div>
    <div style="display:flex;gap:6px;flex-wrap:wrap;margin-top:10px;">
      ${langBtn("en", "EN")} ${langBtn("hi", "HI")} ${langBtn("hinglish", "Hinglish")}
      ${tierBtn("tier_1_foundational", "Tier 1")} ${tierBtn("tier_2_standard", "Tier 2")} ${tierBtn("tier_3_advanced", "Tier 3")}
    </div>
    ${labChips ? `<div style="margin-top:8px;">${labChips}</div>` : ""}
    <div style="margin-top:10px;">${nodeCards}</div>
    ${
      teasReceipt
        ? `<div data-testid="kpack-teas-receipt" style="margin-top:10px;padding:10px;border-radius:10px;border:1px solid ${teasReceipt.ok ? "#16a34a" : "#d97706"};background:${teasReceipt.ok ? "#f0fdf4" : "#fffbeb"};font-size:0.9rem;">
            ${
              teasReceipt.ok
                ? `<strong>TEAS Verified (${escapeVmHtml(teasReceipt.teas_evaluation_version || "v1")}):</strong> Mastery ${Math.round(Number(teasReceipt.chapterMastery?.[kpack.chapter_id]?.M || 0))}% | Coins Awarded: +${Number(teasReceipt.coinsAwarded || 0)} | Balance: ${Number(teasReceipt.balance || 0)}`
                : `<strong>Offline Mode:</strong> Attempt queued locally for server-authoritative TEAS sync.`
            }
          </div>`
        : ""
    }
    ${diagCards ? `<div style="margin-top:12px;"><h4 style="margin:0 0 6px 0;">Diagnostic Check</h4>${diagCards}</div>` : ""}
  </div>`;
}

export function attachVerifiedModulesHubHandlers(rootEl, { apiBase = "", fetchFn, studentId = "student_local_01" } = {}) {
  if (!rootEl || typeof rootEl.addEventListener !== "function") return () => {};
  const kpackState = { active: null, lang: "en", tier: "tier_1_foundational", hintSteps: {}, answers: {}, teasReceipt: null };
  const renderActiveKpack = () => {
    const slot = rootEl.querySelector ? rootEl.querySelector('[data-testid="kpack-player-container"]') : null;
    if (!slot) return;
    slot.innerHTML = kpackState.active ? renderKpackViewerHtml(kpackState.active, kpackState) : "";
  };
  const refreshHub = async () => {
    const [catalog, statusData, gurukulStats, jobsData] = await Promise.all([
      fetchVerifiedModulesCatalog(apiBase, fetchFn),
      fetchThreePlaneLoopStatus(apiBase, fetchFn),
      fetchGurukulStats(apiBase, fetchFn),
      fetchThreePlaneJobs(apiBase, fetchFn),
    ]);
    rootEl.innerHTML =
      renderThreePlaneLoopStatusCard(statusData, jobsData) +
      renderGurukulCurriculumCard(gurukulStats) +
      renderVerifiedModulesCatalogCard(catalog, apiBase);
  };
  const onClick = async (evt) => {
    const target = evt.target && typeof evt.target.closest === "function" ? evt.target : null;
    if (!target) return;
    const runQueueBtn = target.closest('[data-action="process-colab-queue"]');
    if (runQueueBtn) {
      await processColabQueue(apiBase, fetchFn);
      await refreshHub();
      return;
    }
    const enqueueBtn = target.closest('[data-action="enqueue-3plane-job"]');
    if (enqueueBtn) {
      const card = enqueueBtn.closest('[data-testid="three-plane-status"]') || rootEl;
      const topicEl = card.querySelector ? card.querySelector('input[name="jobTopic"]') : null;
      const targetEl = card.querySelector ? card.querySelector('select[name="jobTarget"]') : null;
      const topic = topicEl ? String(topicEl.value || "").trim() : "";
      const jobTarget = targetEl ? String(targetEl.value || "colab") : "colab";
      if (topic) {
        await enqueueThreePlaneJob({ target: jobTarget, topic }, apiBase, fetchFn);
        await refreshHub();
      }
      return;
    }
    const promoteAllBtn = target.closest('[data-action="promote-all-hitl-modules"]');
    if (promoteAllBtn) {
      await promoteAllValidHitlModules(apiBase, fetchFn);
      await refreshHub();
      return;
    }
    const promoteBtn = target.closest('[data-action="promote-hitl-module"]');
    if (promoteBtn) {
      const fname = promoteBtn.getAttribute("data-filename") || "";
      if (fname) {
        await promoteHitlModule(fname, "promote", apiBase, fetchFn);
      }
      await refreshHub();
      return;
    }
    const launchKpackBtn = target.closest('[data-action="launch-kpack-module"]');
    if (launchKpackBtn) {
      const launchUrl = launchKpackBtn.getAttribute("data-launch-url") || "";
      const fname = launchKpackBtn.getAttribute("data-filename") || launchUrl;
      const cacheKey = `aasha_kpack_cache:${fname}`;
      let loaded = null;
      const fn = typeof fetchFn === "function" ? fetchFn : (typeof fetch === "function" ? fetch : null);
      if (fn && launchUrl) {
        try {
          const res = await fn(launchUrl);
          if (res && res.ok) {
            loaded = await res.json();
            try { globalThis.localStorage?.setItem(cacheKey, JSON.stringify(loaded)); } catch {}
          }
        } catch {}
      }
      if (!loaded) {
        try {
          const cached = globalThis.localStorage?.getItem(cacheKey);
          if (cached) loaded = JSON.parse(cached);
        } catch {}
      }
      if (loaded) {
        kpackState.active = loaded;
        kpackState.hintSteps = {};
        kpackState.answers = {};
        renderActiveKpack();
      }
      return;
    }
    const closeKpackBtn = target.closest('[data-action="close-kpack-player"]');
    if (closeKpackBtn) {
      kpackState.active = null;
      renderActiveKpack();
      return;
    }
    const langKpackBtn = target.closest('[data-action="kpack-set-lang"]');
    if (langKpackBtn && kpackState.active) {
      kpackState.lang = langKpackBtn.getAttribute("data-lang") || "en";
      renderActiveKpack();
      return;
    }
    const tierKpackBtn = target.closest('[data-action="kpack-set-tier"]');
    if (tierKpackBtn && kpackState.active) {
      kpackState.tier = tierKpackBtn.getAttribute("data-tier") || "tier_1_foundational";
      renderActiveKpack();
      return;
    }
    const hintKpackBtn = target.closest('[data-action="reveal-kpack-hint"]');
    if (hintKpackBtn && kpackState.active) {
      const qid = hintKpackBtn.getAttribute("data-qid") || "";
      kpackState.hintSteps[qid] = Number(kpackState.hintSteps[qid] || 0) + 1;
      renderActiveKpack();
      return;
    }
    const diagKpackBtn = target.closest('[data-action="answer-kpack-diag"]');
    if (diagKpackBtn && kpackState.active) {
      const qid = diagKpackBtn.getAttribute("data-qid") || "";
      const optIdx = Number(diagKpackBtn.getAttribute("data-opt-idx") ?? -1);
      kpackState.answers[qid] = optIdx;
      const diags = Array.isArray(kpackState.active.diagnostic_questions) ? kpackState.active.diagnostic_questions : [];
      const qObj = diags.find((q) => String(q.question_id || "") === qid);
      if (qObj) {
        kpackState.teasReceipt = await submitKpackDiagnosticAttempt({
          kpack: kpackState.active,
          question: qObj,
          selectedOptIdx: optIdx,
          hintUsedCount: Number(kpackState.hintSteps[qid] || 0),
          studentId,
          apiBase,
          fetchFn,
        });
      }
      renderActiveKpack();
      return;
    }
    const refreshBtn = target.closest('[data-action="refresh-verified-modules"]');
    if (!refreshBtn) return;
    await refreshHub();
  };
  rootEl.addEventListener("click", onClick);
  return () => {
    if (typeof rootEl.removeEventListener === "function") {
      rootEl.removeEventListener("click", onClick);
    }
  };
}
