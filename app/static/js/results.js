(() => {
  const PAGE_SIZE = 24;

  let allResults = [];
  let insights = null;
  let filtered = [];
  let currentPage = 1;

  const loadingState = document.getElementById("loading-state");
  const contentState = document.getElementById("content-state");
  const emptyState = document.getElementById("empty-state");

  function init() {
    allResults = Store.get("rec_results") || [];
    insights = Store.get("rec_insights");

    if (!allResults.length) {
      loadingState.style.display = "none";
      emptyState.style.display = "block";
      return;
    }

    populateFilterOptions();
    renderUserRanks();
    renderInsights();
    applyFiltersAndRender();

    loadingState.style.display = "none";
    contentState.style.display = "block";

    bindToolbar();
  }

  // --- Insights ---
  function renderInsights() {
    const strip = document.getElementById("insights-strip");
    if (!insights) { strip.innerHTML = ""; return; }

    strip.innerHTML = `
      <div class="card insight-card iit"><div class="insight-num">${insights.total_iit_options}</div><div class="insight-label">IIT options</div></div>
      <div class="card insight-card nit"><div class="insight-num">${insights.total_nit_options}</div><div class="insight-label">NIT options</div></div>
      <div class="card insight-card iiit"><div class="insight-num">${insights.total_iiit_options}</div><div class="insight-label">IIIT options</div></div>
      <div class="card insight-card gfti"><div class="insight-num">${insights.total_gfti_options}</div><div class="insight-label">GFTI options</div></div>
      <div class="insight-highlights">
        <div class="card highlight-card top"><span class="highlight-tag">Top recommended</span><div class="highlight-value">${esc(insights.top_recommended_institute || "—")}</div></div>
        <div class="card highlight-card branch"><span class="highlight-tag">Best branch</span><div class="highlight-value">${esc(insights.best_branch || "—")}</div></div>
        <div class="card highlight-card safe"><span class="highlight-tag">Safest option</span><div class="highlight-value">${esc(insights.safest_option || "—")}</div></div>
        <div class="card highlight-card ambitious"><span class="highlight-tag">Most ambitious</span><div class="highlight-value">${esc(insights.most_ambitious_option || "—")}</div></div>
      </div>
    `;
  }

  function renderUserRanks() {
    const profile = Store.get("rec_profile");
    const container = document.getElementById("user-ranks-display");
    if (!profile || !container) return;
    
    let html = "";
    if (profile.jee_advanced_rank) {
      html += `<div style="background: var(--ink-800); padding: 6px 12px; border-radius: var(--radius-sm); border: 1px solid var(--ink-line); font-size: 13px;">
        <span style="color: var(--text-muted); margin-right: 6px;">JEE Advanced Rank:</span>
        <strong style="color: var(--amber); font-family: var(--font-mono);">${profile.jee_advanced_rank.toLocaleString()}</strong>
      </div>`;
    }
    if (profile.jee_main_rank) {
      html += `<div style="background: var(--ink-800); padding: 6px 12px; border-radius: var(--radius-sm); border: 1px solid var(--ink-line); font-size: 13px;">
        <span style="color: var(--text-muted); margin-right: 6px;">JEE Main Rank:</span>
        <strong style="color: var(--teal); font-family: var(--font-mono);">${profile.jee_main_rank.toLocaleString()}</strong>
      </div>`;
    }
    container.innerHTML = html;
  }

  // --- Filters ---
  function populateFilterOptions() {
    const branches = [...new Set(allResults.map((r) => r.branch_category))].sort();
    const institutes = [...new Set(allResults.map((r) => r.institute))].sort();

    const branchSel = document.getElementById("filter-branch");
    branches.forEach((b) => {
      const opt = document.createElement("option");
      opt.value = b; opt.textContent = b;
      branchSel.appendChild(opt);
    });

    const instSel = document.getElementById("filter-institute");
    institutes.forEach((i) => {
      const opt = document.createElement("option");
      opt.value = i; opt.textContent = i;
      instSel.appendChild(opt);
    });
  }

  function getActiveFilters() {
    return {
      q: document.getElementById("search-input").value.trim().toLowerCase(),
      type: document.getElementById("filter-type").value,
      chance: document.getElementById("filter-chance").value,
      branch: document.getElementById("filter-branch").value,
      institute: document.getElementById("filter-institute").value,
      sort: document.getElementById("sort-select").value,
    };
  }

  function countActiveFilters(f) {
    return [f.type, f.chance, f.branch, f.institute].filter(Boolean).length;
  }

  function applyFiltersAndRender() {
    const f = getActiveFilters();

    filtered = allResults.filter((r) => {
      if (f.q && !(r.institute.toLowerCase().includes(f.q) || r.branch.toLowerCase().includes(f.q))) return false;
      if (f.type && r.institute_type !== f.type) return false;
      if (f.chance && r.chance !== f.chance) return false;
      if (f.branch && r.branch_category !== f.branch) return false;
      if (f.institute && r.institute !== f.institute) return false;
      return true;
    });

    filtered = sortResults(filtered, f.sort);

    const badge = document.getElementById("filter-badge");
    const activeCount = countActiveFilters(f);
    badge.style.display = activeCount ? "flex" : "none";
    badge.textContent = activeCount;

    currentPage = 1;
    renderPage();
  }

  function sortResults(list, sortKey) {
    const typeRank = { IIT: 0, NIT: 1, IIIT: 2, GFTI: 3 };
    const chanceRank = { Safe: 0, Competitive: 1, Dream: 2 };
    const copy = [...list];
    if (sortKey === "institute_reputation") {
      copy.sort((a, b) => (typeRank[a.institute_type] - typeRank[b.institute_type]) || (a.closing_rank - b.closing_rank));
    } else if (sortKey === "admission_probability") {
      copy.sort((a, b) => (chanceRank[a.chance] - chanceRank[b.chance]) || (b.score - a.score));
    } else if (sortKey === "branch_preference") {
      copy.sort((a, b) => (b.affinity_score - a.affinity_score) || (b.score - a.score) || (typeRank[a.institute_type] - typeRank[b.institute_type]));
    } else {
      copy.sort((a, b) => (b.score - a.score) || (typeRank[a.institute_type] - typeRank[b.institute_type]) || (chanceRank[a.chance] - chanceRank[b.chance]));
    }
    return copy;
  }

  // --- Rendering result cards ---
  function renderPage() {
    const list = document.getElementById("result-list");
    const countEl = document.getElementById("results-count");
    const topPickEl = document.getElementById("top-pick-container");

    if (!filtered.length) {
      list.innerHTML = "";
      if (topPickEl) topPickEl.innerHTML = "";
      countEl.textContent = "No results match your filters.";
      document.getElementById("pagination").innerHTML = "";
      return;
    }

    countEl.textContent = `${filtered.length} option${filtered.length === 1 ? "" : "s"} found`;

    if (topPickEl) {
      const topR = filtered[0];
      const typeClass = `pill-${topR.institute_type.toLowerCase()}`;
      const chanceClass = `chance-${topR.chance.toLowerCase()}`;
      topPickEl.innerHTML = `
        <div class="card" style="margin-bottom: 20px; padding: 20px; border-color: var(--amber); background: linear-gradient(to right, var(--amber-dim), transparent);">
          <div style="display: flex; gap: 16px; align-items: flex-start; justify-content: space-between; flex-wrap: wrap;">
            <div style="flex: 1; min-width: 280px;">
              <div style="font-family: var(--font-mono); font-size: 11px; color: var(--amber); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 8px;">Top Pick for You</div>
              <h3 style="margin-bottom: 4px; font-size: 16px; line-height: 1.3;">${esc(topR.institute)}</h3>
              <div style="font-size: 13.5px; color: var(--text-secondary); margin-bottom: 12px;">${esc(topR.branch)}</div>
              <p style="font-size: 13px; line-height: 1.5; color: var(--text-primary); margin: 0;">${esc(topR.reason)}</p>
            </div>
            <div style="text-align: right; display: flex; flex-direction: column; align-items: flex-end; gap: 8px;">
              <div class="result-score" style="font-size: 24px; font-weight: 700; font-family: var(--font-mono);">${topR.score}<span class="of100" style="font-size: 12px; font-weight: 400; color: var(--text-muted);">/100</span></div>
              <div style="display: flex; gap: 6px;">
                <span class="pill ${typeClass}">${topR.institute_type}</span>
                <span class="chance-tag ${chanceClass}">${topR.chance}</span>
              </div>
            </div>
          </div>
        </div>
      `;
    }

    const totalPages = Math.ceil(filtered.length / PAGE_SIZE);
    currentPage = Math.min(currentPage, totalPages);
    const start = (currentPage - 1) * PAGE_SIZE;
    const pageItems = filtered.slice(start, start + PAGE_SIZE);

    list.innerHTML = pageItems.map(renderCard).join("");

    renderPagination(totalPages);
  }

  function renderCard(r) {
    const chanceClass = `chance-${r.chance.toLowerCase()}`;
    const typeClass = `pill-${r.institute_type.toLowerCase()}`;

    // Gauge: position the student's rank between 0 (opening) and a scale
    // that extends slightly past closing rank, matching the 1.15x stretch
    // margin the backend allows.
    const scaleMax = Math.max(r.closing_rank * 1.15, r.opening_rank + 1);
    const openPct = clampPct((r.opening_rank / scaleMax) * 100);
    const closePct = clampPct((r.closing_rank / scaleMax) * 100);
    const markerPct = clampPct((r.student_rank / scaleMax) * 100);
    const chanceColorVar = { Dream: "var(--rose)", Competitive: "var(--amber)", Safe: "var(--teal)" }[r.chance];

    return `
      <div class="card result-card" data-id="${r.result_id}" title="${esc(r.institute)} — ${esc(r.branch)}">
        <div class="result-main">
          <div class="top-row">
            <span class="pill ${typeClass}">${r.institute_type}</span>
            <span class="chance-tag ${chanceClass}">${r.chance}</span>
          </div>
          <div class="inst-name">${esc(r.institute)}</div>
          <div class="branch-name">${esc(r.branch)}</div>
          <div class="reason">${esc(r.reason)}</div>
        </div>
        <div class="result-ranks">
          <div class="rank-figures">
            <span>OR <b class="mono">${r.opening_rank.toLocaleString()}</b></span>
            <span>CR <b class="mono">${r.closing_rank.toLocaleString()}</b></span>
          </div>
          <div class="rank-gauge">
            <div class="rank-gauge-fill" style="left:${openPct}%; width:${Math.max(closePct - openPct, 1)}%;"></div>
            <div class="rank-gauge-marker" style="left:${markerPct}%; color:${chanceColorVar};"></div>
          </div>
        </div>
        <div class="result-actions">
          <span class="field-hint" style="margin:0;">${esc(r.rank_type_used)}</span>
          <div class="result-score">${r.score}<span class="of100">/100</span></div>
        </div>
      </div>
    `;
  }

  function clampPct(v) { return Math.max(0, Math.min(v, 100)); }

  function renderPagination(totalPages) {
    const el = document.getElementById("pagination");
    if (totalPages <= 1) { el.innerHTML = ""; return; }

    let html = `<button class="page-btn" id="prev-page" ${currentPage === 1 ? "disabled" : ""}>‹</button>`;
    for (let i = 1; i <= totalPages; i++) {
      if (totalPages > 7 && Math.abs(i - currentPage) > 2 && i !== 1 && i !== totalPages) {
        if (i === 2 || i === totalPages - 1) html += `<span class="page-btn" style="border:none; cursor:default;">…</span>`;
        continue;
      }
      html += `<button class="page-btn ${i === currentPage ? "active" : ""}" data-page="${i}">${i}</button>`;
    }
    html += `<button class="page-btn" id="next-page" ${currentPage === totalPages ? "disabled" : ""}>›</button>`;
    el.innerHTML = html;

    el.querySelectorAll("[data-page]").forEach((btn) => {
      btn.addEventListener("click", () => { currentPage = parseInt(btn.dataset.page, 10); renderPage(); window.scrollTo({ top: 0, behavior: "smooth" }); });
    });
    const prev = document.getElementById("prev-page");
    const next = document.getElementById("next-page");
    if (prev) prev.addEventListener("click", () => { currentPage--; renderPage(); });
    if (next) next.addEventListener("click", () => { currentPage++; renderPage(); });
  }

  // --- Toolbar bindings ---
  function bindToolbar() {
    document.getElementById("search-input").addEventListener("input", debounce(applyFiltersAndRender, 200));
    document.getElementById("sort-select").addEventListener("change", applyFiltersAndRender);
    document.getElementById("filter-type").addEventListener("change", applyFiltersAndRender);
    document.getElementById("filter-chance").addEventListener("change", applyFiltersAndRender);
    document.getElementById("filter-branch").addEventListener("change", applyFiltersAndRender);
    document.getElementById("filter-institute").addEventListener("change", applyFiltersAndRender);

    document.getElementById("filter-toggle").addEventListener("click", () => {
      document.getElementById("filters-panel").classList.toggle("open");
    });
  }

  function debounce(fn, ms) {
    let t;
    return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
  }

  function esc(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
  }

  init();
})();
