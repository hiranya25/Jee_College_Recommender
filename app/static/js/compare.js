(() => {
  let items = [];

  function init() {
    items = Store.get("compare_items") || [];
    if (items.length < 2) {
      document.getElementById("compare-empty").style.display = "block";
      return;
    }
    render();
  }

  function removeItem(id) {
    items = items.filter((i) => i.result_id !== id);
    Store.set("compare_items", items);
    if (items.length < 2) {
      document.getElementById("compare-content").innerHTML = "";
      document.getElementById("compare-empty").style.display = "block";
      return;
    }
    render();
  }

  function render() {
    const container = document.getElementById("compare-content");

    const rows = [
      { label: "Institute", render: (r) => `<div class="col-head">${esc(r.institute)}</div>` },
      { label: "Type", render: (r) => `<span class="pill pill-${r.institute_type.toLowerCase()}">${r.institute_type}</span>` },
      { label: "Branch", render: (r) => `${esc(r.branch)}<div class="branch-sub">${esc(r.branch_category)}</div>` },
      { label: "State", render: (r) => esc(r.state || "—") },
      { label: "Opening rank", render: (r) => `<span class="mono-cell">${r.opening_rank.toLocaleString()}</span>` },
      { label: "Closing rank", render: (r) => `<span class="mono-cell">${r.closing_rank.toLocaleString()}</span>` },
      { label: "Your rank", render: (r) => `<span class="mono-cell">${r.student_rank.toLocaleString()} <span style="color:var(--text-muted); font-size:11.5px;">(${esc(r.rank_type_used)})</span></span>` },
      { label: "Chance", render: (r) => `<span class="chance-tag chance-${r.chance.toLowerCase()}">${r.chance}</span>` },
      { label: "Score", render: (r) => `<span class="score-cell">${r.score}<span style="font-size:12px; color:var(--text-muted); font-weight:400;">/100</span></span>` },
      { label: "Career match", render: (r) => `<span style="font-size:13px; color:var(--text-secondary);">${esc(r.career_match)}</span>` },
      { label: "Reason", render: (r) => `<span style="font-size:12.5px; color:var(--text-muted); line-height:1.5;">${esc(r.reason)}</span>` },
    ];

    let html = `<div class="card compare-table-wrap"><table class="compare-table"><tbody>`;
    rows.forEach((row) => {
      html += `<tr><th>${row.label}</th>`;
      items.forEach((item) => {
        const removeBtn = row.label === "Institute"
          ? `<button class="remove-col-btn" data-remove="${item.result_id}" title="Remove from comparison"><svg width="14" height="14" viewBox="0 0 14 14" fill="none"><path d="M3 3l8 8M11 3l-8 8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg></button>`
          : "";
        html += `<td>${row.render(item)}${removeBtn}</td>`;
      });
      html += `</tr>`;
    });
    html += `</tbody></table></div>`;

    container.innerHTML = html;

    container.querySelectorAll("[data-remove]").forEach((btn) => {
      btn.addEventListener("click", () => removeItem(btn.dataset.remove));
    });
  }

  function esc(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
  }

  init();
})();
