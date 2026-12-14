/* Mail Checker Frontend Controller */

(() => {
  const HISTORY_KEY = "mail_checker_history_v1";
  const THEME_KEY = "mail_checker_theme_v1";
  const RING_CIRCUMFERENCE = 2 * Math.PI * 52; // ~326.73

  let currentSingleResult = null;
  let bulkResults = [];
  let activeBulkFilter = "all";
  let historyItems = loadHistory();

  // DOM References
  const htmlEl = document.documentElement;
  const themeToggle = document.getElementById("themeToggle");
  const sunIcon = document.getElementById("themeIconSun");
  const moonIcon = document.getElementById("themeIconMoon");

  const tabBtns = document.querySelectorAll(".tab-btn");
  const tabPanels = document.querySelectorAll(".tab-panel");
  const historyCountEl = document.getElementById("historyCount");

  // Single check DOM
  const singleForm = document.getElementById("singleForm");
  const emailInput = document.getElementById("emailInput");
  const verifyBtn = document.getElementById("verifyBtn");
  const singleError = document.getElementById("singleError");
  const singleResultEl = document.getElementById("singleResult");
  const scoreRingProgress = document.getElementById("scoreRingProgress");
  const resultScore = document.getElementById("resultScore");
  const resultEmail = document.getElementById("resultEmail");
  const resultStatusBadge = document.getElementById("resultStatusBadge");
  const resultSummaryText = document.getElementById("resultSummaryText");
  const suggestionBox = document.getElementById("suggestionBox");
  const suggestionBtn = document.getElementById("suggestionBtn");
  const exportSingleBtn = document.getElementById("exportSingleBtn");

  // Bulk check DOM
  const bulkTextarea = document.getElementById("bulkTextarea");
  const bulkFileInput = document.getElementById("bulkFileInput");
  const bulkVerifyBtn = document.getElementById("bulkVerifyBtn");
  const bulkDemoBtn = document.getElementById("bulkDemoBtn");
  const bulkClearBtn = document.getElementById("bulkClearBtn");
  const bulkError = document.getElementById("bulkError");
  const bulkResultsSection = document.getElementById("bulkResultsSection");
  const bulkTableBody = document.getElementById("bulkTableBody");
  const exportBulkBtn = document.getElementById("exportBulkBtn");
  const bulkFilterBtns = document.querySelectorAll("#bulkFilters .filter-chip");

  // History DOM
  const historyEmpty = document.getElementById("historyEmpty");
  const historyTableWrap = document.getElementById("historyTableWrap");
  const historyTableBody = document.getElementById("historyTableBody");
  const exportHistoryBtn = document.getElementById("exportHistoryBtn");
  const clearHistoryBtn = document.getElementById("clearHistoryBtn");

  /* ---------- Theme Handling ---------- */
  function applyTheme(theme) {
    htmlEl.setAttribute("data-theme", theme);
    localStorage.setItem(THEME_KEY, theme);
    if (theme === "dark") {
      sunIcon.classList.remove("hidden");
      moonIcon.classList.add("hidden");
    } else {
      sunIcon.classList.add("hidden");
      moonIcon.classList.remove("hidden");
    }
  }

  const savedTheme = localStorage.getItem(THEME_KEY) || "dark";
  applyTheme(savedTheme);

  themeToggle.addEventListener("click", () => {
    const next = htmlEl.getAttribute("data-theme") === "dark" ? "light" : "dark";
    applyTheme(next);
  });

  /* ---------- Tabs Handling ---------- */
  function switchTab(tabName) {
    tabBtns.forEach((btn) => {
      const active = btn.dataset.tab === tabName;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", String(active));
    });
    tabPanels.forEach((panel) => {
      panel.classList.toggle("active", panel.id === `panel-${tabName}`);
    });
  }

  tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  /* ---------- Helpers ---------- */
  function setLoading(button, isLoading) {
    button.disabled = isLoading;
    const spinner = button.querySelector(".spinner");
    if (spinner) spinner.classList.toggle("hidden", !isLoading);
  }

  function showError(box, message) {
    box.textContent = message;
    box.classList.remove("hidden");
  }

  function hideError(box) {
    box.textContent = "";
    box.classList.add("hidden");
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
  }

  function statusClass(color) {
    if (color === "green") return "status-green";
    if (color === "orange") return "status-orange";
    return "status-red";
  }

  function colorHex(color) {
    if (color === "green") return "#10b981";
    if (color === "orange") return "#f59e0b";
    return "#ef4444";
  }

  function setMiniBadge(el, label, variant) {
    el.textContent = label;
    el.className = `mini-badge ${variant}`;
  }

  /* ---------- Single Verification ---------- */
  async function runSingleCheck(email) {
    hideError(singleError);
    setLoading(verifyBtn, true);

    try {
      const response = await fetch("/api/verify", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      const data = await response.json();

      if (!response.ok) {
        showError(singleError, data.error || "Erreur lors de la vérification.");
        return;
      }

      currentSingleResult = data;
      renderSingleResult(data);
      addToHistory(data);
    } catch (err) {
      showError(singleError, "Impossible de joindre le serveur de vérification.");
    } finally {
      setLoading(verifyBtn, false);
    }
  }

  function renderSingleResult(data) {
    singleResultEl.classList.remove("hidden");

    // Score ring animation
    const offset = RING_CIRCUMFERENCE * (1 - data.score / 100);
    scoreRingProgress.style.strokeDashoffset = String(offset);
    scoreRingProgress.style.stroke = colorHex(data.color);
    resultScore.textContent = `${data.score}%`;
    resultScore.style.color = colorHex(data.color);

    resultEmail.textContent = data.email;
    resultStatusBadge.textContent = `${data.status} (${data.score}%)`;
    resultStatusBadge.className = `status-badge ${statusClass(data.color)}`;

    if (data.status === "Valide") {
      resultSummaryText.textContent =
        "Adresse fiable : syntaxe valide, domaine actif et prêt à recevoir des emails.";
    } else if (data.status === "Risqué") {
      resultSummaryText.textContent =
        "Adresse exploitable avec prudence (adresse de rôle, domaine temporaire ou MX absent).";
    } else {
      resultSummaryText.textContent =
        "Adresse non fiable : syntaxe incorrecte ou domaine incapable de recevoir des emails.";
    }

    if (data.suggestion) {
      suggestionBox.classList.remove("hidden");
      suggestionBtn.textContent = data.suggestion;
    } else {
      suggestionBox.classList.add("hidden");
    }

    // 5 checks
    setMiniBadge(
      document.getElementById("badgeSyntax"),
      data.syntax_valid ? "Valide" : "Invalide",
      data.syntax_valid ? "mini-ok" : "mini-bad"
    );
    document.getElementById("descSyntax").textContent = data.syntax_valid
      ? "Format local@domaine conforme."
      : "Format email non conforme.";

    if (!data.syntax_valid) {
      setMiniBadge(document.getElementById("badgeDomain"), "Non vérifié", "mini-bad");
      document.getElementById("descDomain").textContent = "Syntaxe requise avant test DNS.";
    } else if (!data.dns_reachable) {
      setMiniBadge(document.getElementById("badgeDomain"), "DNS indisponible", "mini-warn");
      document.getElementById("descDomain").textContent = "Résolution DNS impossible actuellement.";
    } else {
      setMiniBadge(
        document.getElementById("badgeDomain"),
        data.domain_exists ? "Existe" : "Inexistant",
        data.domain_exists ? "mini-ok" : "mini-bad"
      );
      document.getElementById("descDomain").textContent = data.domain_exists
        ? `Le domaine ${data.domain} répond au DNS.`
        : `Le domaine ${data.domain} est introuvable.`;
    }

    if (!data.syntax_valid) {
      setMiniBadge(document.getElementById("badgeMx"), "Non vérifié", "mini-bad");
      document.getElementById("descMx").textContent = "Analyse MX ignorée.";
    } else if (!data.dns_reachable) {
      setMiniBadge(document.getElementById("badgeMx"), "Indisponible", "mini-warn");
      document.getElementById("descMx").textContent = "Impossible d'interroger les MX.";
    } else {
      setMiniBadge(
        document.getElementById("badgeMx"),
        data.mx_valid ? "MX Actif" : "Aucun MX",
        data.mx_valid ? "mini-ok" : "mini-bad"
      );
      document.getElementById("descMx").textContent = data.mx_valid
        ? `${data.mx_records.length} serveur(s) de messagerie trouvé(s).`
        : "Ne peut pas recevoir d'emails via MX.";
    }

    setMiniBadge(
      document.getElementById("badgeDisposable"),
      data.is_disposable ? "Jetable" : "Standard",
      data.is_disposable ? "mini-warn" : "mini-ok"
    );
    document.getElementById("descDisposable").textContent = data.is_disposable
      ? "Domaine temporaire détecté."
      : "Fournisseur non temporaire.";

    setMiniBadge(
      document.getElementById("badgeRole"),
      data.is_role_based ? "Rôle générique" : "Nominative",
      data.is_role_based ? "mini-warn" : "mini-ok"
    );
    document.getElementById("descRole").textContent = data.is_role_based
      ? `Préfixe générique (${data.local_part}@).`
      : "Adresse non identifiée comme rôle générique.";

    // Reasons
    const reasonsList = document.getElementById("reasonsList");
    reasonsList.innerHTML = data.reasons
      .map((r) => `<li>${escapeHtml(r)}</li>`)
      .join("");

    // MX list
    const mxList = document.getElementById("mxList");
    if (data.mx_records && data.mx_records.length > 0) {
      mxList.innerHTML = data.mx_records
        .map(
          (mx) =>
            `<div class="mx-item"><span>${escapeHtml(mx.exchange)}</span><span class="mx-prio">prio ${mx.priority}</span></div>`
        )
        .join("");
    } else {
      mxList.innerHTML = `<p class="muted">Aucun enregistrement MX détecté.</p>`;
    }
  }

  singleForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const email = emailInput.value.trim();
    if (!email) {
      showError(singleError, "Veuillez saisir une adresse email.");
      return;
    }
    runSingleCheck(email);
  });

  document.querySelectorAll(".chip-example").forEach((chip) => {
    chip.addEventListener("click", () => {
      emailInput.value = chip.dataset.email;
      runSingleCheck(chip.dataset.email);
    });
  });

  suggestionBtn.addEventListener("click", () => {
    const corrected = suggestionBtn.textContent.trim();
    if (corrected) {
      emailInput.value = corrected;
      runSingleCheck(corrected);
    }
  });

  /* ---------- Bulk Verification ---------- */
  bulkDemoBtn.addEventListener("click", () => {
    bulkTextarea.value = [
      "fatima.berrichi@gmail.com",
      "salma.ayadi@outlook.com",
      "contact@gmail.com",
      "admin@yahoo.com",
      "temp@yopmail.com",
      "demo@mailinator.com",
      "test@domaine-inexistant-2026.xyz",
      "mauvaise_syntaxe@@test",
    ].join("\n");
  });

  bulkClearBtn.addEventListener("click", () => {
    bulkTextarea.value = "";
    bulkResults = [];
    bulkResultsSection.classList.add("hidden");
    hideError(bulkError);
  });

  bulkFileInput.addEventListener("change", (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      bulkTextarea.value = String(reader.result || "");
    };
    reader.readAsText(file, "utf-8");
  });

  bulkVerifyBtn.addEventListener("click", async () => {
    hideError(bulkError);
    const raw = bulkTextarea.value.trim();
    if (!raw) {
      showError(bulkError, "Veuillez coller au moins une adresse email.");
      return;
    }

    setLoading(bulkVerifyBtn, true);
    try {
      const response = await fetch("/api/verify-bulk", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ emails: raw }),
      });
      const data = await response.json();

      if (!response.ok) {
        showError(bulkError, data.error || "Erreur lors de l'analyse en masse.");
        return;
      }

      bulkResults = data.results || [];
      activeBulkFilter = "all";
      bulkFilterBtns.forEach((b) =>
        b.classList.toggle("active", b.dataset.filter === "all")
      );

      document.getElementById("kpiTotal").textContent = data.summary.total;
      document.getElementById("kpiValid").textContent = data.summary.valid;
      document.getElementById("kpiRisky").textContent = data.summary.risky;
      document.getElementById("kpiInvalid").textContent = data.summary.invalid;

      bulkResultsSection.classList.remove("hidden");
      renderBulkTable();

      // Append latest batch to history (most recent first)
      bulkResults.slice().reverse().forEach((item) => addToHistory(item));
    } catch (err) {
      showError(bulkError, "Erreur réseau lors de la vérification en masse.");
    } finally {
      setLoading(bulkVerifyBtn, false);
    }
  });

  bulkFilterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeBulkFilter = btn.dataset.filter;
      bulkFilterBtns.forEach((b) => b.classList.toggle("active", b === btn));
      renderBulkTable();
    });
  });

  function renderBulkTable() {
    const filtered =
      activeBulkFilter === "all"
        ? bulkResults
        : bulkResults.filter((r) => r.status === activeBulkFilter);

    bulkTableBody.innerHTML = filtered
      .map(
        (r) => `
      <tr>
        <td class="mono">${escapeHtml(r.email)}</td>
        <td><span class="status-badge ${statusClass(r.color)}">${escapeHtml(r.status)}</span></td>
        <td><strong>${r.score}%</strong></td>
        <td>${r.syntax_valid ? "Oui" : "Non"}</td>
        <td>${r.domain_exists ? "Oui" : "Non"}</td>
        <td>${r.mx_valid ? "Oui (" + r.mx_records.length + ")" : "Non"}</td>
        <td>${r.is_disposable ? "Oui" : "Non"}</td>
        <td>${r.is_role_based ? "Oui" : "Non"}</td>
      </tr>
    `
      )
      .join("");
  }

  /* ---------- History (localStorage) ---------- */
  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }

  function saveHistory() {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(historyItems));
  }

  function addToHistory(result) {
    const entry = {
      ...result,
      checked_at: new Date().toLocaleString("fr-FR", {
        day: "2-digit",
        month: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      }),
    };
    historyItems = [
      entry,
      ...historyItems.filter((item) => item.email !== result.email),
    ].slice(0, 100);
    saveHistory();
    renderHistory();
  }

  function renderHistory() {
    historyCountEl.textContent = String(historyItems.length);
    if (historyItems.length === 0) {
      historyEmpty.classList.remove("hidden");
      historyTableWrap.classList.add("hidden");
      return;
    }

    historyEmpty.classList.add("hidden");
    historyTableWrap.classList.remove("hidden");

    historyTableBody.innerHTML = historyItems
      .map((item, idx) => {
        const flags = [];
        if (item.is_disposable) flags.push("Jetable");
        if (item.is_role_based) flags.push("Rôle");
        if (!item.syntax_valid) flags.push("Syntaxe KO");
        return `
          <tr data-history-index="${idx}">
            <td>${escapeHtml(item.checked_at || "-")}</td>
            <td class="mono">${escapeHtml(item.email)}</td>
            <td><span class="status-badge ${statusClass(item.color)}">${escapeHtml(item.status)}</span></td>
            <td><strong>${item.score}%</strong></td>
            <td>${item.mx_valid ? "Actif" : "Aucun"}</td>
            <td>${flags.length ? escapeHtml(flags.join(", ")) : "Standard"}</td>
          </tr>
        `;
      })
      .join("");

    historyTableBody.querySelectorAll("tr").forEach((row) => {
      row.addEventListener("click", () => {
        const idx = Number(row.dataset.historyIndex);
        const item = historyItems[idx];
        if (!item) return;
        currentSingleResult = item;
        emailInput.value = item.email;
        renderSingleResult(item);
        switchTab("single");
      });
    });
  }

  clearHistoryBtn.addEventListener("click", () => {
    historyItems = [];
    saveHistory();
    renderHistory();
  });

  /* ---------- CSV Export via Flask API ---------- */
  async function exportResultsToCsv(results, filename = "mail_checker_resultats.csv") {
    if (!results || results.length === 0) return;
    try {
      const response = await fetch("/api/export-csv", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ results }),
      });
      if (!response.ok) return;

      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error("Erreur lors de l'export CSV :", err);
    }
  }

  exportSingleBtn.addEventListener("click", () => {
    if (currentSingleResult) {
      exportResultsToCsv([currentSingleResult], "mail_checker_analyse.csv");
    }
  });

  exportBulkBtn.addEventListener("click", () => {
    const filtered =
      activeBulkFilter === "all"
        ? bulkResults
        : bulkResults.filter((r) => r.status === activeBulkFilter);
    exportResultsToCsv(filtered, "mail_checker_masse.csv");
  });

  exportHistoryBtn.addEventListener("click", () => {
    exportResultsToCsv(historyItems, "mail_checker_historique.csv");
  });

  // Initial render
  renderHistory();
})();
