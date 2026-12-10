"use strict";

(() => {
  const methods = {
    reconstruction: [
      ["reference", "Original"], ["dac", "DAC"], ["sat", "SAT"],
      ["snac", "SNAC"], ["wnac", "WNAC"],
    ],
    generation: [
      ["reference", "Conditioning audio"], ["dac_next_stage", "DAC · Next-stage"],
      ["dac_next_token", "DAC · Next-token"], ["sat", "SAT"], ["snac", "SNAC"],
      ["sequential", "Sequential"], ["reordered", "Reordered"],
      ["blockwise", "Blockwise · Token CE"], ["balanced", "Blockwise + balanced CE"],
    ],
  };
  const domains = new Set(["speech", "music", "environment"]);
  const state = {
    reconstruction: { rows: [], domain: "all", rate: "all" },
    generation: { rows: [], domain: "all", rate: "all" },
  };
  let activePlayer = null;
  const positions = new Map();

  function node(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function safeAudioPath(value) {
    return typeof value === "string" &&
      /^audio\/[a-zA-Z0-9_./-]+\.(wav|mp3|ogg|m4a|flac)$/i.test(value) &&
      !value.split("/").some((part) => !part || part === "." || part === "..");
  }

  function validateRows(rows, section) {
    if (!Array.isArray(rows)) throw new Error(`${section} must be an array.`);
    const seen = new Set();
    const allowed = new Set(methods[section].map(([key]) => key));
    for (const row of rows) {
      if (!row || typeof row !== "object" || Array.isArray(row) ||
          typeof row.id !== "string" || !/^[a-z0-9][a-z0-9_-]*$/i.test(row.id) ||
          seen.has(row.id) || typeof row.title !== "string" || !row.title.trim() ||
          !domains.has(row.domain) || !Number.isFinite(row.bitrate_kbps) || row.bitrate_kbps <= 0 ||
          !row.audio || typeof row.audio !== "object" || Array.isArray(row.audio) ||
          !row.audio.reference || Object.keys(row.audio).length < 2) {
        throw new Error(`Invalid or duplicate example in ${section}.`);
      }
      seen.add(row.id);
      for (const [key, value] of Object.entries(row.audio)) {
        if (!allowed.has(key) || !safeAudioPath(value)) {
          throw new Error(`Invalid audio path or method in ${section}/${row.id}.`);
        }
      }
      if (row.caption !== undefined && typeof row.caption !== "string") {
        throw new Error(`Invalid caption in ${section}/${row.id}.`);
      }
      if (row.settings !== undefined && typeof row.settings !== "string") {
        throw new Error(`Invalid settings in ${section}/${row.id}.`);
      }
      if (section === "generation" && (!row.settings || !row.settings.trim())) {
        throw new Error(`Generation settings are missing in ${row.id}.`);
      }
    }
  }

  function renderEmpty(section, filtered) {
    const empty = node("div", "empty-state");
    const icon = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    icon.setAttribute("viewBox", "0 0 48 32");
    icon.setAttribute("aria-hidden", "true");
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", "M4 12v8M12 6v20M20 11v10M28 14v4M36 8v16M44 12v8");
    icon.append(path);
    empty.append(icon, node("h3", "", filtered ? "No matching examples" : "Audio examples coming soon"));
    empty.append(node("p", "", filtered ? "Try another domain or bitrate." :
      `The ${section} examples will appear here when audio is added.`));
    return empty;
  }

  function player(path, title, group) {
    const container = node("div");
    const audio = node("audio");
    audio.controls = true;
    audio.preload = "none";
    audio.src = path;
    audio.dataset.group = group;
    audio.setAttribute("aria-label", title);
    audio.append(node("a", "", "Download audio"));
    audio.firstChild.href = path;
    audio.addEventListener("error", () => {
      if (!container.querySelector(".audio-error")) {
        container.append(node("p", "audio-error", "This audio could not be loaded."));
      }
    });
    container.append(audio);
    return container;
  }

  function render(section) {
    const current = state[section];
    if (activePlayer && document.getElementById(`${section}-content`).contains(activePlayer)) {
      activePlayer.pause();
      activePlayer = null;
    }
    const rows = current.rows.filter((row) =>
      (current.domain === "all" || row.domain === current.domain) &&
      (current.rate === "all" || String(row.bitrate_kbps) === current.rate));
    const content = document.getElementById(`${section}-content`);
    content.replaceChildren();
    content.setAttribute("aria-busy", "false");
    document.getElementById(`${section}-count`).textContent = `${rows.length} ${rows.length === 1 ? "example" : "examples"}`;
    if (!rows.length) {
      content.append(renderEmpty(section, current.rows.length > 0));
      return;
    }
    const columns = methods[section].filter(([key]) => rows.some((row) => row.audio[key]));
    const scroller = node("div", "table-scroll");
    scroller.tabIndex = 0;
    scroller.setAttribute("role", "region");
    scroller.setAttribute("aria-label", `${section} audio comparison; scroll horizontally for all models`);
    const table = node("table", "comparison-table");
    table.append(node("caption", "", "Each row uses one shared source excerpt. Scroll horizontally to compare all models."));
    const head = node("thead");
    const header = node("tr");
    const first = node("th", "sample-info", "Example");
    first.scope = "col";
    header.append(first);
    for (const [key, label] of columns) {
      const th = node("th", ["wnac", "balanced"].includes(key) ? "ours" : "", label);
      th.scope = "col";
      header.append(th);
    }
    head.append(header);
    const body = node("tbody");
    for (const row of rows) {
      const tr = node("tr");
      const info = node("td", "sample-info");
      info.append(node("p", "sample-title", row.title),
        node("p", "sample-meta", `${row.domain} · ${row.bitrate_kbps.toFixed(1)} kbps`));
      if (row.caption) info.append(node("p", "sample-caption", row.caption));
      if (row.settings) info.append(node("p", "settings", row.settings));
      tr.append(info);
      for (const [key, label] of columns) {
        const cell = node("td", ["wnac", "balanced"].includes(key) ? "ours" : "");
        cell.append(row.audio[key] ? player(row.audio[key], `${row.title}: ${label}`, `${section}/${row.id}`) :
          node("span", "audio-unavailable", "Not included"));
        tr.append(cell);
      }
      body.append(tr);
    }
    table.append(head, body);
    scroller.append(table);
    content.append(scroller);
  }

  document.addEventListener("play", (event) => {
    const next = event.target;
    if (!(next instanceof HTMLAudioElement)) return;
    if (activePlayer && activePlayer !== next) activePlayer.pause();
    activePlayer = next;
    if (document.getElementById("sync-position").checked && positions.has(next.dataset.group)) {
      const position = positions.get(next.dataset.group);
      const align = () => {
        if (activePlayer !== next) return;
        const end = Number.isFinite(next.duration) ? Math.max(0, next.duration - .05) : position;
        try { next.currentTime = Math.min(position, end); } catch (_) { /* Non-seekable media stays at its current position. */ }
      };
      if (next.readyState >= 1) align();
      else next.addEventListener("loadedmetadata", align, { once: true });
    }
  }, true);
  document.addEventListener("timeupdate", (event) => {
    if (event.target instanceof HTMLAudioElement && event.target === activePlayer) {
      positions.set(event.target.dataset.group, event.target.currentTime);
    }
  }, true);
  document.addEventListener("ended", (event) => {
    if (event.target instanceof HTMLAudioElement) positions.delete(event.target.dataset.group);
  }, true);

  document.querySelectorAll("[data-domain]").forEach((button) => {
    button.addEventListener("click", () => {
      const section = button.dataset.section;
      state[section].domain = button.dataset.domain;
      document.querySelectorAll(`[data-section="${section}"]`).forEach((item) => {
        item.setAttribute("aria-pressed", String(item === button));
      });
      render(section);
    });
  });
  for (const section of Object.keys(state)) {
    document.getElementById(`${section}-rate`).addEventListener("change", (event) => {
      state[section].rate = event.target.value;
      render(section);
    });
  }

  async function load() {
    try {
      const response = await fetch("samples.json", { cache: "no-cache" });
      if (!response.ok) throw new Error(`samples.json returned HTTP ${response.status}.`);
      const data = await response.json();
      if (data.version !== 1) throw new Error("Unsupported sample manifest version.");
      for (const section of Object.keys(state)) validateRows(data[section], section);
      if (data.paper_url !== null) {
        const url = new URL(data.paper_url);
        if (typeof data.paper_url !== "string" || url.protocol !== "https:" || url.username || url.password) {
          throw new Error("paper_url must be an HTTPS URL or null.");
        }
        const link = document.getElementById("paper-link");
        link.href = url.href;
        link.hidden = false;
      }
      for (const section of Object.keys(state)) {
        state[section].rows = data[section];
        const rates = [...new Set(data[section].map((row) => row.bitrate_kbps))].sort((a, b) => b - a);
        const select = document.getElementById(`${section}-rate`);
        for (const rate of rates) {
          const option = node("option", "", `${rate.toFixed(1)} kbps`);
          option.value = String(rate);
          select.append(option);
        }
        render(section);
      }
    } catch (error) {
      const notice = document.getElementById("load-error");
      notice.textContent = `The audio list could not be loaded. ${error.message} For local preview, open this page through an HTTP server rather than directly as a file.`;
      notice.hidden = false;
      for (const section of Object.keys(state)) {
        const content = document.getElementById(`${section}-content`);
        content.setAttribute("aria-busy", "false");
        content.replaceChildren(node("p", "loading", "Audio list unavailable."));
      }
    }
  }
  load();
})();
