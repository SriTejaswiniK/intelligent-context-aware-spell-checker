/*
 * Frontend for the Intelligent Context-Aware Spell Checker.
 *
 * Talks to the Flask API described in docs/API_CONTRACT.md:
 *   POST /check     -> { original_text, corrected_text, issues[], meta }
 *   POST /feedback  -> records accept / reject / custom decisions
 *
 * The corrected text shown in the UI is rebuilt on the client from the user's
 * decisions, starting from the engine's choices: "corrected" issues are applied
 * by default and "uncertain" issues are left as the original word until the
 * user confirms them.
 */
(function () {
  "use strict";

  const SAMPLES = [
    {
      label: "Non-word typos",
      text: "I will recieve the package tomorow. Please acknowlege the email before the meeting.",
    },
    {
      label: "Real-word (context) errors",
      text: "Their going to the lab after lunch. I want to buy a peace of cake.",
    },
    {
      label: "Domain terms and proper nouns",
      text: "Sritejaswini trained a BERT model with PyTorch on the GPU at BITS Pilani. The modle used TF-IDF features.",
    },
    {
      label: "Correct sentence (no change)",
      text: "The quick brown fox jumps over the lazy dog.",
    },
    {
      label: "Hinglish / code-mixed",
      text: "Kal ka lecture bahut informative tha but assignment tough hai. Mujhe kal office jana hai.",
      multilingual: true,
    },
  ];

  const TYPE_LABELS = { non_word: "Non-word error", real_word: "Real-word error" };

  const $ = (id) => document.getElementById(id);
  const el = {
    input: $("input-text"),
    engine: $("engine-select"),
    multilingual: $("multilingual-toggle"),
    sample: $("sample-select"),
    check: $("check-btn"),
    clear: $("clear-btn"),
    status: $("status"),
    acceptAll: $("accept-all-btn"),
    rejectAll: $("reject-all-btn"),
    highlighted: $("highlighted"),
    summary: $("summary"),
    original: $("original-text"),
    corrected: $("corrected-text"),
    copy: $("copy-btn"),
    meta: $("meta"),
    popover: $("popover"),
    popTitle: $("popover-title"),
    popBadges: $("popover-badges"),
    popExplanation: $("popover-explanation"),
    popCandidates: $("popover-candidates"),
    popNoCandidates: $("popover-no-candidates"),
    popClose: $("popover-close"),
    accept: $("accept-btn"),
    reject: $("reject-btn"),
    customForm: $("custom-form"),
    customInput: $("custom-input"),
  };

  const state = {
    result: null,
    issues: [],        // issues with UTF-16 offsets (s, e), sorted, non-overlapping
    decisions: new Map(), // issue id -> { kind: "auto"|"pending"|"accepted"|"rejected"|"custom", value }
    activeId: null,
    selected: null,    // candidate currently selected in the popover
    controller: null,
  };

  // ------------------------------------------------------------------ helpers
  function setStatus(message, kind) {
    el.status.textContent = message || "";
    el.status.className = "status" + (kind ? " " + kind : "");
  }

  // The API reports offsets as Python (Unicode code point) indices; JavaScript
  // strings are indexed in UTF-16 units, which differ for astral characters.
  function codePointToUtf16Map(text) {
    const map = [0];
    let pos = 0;
    for (const ch of text) {
      pos += ch.length;
      map.push(pos);
    }
    return map;
  }

  function normaliseIssues(text, issues) {
    const map = codePointToUtf16Map(text);
    const toUtf16 = (i) => map[Math.max(0, Math.min(i, map.length - 1))];
    const sorted = issues
      .filter((it) => Number.isInteger(it.start) && Number.isInteger(it.end) && it.end > it.start)
      .map((it) => Object.assign({}, it, { s: toUtf16(it.start), e: toUtf16(it.end) }))
      .sort((a, b) => a.s - b.s);
    const out = [];
    let lastEnd = -1;
    for (const it of sorted) {
      if (it.s >= lastEnd) {
        out.push(it);
        lastEnd = it.e;
      }
    }
    return out;
  }

  function initialDecision(issue) {
    if (issue.status === "corrected" && issue.suggestion) {
      return { kind: "auto", value: issue.suggestion };
    }
    return { kind: "pending", value: null };
  }

  function appliedValue(issue) {
    const d = state.decisions.get(issue.id);
    return d && d.value != null ? d.value : null;
  }

  function buildCorrectedText() {
    if (!state.result) return "";
    const text = state.result.original_text;
    let out = "";
    let cursor = 0;
    for (const it of state.issues) {
      out += text.slice(cursor, it.s);
      const v = appliedValue(it);
      out += v != null ? v : text.slice(it.s, it.e);
      cursor = it.e;
    }
    return out + text.slice(cursor);
  }

  function pct(x) {
    return typeof x === "number" ? Math.round(x * 100) + "%" : "n/a";
  }

  function fmt(x) {
    return typeof x === "number" ? x.toFixed(2) : "-";
  }

  // ------------------------------------------------------------------ API
  async function postJson(url, body, signal) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
    let data = null;
    try {
      data = await res.json();
    } catch (_) {
      data = null;
    }
    if (!res.ok) {
      const reason = (data && (data.message || data.error)) || res.statusText;
      throw new Error(`${res.status} ${reason}`);
    }
    return data;
  }

  function sendFeedback(issue, action, suggestion) {
    const body = { issue_id: issue.id, action, original: issue.original };
    if (suggestion) body.suggestion = suggestion;
    postJson("/feedback", body).catch((err) => {
      console.warn("Feedback not recorded:", err.message);
    });
  }

  async function runCheck() {
    const text = el.input.value;
    if (!text.trim()) {
      setStatus("Please enter some text first.", "error");
      el.input.focus();
      return;
    }
    if (state.controller) state.controller.abort();
    const controller = new AbortController();
    state.controller = controller;

    closePopover();
    el.check.disabled = true;
    const engine = el.engine.value;
    setStatus(engine === "proposed" ? "Checking (the first run may load the language model)..." : "Checking...", "busy");

    try {
      const result = await postJson(
        "/check",
        { text, engine, multilingual: el.multilingual.checked },
        controller.signal
      );
      if (!result || typeof result.original_text !== "string" || !Array.isArray(result.issues)) {
        throw new Error("Unexpected response from the server.");
      }
      state.result = result;
      state.issues = normaliseIssues(result.original_text, result.issues);
      state.decisions = new Map(state.issues.map((it) => [it.id, initialDecision(it)]));
      const n = state.issues.length;
      setStatus(n ? `${n} word${n === 1 ? "" : "s"} flagged.` : "No issues found.", "ok");
      render();
    } catch (err) {
      if (err.name === "AbortError") return;
      setStatus("Check failed: " + err.message, "error");
    } finally {
      if (state.controller === controller) {
        state.controller = null;
        el.check.disabled = false;
      }
    }
  }

  // ------------------------------------------------------------------ rendering
  function render() {
    renderHighlighted();
    renderComparison();
    renderSummary();
    renderMeta();
  }

  function issueClasses(issue) {
    const d = state.decisions.get(issue.id);
    const classes = ["issue", issue.type === "real_word" ? "real_word" : "non_word"];
    if (issue.status === "uncertain") classes.push("uncertain");
    if (d) classes.push("d-" + d.kind);
    if (issue.id === state.activeId) classes.push("active");
    return classes.join(" ");
  }

  function issueTooltip(issue) {
    const d = state.decisions.get(issue.id);
    const parts = [TYPE_LABELS[issue.type] || issue.type];
    if (d.kind === "pending") parts.push(issue.suggestion ? `suggestion: ${issue.suggestion} (not applied)` : "no suggestion");
    else if (d.kind === "rejected") parts.push("kept original");
    else parts.push(`was: ${issue.original}`);
    return parts.join(", ");
  }

  function renderHighlighted() {
    const box = el.highlighted;
    box.replaceChildren();
    if (!state.result) {
      box.classList.add("empty");
      box.textContent = "Results will appear here. Click a highlighted word to see ranked candidates and choose a correction.";
      return;
    }
    box.classList.remove("empty");
    const text = state.result.original_text;
    let cursor = 0;
    for (const it of state.issues) {
      if (it.s > cursor) box.appendChild(document.createTextNode(text.slice(cursor, it.s)));
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = issueClasses(it);
      btn.dataset.id = it.id;
      const v = appliedValue(it);
      btn.textContent = v != null ? v : text.slice(it.s, it.e);
      btn.title = issueTooltip(it);
      btn.setAttribute("aria-label", `${btn.textContent}: ${btn.title}. Open correction options.`);
      box.appendChild(btn);
      cursor = it.e;
    }
    if (cursor < text.length) box.appendChild(document.createTextNode(text.slice(cursor)));
    if (!state.issues.length) {
      const note = document.createElement("p");
      note.className = "muted";
      note.textContent = "No spelling issues were detected.";
      box.appendChild(note);
    }
    const hasIssues = state.issues.length > 0;
    el.acceptAll.disabled = !hasIssues;
    el.rejectAll.disabled = !hasIssues;
  }

  function renderComparison() {
    const original = state.result ? state.result.original_text : "";
    const corrected = buildCorrectedText();
    el.original.textContent = original;
    el.corrected.textContent = corrected;
    el.copy.disabled = !state.result;
    if (state.result) {
      console.log("[spellcheck] Original :", original);
      console.log("[spellcheck] Corrected:", corrected);
    }
  }

  function renderSummary() {
    if (!state.result || !state.issues.length) {
      el.summary.hidden = true;
      return;
    }
    const counts = { non_word: 0, real_word: 0, uncertain: 0, applied: 0, rejected: 0, pending: 0 };
    for (const it of state.issues) {
      counts[it.type === "real_word" ? "real_word" : "non_word"] += 1;
      if (it.status === "uncertain") counts.uncertain += 1;
      const k = state.decisions.get(it.id).kind;
      if (k === "rejected") counts.rejected += 1;
      else if (k === "pending") counts.pending += 1;
      else counts.applied += 1;
    }
    el.summary.hidden = false;
    el.summary.textContent =
      `Flagged: ${counts.non_word} non-word, ${counts.real_word} real-word (${counts.uncertain} uncertain). ` +
      `Applied: ${counts.applied}, kept original: ${counts.rejected}, awaiting decision: ${counts.pending}.`;
  }

  function renderMeta() {
    const m = state.result && state.result.meta;
    if (!m) {
      el.meta.textContent = "";
      return;
    }
    const parts = [
      `Engine: ${m.engine}`,
      `Scorer: ${m.scorer}`,
      `Multilingual: ${m.multilingual ? "on" : "off"}`,
      `Latency: ${m.latency_ms} ms`,
    ];
    let text = parts.join(" | ");
    if (m.scorer === "none") text += " | Warning: contextual model not loaded, real-word errors cannot be detected.";
    if (m.multilingual_requested && !m.multilingual) text += " | Note: the baseline ignores multilingual mode.";
    el.meta.textContent = text;
  }

  // ------------------------------------------------------------------ popover
  function findIssue(id) {
    return state.issues.find((it) => it.id === id) || null;
  }

  function openPopover(issue, anchor) {
    state.activeId = issue.id;
    const d = state.decisions.get(issue.id);
    const candidates = Array.isArray(issue.candidates) ? issue.candidates : [];
    state.selected = (d.kind === "custom" && d.value) || d.value || issue.suggestion || (candidates[0] && candidates[0].word) || null;

    el.popTitle.textContent = `"${issue.original}"`;

    el.popBadges.replaceChildren(
      badge(TYPE_LABELS[issue.type] || issue.type, issue.type),
      badge(issue.status === "uncertain" ? "Uncertain" : "Auto-corrected", issue.status),
      badge(`Confidence ${pct(issue.confidence)}`, "neutral")
    );
    el.popExplanation.textContent = issue.explanation || "";

    renderCandidates(issue, candidates);

    el.customInput.value = d.kind === "custom" ? d.value : "";
    el.reject.classList.toggle("selected", d.kind === "rejected");
    updateAcceptButton();

    el.popover.hidden = false;
    positionPopover(anchor);
    renderHighlighted();
    const first = el.popCandidates.querySelector("button") || el.accept;
    if (first && !first.disabled) first.focus();
    else el.customInput.focus();
  }

  function badge(text, kind) {
    const b = document.createElement("span");
    b.className = "badge " + kind;
    b.textContent = text;
    return b;
  }

  function renderCandidates(issue, candidates) {
    el.popCandidates.replaceChildren();
    el.popNoCandidates.hidden = candidates.length > 0;
    candidates.forEach((c, i) => {
      const tr = document.createElement("tr");
      if (c.word === state.selected) tr.classList.add("selected");

      const rank = document.createElement("td");
      rank.textContent = String(i + 1);

      const wordCell = document.createElement("td");
      const pick = document.createElement("button");
      pick.type = "button";
      pick.className = "candidate-btn";
      pick.textContent = c.word;
      pick.setAttribute("aria-pressed", String(c.word === state.selected));
      pick.addEventListener("click", () => {
        state.selected = c.word;
        renderCandidates(issue, candidates);
        updateAcceptButton();
      });
      pick.addEventListener("dblclick", () => applyDecision(issue, "accepted", c.word));
      wordCell.appendChild(pick);
      if (i === 0) {
        const top = document.createElement("span");
        top.className = "tag";
        top.textContent = "top";
        wordCell.appendChild(top);
      }

      const score = document.createElement("td");
      score.appendChild(scoreBar(c.score));

      const f = c.features || {};
      const feats = document.createElement("td");
      feats.className = "features";
      feats.textContent = [f.edit, f.phon, f.context, f.freq].map(fmt).join(" / ");
      feats.title = `edit ${fmt(f.edit)}, phonetic ${fmt(f.phon)}, context ${fmt(f.context)}, frequency ${fmt(f.freq)}`;

      tr.append(rank, wordCell, score, feats);
      el.popCandidates.appendChild(tr);
    });
  }

  function scoreBar(score) {
    const wrap = document.createElement("span");
    wrap.className = "scorebar";
    const fill = document.createElement("span");
    fill.className = "fill";
    const v = typeof score === "number" ? Math.max(0, Math.min(1, score)) : 0;
    fill.style.width = (v * 100).toFixed(0) + "%";
    const label = document.createElement("span");
    label.className = "label";
    label.textContent = fmt(score);
    wrap.append(fill, label);
    return wrap;
  }

  function updateAcceptButton() {
    el.accept.disabled = !state.selected;
    el.accept.textContent = state.selected ? `Accept "${state.selected}"` : "Accept";
  }

  function positionPopover(anchor) {
    const pop = el.popover;
    const r = anchor.getBoundingClientRect();
    const pw = pop.offsetWidth;
    const ph = pop.offsetHeight;
    const margin = 8;
    let left = r.left + window.scrollX;
    let top = r.bottom + window.scrollY + 6;
    const maxLeft = window.scrollX + document.documentElement.clientWidth - pw - margin;
    left = Math.max(window.scrollX + margin, Math.min(left, maxLeft));
    if (r.bottom + ph + 6 > window.innerHeight && r.top - ph - 6 > 0) {
      top = r.top + window.scrollY - ph - 6;
    }
    pop.style.left = left + "px";
    pop.style.top = top + "px";
  }

  function closePopover() {
    if (el.popover.hidden) return;
    const id = state.activeId;
    el.popover.hidden = true;
    state.activeId = null;
    state.selected = null;
    renderHighlighted();
    const btn = id && el.highlighted.querySelector(`button[data-id="${CSS.escape(id)}"]`);
    if (btn) btn.focus();
  }

  function applyDecision(issue, kind, value) {
    state.decisions.set(issue.id, { kind, value: kind === "rejected" ? null : value });
    if (kind === "accepted") sendFeedback(issue, "accept", value);
    else if (kind === "custom") sendFeedback(issue, "custom", value);
    else if (kind === "rejected") sendFeedback(issue, "reject", issue.suggestion || undefined);
    closePopover();
    render();
  }

  // ------------------------------------------------------------------ events
  el.check.addEventListener("click", runCheck);
  el.input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) runCheck();
  });
  el.input.addEventListener("input", () => {
    if (state.result && el.input.value !== state.result.original_text) {
      setStatus("Text changed: click Check spelling to refresh the results.", "warn");
    }
  });

  el.clear.addEventListener("click", () => {
    if (state.controller) state.controller.abort();
    el.input.value = "";
    state.result = null;
    state.issues = [];
    state.decisions = new Map();
    closePopover();
    setStatus("");
    el.acceptAll.disabled = true;
    el.rejectAll.disabled = true;
    render();
    el.input.focus();
  });

  SAMPLES.forEach((s, i) => {
    const opt = document.createElement("option");
    opt.value = String(i);
    opt.textContent = s.label;
    el.sample.appendChild(opt);
  });
  el.sample.addEventListener("change", () => {
    const s = SAMPLES[Number(el.sample.value)];
    if (!s) return;
    el.input.value = s.text;
    el.multilingual.checked = Boolean(s.multilingual);
    el.sample.value = "";
    setStatus("Sample loaded. Click Check spelling.");
  });

  el.highlighted.addEventListener("click", (e) => {
    const btn = e.target.closest("button.issue");
    if (!btn) return;
    const issue = findIssue(btn.dataset.id);
    if (!issue) return;
    if (state.activeId === issue.id) closePopover();
    else openPopover(issue, btn);
  });

  el.accept.addEventListener("click", () => {
    const issue = findIssue(state.activeId);
    if (issue && state.selected) applyDecision(issue, "accepted", state.selected);
  });
  el.reject.addEventListener("click", () => {
    const issue = findIssue(state.activeId);
    if (issue) applyDecision(issue, "rejected", null);
  });
  el.customForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const issue = findIssue(state.activeId);
    const value = el.customInput.value.trim();
    if (!issue) return;
    if (!value) {
      el.customInput.focus();
      return;
    }
    applyDecision(issue, "custom", value);
  });
  el.popClose.addEventListener("click", closePopover);

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closePopover();
  });
  document.addEventListener("mousedown", (e) => {
    if (el.popover.hidden) return;
    if (el.popover.contains(e.target) || e.target.closest("button.issue")) return;
    closePopover();
  });

  el.acceptAll.addEventListener("click", () => {
    for (const it of state.issues) {
      if (it.suggestion) {
        const d = state.decisions.get(it.id);
        if (d.kind !== "accepted" && d.kind !== "custom") {
          state.decisions.set(it.id, { kind: "accepted", value: it.suggestion });
          sendFeedback(it, "accept", it.suggestion);
        }
      }
    }
    closePopover();
    render();
  });
  el.rejectAll.addEventListener("click", () => {
    for (const it of state.issues) {
      if (state.decisions.get(it.id).kind !== "rejected") {
        state.decisions.set(it.id, { kind: "rejected", value: null });
        sendFeedback(it, "reject", it.suggestion || undefined);
      }
    }
    closePopover();
    render();
  });

  el.copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(el.corrected.textContent);
      setStatus("Corrected text copied.", "ok");
    } catch (_) {
      setStatus("Copy failed: select the text and copy it manually.", "error");
    }
  });

  render();
})();
