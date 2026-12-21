/* Sportation Match Analyzer Frontend — Connects directly to local FastAPI CV + ML backend */

const I18N = {
  en: {
    nav_analyze: "New Match Analysis",
    nav_dashboard: "Match Dashboard",
    nav_club: "Club & Squad Studio",
    nav_models: "Models & System",
    recent_matches: "Recent Matches",
    no_matches: "No analyzed matches yet.",
    quick_demo: "Run 1-Click Sample Demo",
    analyze_title: "Analyze a Match",
    analyze_sub: "Upload match footage for end-to-end CV + ML tracking, upload a tracking CSV, or launch a synthetic sample match.",
    tab_video: "Match Video (CV → ML)",
    tab_csv: "Tracking CSV (ML Fast Mode)",
    match_title: "Match Title",
    compute_device: "Compute Device",
    team_a_label: "Team A (Home)",
    team_b_label: "Team B (Away)",
    drop_video: "Drop match video (.mp4) here or click to browse",
    drop_video_hint: "Videos stay 100% on your local machine — nothing is uploaded to external servers.",
    local_video_path: "Or enter a local disk path (ideal for 2–6 GB full matches)",
    opt_ball: "Ball Tracking",
    opt_homography: "2D Pitch Homography",
    opt_radar: "2D Tactical Radar Overlay",
    opt_stride: "Frame Stride:",
    custom_models_title: "Custom YOLO Model Weights (Optional)",
    start_video_btn: "Start Video Analysis (CV + ML)",
    drop_csv: "Drop tracking CSV file here or click to browse",
    opt_stabilize: "Run Post-Hoc ID Stabilization",
    start_csv_btn: "Analyze Tracking CSV (ML)",
    no_match_selected: "No Match Selected",
    no_match_selected_sub: "Select a match from the left sidebar, upload a video/CSV, or run the 1-click sample demo.",
    delete_match: "Delete",
    kpi_possession: "Ball Possession",
    kpi_distance: "Total Running Distance",
    kpi_passes: "Passes & Accuracy",
    kpi_events: "Shots & Crosses",
    dtab_charts: "Heatmaps & Tactical Charts",
    dtab_players: "Player Stats & Squad Mapping",
    dtab_video: "Video & Markers",
    dtab_qa: "Tactical Assistant (Q&A)",
    mapping_hint: "Assign detected Tracker IDs to real players from your Club & Squad Studio.",
    markers_title: "Tactical Video Markers",
    add_marker_btn: "+ Add Marker at Current Time",
    qa_title: "Tactical Match Assistant",
    qa_sub: "Answers strictly from measured match metrics (works offline locally; automatically uses Gemini or OpenAI when API keys are set in .env).",
    club_title: "Club & Squad Personalization Studio",
    club_sub: "Customize your club name, logo, kit colors, teams, and player rosters. Everything is stored privately on your computer.",
    club_branding: "Club Branding & Logo",
    upload_logo: "Upload Club Logo",
    remove_logo: "Remove Logo",
    club_name_label: "Club Name",
    save_branding: "Save Club Branding",
    teams_roster: "Teams & Squad Rosters",
    models_title: "Models & System Diagnostics",
    models_sub: "Check GPU availability, verify YOLO .pt model weights, or download official release weights.",
    download_models_btn: "Download Official Models",
  },
  tr: {
    nav_analyze: "Yeni Maç Analizi",
    nav_dashboard: "Maç Paneli",
    nav_club: "Kulüp & Kadro Stüdyosu",
    nav_models: "Modeller & Sistem",
    recent_matches: "Son Maçlar",
    no_matches: "Henüz analiz edilmiş maç yok.",
    quick_demo: "Tek Tıkla Örnek Maç Demosu",
    analyze_title: "Maç Analizi Başlat",
    analyze_sub: "Uçtan uca CV + ML analizi için maç videosu yükleyin, takip CSV'si analiz edin veya sentetik örnek maç çalıştırın.",
    tab_video: "Maç Videosu (CV → ML)",
    tab_csv: "Takip CSV (Hızlı ML Modu)",
    match_title: "Maç Başlığı",
    compute_device: "Hesaplama Cihazı",
    team_a_label: "Takım A (Ev Sahibi)",
    team_b_label: "Takım B (Deplasman)",
    drop_video: "Maç videosunu (.mp4) buraya sürükleyin veya seçin",
    drop_video_hint: "Videolar %100 kendi bilgisayarınızda kalır — dış sunucuya gönderilmez.",
    local_video_path: "Veya yerel disk yolu girin (2–6 GB tam maçlar için ideal)",
    opt_ball: "Top Takibi",
    opt_homography: "2B Saha Homografisi",
    opt_radar: "2B Taktiksel Radar",
    opt_stride: "Kare Atlama (Stride):",
    custom_models_title: "Özel YOLO Model Ağırlıkları (Opsiyonel)",
    start_video_btn: "Video Analizini Başlat (CV + ML)",
    drop_csv: "Takip CSV dosyasını buraya sürükleyin veya seçin",
    opt_stabilize: "ID Stabilizasyonu Çalıştır",
    start_csv_btn: "Takip CSV Analiz Et (ML)",
    no_match_selected: "Maç Seçilmedi",
    no_match_selected_sub: "Sol listeden bir maç seçin, video/CSV yükleyin veya tek tıkla örnek demoyu çalıştırın.",
    delete_match: "Sil",
    kpi_possession: "Topa Sahip Olma",
    kpi_distance: "Toplam Koşu Mesafesi",
    kpi_passes: "Paslar & İsabet",
    kpi_events: "Şutlar & Ortalar",
    dtab_charts: "Isı Haritaları & Grafikler",
    dtab_players: "Oyuncu İstatistikleri & Kadro Eşleştirme",
    dtab_video: "Video & İşaretçiler",
    dtab_qa: "Taktiksel Asistan (Soru-Cevap)",
    mapping_hint: "CV'nin bulduğu Tracker ID'leri Kulüp Stüdyosu'ndaki gerçek oyuncularınızla eşleştirin.",
    markers_title: "Taktiksel Video İşaretçileri",
    add_marker_btn: "+ Şu Anki Süreye İşaretçi Ekle",
    qa_title: "Taktiksel Maç Asistanı",
    qa_sub: "Yalnızca ölçülen gerçek maç metriklerinden yanıtlar (çevrimdışı yerel çalışır; .env içinde Gemini/OpenAI anahtarı varsa LLM kullanır).",
    club_title: "Kulüp & Kadro Kişiselleştirme Stüdyosu",
    club_sub: "Kulüp adınızı, logonuzu, forma renklerinizi, takımlarınızı ve oyuncu kadronuzu tanımlayın. Tüm veriler bilgisayarınızda gizli saklanır.",
    club_branding: "Kulüp Kimliği & Logo",
    upload_logo: "Kulüp Logosu Yükle",
    remove_logo: "Logoyu Kaldır",
    club_name_label: "Kulüp Adı",
    save_branding: "Kulüp Kimliğini Kaydet",
    teams_roster: "Takımlar & Oyuncu Kadroları",
    models_title: "Modeller & Sistem Durumu",
    models_sub: "GPU durumunu kontrol edin, YOLO .pt ağırlıklarını doğrulayın veya resmi sürüm ağırlıklarını indirin.",
    download_models_btn: "Resmi Modelleri İndir",
  },
};

const CHART_TITLES = {
  heatmap_team_0: "Team A — Spatial Heatmap",
  heatmap_team_1: "Team B — Spatial Heatmap",
  comparison_top_4_players: "Top 4 Featured Players — Heatmaps",
  passing_network_team_0: "Team A — Passing Network",
  passing_network_team_1: "Team B — Passing Network",
  passes_team_0: "Team A — Pass Map",
  passes_team_1: "Team B — Pass Map",
  average_positions: "Average Player Positions (Both Teams)",
  running_distances: "Running Distance per Player",
  running_distance_by_team: "Team Running Distance Share",
  pass_zone_distribution: "Successful Passes by Pitch Third",
  defensive_transition_team_0: "Team A — Defensive Transition Shape",
  defensive_transition_team_1: "Team B — Defensive Transition Shape",
  team_0_pass_accuracy: "Team A — Pass Accuracy",
  team_1_pass_accuracy: "Team B — Pass Accuracy",
  team_0_gain_loss_diff: "Team A — Ball Gain vs Loss",
  team_1_gain_loss_diff: "Team B — Ball Gain vs Loss",
};

const state = {
  lang: localStorage.getItem("sportation_lang") || "en",
  clubProfile: null,
  selectedStudioTeamId: null,
  jobs: [],
  activeJobId: null,
  activeJob: null,
  activeSummary: null,
  pollTimer: null,
  modelStatus: null,
};

const $ = (id) => document.getElementById(id);

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

async function api(url, options = {}) {
  const res = await fetch(url, options);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

function applyLanguage(lang) {
  state.lang = lang;
  localStorage.setItem("sportation_lang", lang);
  const dict = I18N[lang] || I18N.en;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.dataset.i18n;
    if (dict[key]) el.textContent = dict[key];
  });
  $("langEnBtn").classList.toggle("active", lang === "en");
  $("langTrBtn").classList.toggle("active", lang === "tr");
}

function switchView(viewName) {
  document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
  $(`view-${viewName}`).classList.add("active");
  const btn = document.querySelector(`.nav-btn[data-view="${viewName}"]`);
  if (btn) btn.classList.add("active");
}

// =========================================================================
// Club Branding & Squad Studio
// =========================================================================
async function loadClubProfile() {
  state.clubProfile = await api("/api/club");
  renderClubBranding();
  renderTeamSelectors();
  renderClubStudio();
}

function renderClubBranding() {
  const p = state.clubProfile;
  if (!p) return;
  document.documentElement.style.setProperty("--club-primary", p.primary_color || "#528dff");
  document.documentElement.style.setProperty("--club-secondary", p.secondary_color || "#51d9c1");

  $("brandClubName").textContent = p.club_name || "Sportation Club";
  $("brandLogoFallback").textContent = p.short_name || "SPT";
  $("studioLogoFallback").textContent = p.short_name || "SPT";

  $("clubNameInput").value = p.club_name || "";
  $("clubShortInput").value = p.short_name || "";
  $("clubPrimaryColor").value = p.primary_color || "#528dff";
  $("clubSecondaryColor").value = p.secondary_color || "#51d9c1";

  const hasLogo = Boolean(p.has_logo && p.logo_url);
  const logoSrc = hasLogo ? p.logo_url : "/static/sportation-logo.png";
  ["brandLogoImg", "studioLogoImg"].forEach((id) => {
    const img = $(id);
    img.classList.remove("hidden");
    img.src = logoSrc;
  });
  $("brandLogoFallback").classList.add("hidden");
  $("studioLogoFallback").classList.add("hidden");
}

function renderTeamSelectors() {
  const teams = state.clubProfile?.teams || [];
  const pairs = [
    ["videoTeam0Select", "videoTeam0Name", "videoTeam0Color", 0],
    ["videoTeam1Select", "videoTeam1Name", "videoTeam1Color", 1],
    ["csvTeam0Select", "csvTeam0Name", "csvTeam0Color", 0],
    ["csvTeam1Select", "csvTeam1Name", "csvTeam1Color", 1],
  ];

  pairs.forEach(([selId, nameId, colId, defaultIdx]) => {
    const sel = $(selId);
    sel.innerHTML = `<option value="">-- Custom --</option>`;
    teams.forEach((t) => {
      const opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = t.name;
      sel.appendChild(opt);
    });
    if (teams[defaultIdx]) {
      sel.value = teams[defaultIdx].id;
      $(nameId).value = teams[defaultIdx].name;
      $(colId).value = teams[defaultIdx].color || "#528dff";
    }
    sel.onchange = () => {
      const chosen = teams.find((t) => t.id === sel.value);
      if (chosen) {
        $(nameId).value = chosen.name;
        $(colId).value = chosen.color || "#528dff";
      }
    };
  });
}

function renderClubStudio() {
  const teams = state.clubProfile?.teams || [];
  const pills = $("studioTeamPills");
  pills.innerHTML = "";

  if (teams.length && !teams.some((t) => t.id === state.selectedStudioTeamId)) {
    state.selectedStudioTeamId = teams[0].id;
  }

  teams.forEach((t) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `team-pill ${t.id === state.selectedStudioTeamId ? "active" : ""}`;
    btn.innerHTML = `<span class="team-dot" style="background:${t.color}"></span>${t.name} (${(t.players || []).length})`;
    btn.onclick = () => {
      state.selectedStudioTeamId = t.id;
      renderClubStudio();
    };
    pills.appendChild(btn);
  });

  const activeTeam = teams.find((t) => t.id === state.selectedStudioTeamId);
  const panel = $("selectedTeamPanel");
  if (!activeTeam) {
    panel.classList.add("hidden");
    return;
  }
  panel.classList.remove("hidden");
  $("selectedTeamTitle").textContent = activeTeam.name;
  $("selectedTeamCount").textContent = `${(activeTeam.players || []).length} players`;

  const list = $("rosterList");
  list.innerHTML = "";
  if (!(activeTeam.players || []).length) {
    list.innerHTML = `<div class="empty-hint">No players in this squad yet. Add players above to map them in match reports.</div>`;
    return;
  }
  activeTeam.players.forEach((pl) => {
    const row = document.createElement("div");
    row.className = "roster-row";
    row.innerHTML = `
      <div><strong>#${pl.number}</strong> ${pl.name} <span class="meta-chip">${pl.position}</span></div>
      <button type="button" class="btn btn-danger btn-sm">Remove</button>
    `;
    row.querySelector("button").onclick = async () => {
      await api(`/api/club/teams/${activeTeam.id}/players/${pl.id}`, { method: "DELETE" });
      await loadClubProfile();
      showToast(`Removed ${pl.name}`);
    };
    list.appendChild(row);
  });
}

// =========================================================================
// Models & System
// =========================================================================
async function loadModelStatus() {
  try {
    state.modelStatus = await api("/api/models/status");
    const ms = state.modelStatus;
    $("deviceChip").textContent = (ms.device || "cpu").toUpperCase();

    const warn = $("videoModelWarning");
    if (!ms.cv_available) {
      warn.textContent =
        state.lang === "tr"
          ? "CV video motoru henüz kurulu değil (LightMode). Video analizi için install.ps1 çalıştırıp uygulamayı yeniden başlatın."
          : "CV video engine is not installed (LightMode). Run install.ps1 / install.sh without LightMode and restart to analyze videos.";
      warn.style.color = "var(--amber)";
    } else if (!ms.all_required_ready) {
      warn.textContent =
        state.lang === "tr"
          ? "YOLO modelleri bulunamadı — 'Modeller & Sistem' sekmesinden tek tıkla indirebilir veya özel .pt yolu verebilirsiniz."
          : "YOLO weights not found yet — download them in 'Models & System' or specify custom .pt paths.";
      warn.style.color = "var(--amber)";
    } else {
      warn.textContent = `Ready on ${(ms.device || "cpu").toUpperCase()}`;
      warn.style.color = "var(--teal)";
    }

    $("modelsSummary").innerHTML = `
      <strong>Compute Device:</strong> ${(ms.device || "cpu").toUpperCase()} &nbsp;|&nbsp;
      <strong>Models Folder:</strong> <code>${ms.models_dir}</code>
    `;

    const grid = $("modelsGrid");
    grid.innerHTML = "";
    (ms.models || []).forEach((m) => {
      const box = document.createElement("div");
      box.className = "model-box";
      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;margin-bottom:6px;">
          <strong style="text-transform:uppercase">${m.role}</strong>
          <span class="${m.exists ? "model-ok" : "model-missing"}">${m.exists ? `OK (${m.size_mb} MB)` : "MISSING"}</span>
        </div>
        <div class="hint-text" style="word-break:break-all">${m.path}</div>
      `;
      grid.appendChild(box);
    });

    if (ms.download?.running) {
      $("modelDownloadStatus").textContent = ms.download.message;
      setTimeout(loadModelStatus, 1500);
    } else if (ms.download?.error) {
      $("modelDownloadStatus").textContent = `Download error: ${ms.download.error}`;
    }
  } catch (err) {
    console.error(err);
  }
}

// =========================================================================
// Jobs & Match Dashboard
// =========================================================================
async function loadJobs() {
  const data = await api("/api/jobs");
  state.jobs = data.jobs || [];
  renderJobsSidebar();
}

function renderJobsSidebar() {
  const list = $("jobsList");
  if (!state.jobs.length) {
    list.innerHTML = `<div class="empty-hint">${(I18N[state.lang] || I18N.en).no_matches}</div>`;
    return;
  }
  list.innerHTML = "";
  state.jobs.forEach((job) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `job-item ${job.id === state.activeJobId ? "active" : ""}`;
    btn.innerHTML = `
      <div class="job-item-title">${job.title}</div>
      <div class="job-item-meta">
        <span>${job.mode.toUpperCase()}</span>
        <span>${job.status === "running" ? `${Math.round(job.progress_pct)}%` : job.status}</span>
      </div>
    `;
    btn.onclick = () => selectJob(job.id);
    list.appendChild(btn);
  });
}

async function selectJob(jobId) {
  state.activeJobId = jobId;
  clearTimeout(state.pollTimer);
  switchView("dashboard");
  await refreshActiveJob();
}

async function refreshActiveJob() {
  if (!state.activeJobId) return;
  try {
    const data = await api(`/api/jobs/${state.activeJobId}`);
    state.activeJob = data.job;
    state.activeSummary = data.summary;
    renderDashboard();
    renderJobsSidebar();

    if (["queued", "running"].includes(state.activeJob.status)) {
      state.pollTimer = setTimeout(refreshActiveJob, 1200);
    } else {
      await loadJobs();
    }
  } catch (err) {
    showToast(err.message);
  }
}

function renderDashboard() {
  const job = state.activeJob;
  const summary = state.activeSummary;

  if (!job) {
    $("dashboardEmpty").classList.remove("hidden");
    $("dashboardContent").classList.add("hidden");
    return;
  }
  $("dashboardEmpty").classList.add("hidden");
  $("dashboardContent").classList.remove("hidden");

  $("dashTitle").textContent = job.title;
  $("dashModeChip").textContent = job.mode.toUpperCase();
  const badge = $("dashStatusBadge");
  badge.textContent = job.status.toUpperCase();
  badge.className = `status-badge ${job.status}`;
  $("dashMetaLine").textContent = `${job.team_0_name} vs ${job.team_1_name} • ${new Date(job.created_at).toLocaleString()}`;

  // Progress & Error visibility
  const isRunning = ["queued", "running"].includes(job.status);
  $("progressCard").classList.toggle("hidden", !isRunning);
  if (isRunning) {
    $("progressStage").textContent = job.stage || "running";
    $("progressMessage").textContent = job.message || "";
    $("progressPct").textContent = `${Math.round(job.progress_pct || 0)}%`;
    $("progressFill").style.width = `${Math.min(100, job.progress_pct || 0)}%`;
  }

  $("errorCard").classList.toggle("hidden", !job.error);
  if (job.error) $("errorText").textContent = job.error;

  const hasSummary = Boolean(summary);
  $("kpiGrid").classList.toggle("hidden", !hasSummary);
  $("dashSubTabs").classList.toggle("hidden", !hasSummary);
  $("dlSummaryBtn").classList.toggle("hidden", !hasSummary);
  $("dlPlayersCsvBtn").classList.toggle("hidden", !hasSummary);

  if (hasSummary) {
    $("dlSummaryBtn").href = `/api/jobs/${job.id}/download/match_summary.json`;
    $("dlPlayersCsvBtn").href = `/api/jobs/${job.id}/download/player_stats.csv`;

    const t0 = summary.teams["0"];
    const t1 = summary.teams["1"];
    $("kpiPossession").textContent = `${t0.name} ${t0.possession_pct}% — ${t1.possession_pct}% ${t1.name}`;
    $("possBarA").style.width = `${t0.possession_pct}%`;
    $("possBarA").style.background = t0.color || "var(--club-primary)";
    $("possBarB").style.width = `${t1.possession_pct}%`;
    $("possBarB").style.background = t1.color || "var(--red)";

    $("kpiDistance").textContent = `${Math.round(t0.total_running_distance_m)} m vs ${Math.round(t1.total_running_distance_m)} m`;
    $("kpiPasses").textContent = `${t0.successful_passes}/${t0.total_passes} (${t0.pass_accuracy_pct}%) | ${t1.successful_passes}/${t1.total_passes} (${t1.pass_accuracy_pct}%)`;
    $("kpiEvents").textContent = `${summary.events.shots} Shots • ${summary.events.crosses} Crosses`;

    renderChartsGallery(job.id, summary);
    renderPlayersTable(job, summary);
    renderVideoAndMarkers(job);
  }
}

function renderChartsGallery(jobId, summary) {
  const grid = $("chartsGrid");
  grid.innerHTML = "";
  const entries = Object.entries(summary.charts || {});
  if (!entries.length) {
    grid.innerHTML = `<div class="card empty-hint">No charts were generated for this match.</div>`;
    return;
  }
  entries.forEach(([key, relPath]) => {
    const url = `/api/jobs/${jobId}/asset/${relPath}`;
    const title = CHART_TITLES[key] || key.replace(/_/g, " ");
    const card = document.createElement("div");
    card.className = "chart-card";
    card.innerHTML = `
      <div class="chart-card-head">
        <span>${title}</span>
        <a href="${url}" download="${key}.png" class="btn btn-secondary btn-sm">PNG</a>
      </div>
      <img src="${url}" alt="${title}" loading="lazy" />
    `;
    card.querySelector("img").onclick = () => openLightbox(title, url, `${key}.png`);
    grid.appendChild(card);
  });
}

function renderPlayersTable(job, summary) {
  const tbody = $("playersTableBody");
  const filterTeam = $("playerTeamFilter").value;
  const sortBy = $("playerSortSelect").value;

  const allSquadPlayers = [];
  (state.clubProfile?.teams || []).forEach((t) => {
    (t.players || []).forEach((p) => {
      allSquadPlayers.push({ teamName: t.name, ...p });
    });
  });

  let rows = [...(summary.players || [])];
  if (filterTeam !== "all") {
    rows = rows.filter((r) => String(r.team_id) === filterTeam);
  }
  rows.sort((a, b) => (Number(b[sortBy]) || 0) - (Number(a[sortBy]) || 0));

  tbody.innerHTML = "";
  rows.forEach((p) => {
    const teamMeta = summary.teams[String(p.team_id)] || { name: `Team ${p.team_id}`, color: "#94a3b8" };
    const tr = document.createElement("tr");

    const select = document.createElement("select");
    select.innerHTML = `<option value="">-- Unassigned (Tracker #${p.player_id}) --</option>`;
    allSquadPlayers.forEach((sp) => {
      const opt = document.createElement("option");
      opt.value = JSON.stringify({ name: sp.name, number: sp.number, position: sp.position });
      opt.textContent = `#${sp.number} ${sp.name} (${sp.position}) — ${sp.teamName}`;
      if (p.display_name && p.display_name === sp.name) opt.selected = true;
      select.appendChild(opt);
    });

    select.onchange = async () => {
      const val = select.value ? JSON.parse(select.value) : { name: "", number: null, position: null };
      const resp = await api(`/api/jobs/${job.id}/player-mapping`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          team_id: p.team_id,
          tracker_id: p.player_id,
          name: val.name,
          number: val.number,
          position: val.position,
        }),
      });
      state.activeJob = resp.job;
      state.activeSummary = resp.summary;
      showToast(val.name ? `Mapped Tracker #${p.player_id} → ${val.name}` : `Cleared mapping for #${p.player_id}`);
    };

    const speedTxt =
      p.avg_speed_kmh != null ? `${p.avg_speed_kmh} / ${p.max_speed_kmh ?? "—"}` : "—";

    tr.innerHTML = `
      <td><span class="team-dot" style="background:${teamMeta.color}"></span>${teamMeta.name}</td>
      <td><strong>#${p.player_id}</strong></td>
      <td class="map-cell"></td>
      <td><strong>${p.running_distance_m} m</strong></td>
      <td>${speedTxt}</td>
      <td>${p.successful_pass_count} / ${p.pass_count}</td>
      <td>${p.pass_accuracy_pct}%</td>
      <td>+${p.ball_gain} / -${p.ball_loss} (${p.gain_loss_diff >= 0 ? "+" : ""}${p.gain_loss_diff})</td>
    `;
    tr.querySelector(".map-cell").appendChild(select);
    tbody.appendChild(tr);
  });
}

function renderVideoAndMarkers(job) {
  const player = $("matchVideoPlayer");
  const notice = $("noVideoNotice");
  if (job.has_video) {
    notice.classList.add("hidden");
    player.classList.remove("hidden");
    const desiredSrc = `/api/jobs/${job.id}/video`;
    if (!player.src.endsWith(desiredSrc)) {
      player.src = desiredSrc;
    }
  } else {
    notice.classList.remove("hidden");
    player.classList.add("hidden");
    player.removeAttribute("src");
  }

  const list = $("markersList");
  const markers = job.markers || [];
  list.innerHTML = "";
  if (!markers.length) {
    list.innerHTML = `<div class="empty-hint">No tactical markers yet.</div>`;
    return;
  }
  markers.forEach((m) => {
    const mins = Math.floor(m.time_sec / 60);
    const secs = String(Math.floor(m.time_sec % 60)).padStart(2, "0");
    const div = document.createElement("div");
    div.className = "marker-item";
    div.innerHTML = `
      <div>
        <span class="marker-time">${mins}:${secs}</span> — <strong>${m.label}</strong>
        ${m.note ? `<div class="hint-text">${m.note}</div>` : ""}
      </div>
      <button type="button" class="btn btn-danger btn-sm">✕</button>
    `;
    div.querySelector(".marker-time").onclick = () => {
      if (job.has_video) {
        player.currentTime = m.time_sec;
        player.play().catch(() => {});
      }
    };
    div.querySelector("button").onclick = async () => {
      const resp = await api(`/api/jobs/${job.id}/markers/${m.id}`, { method: "DELETE" });
      state.activeJob = resp.job;
      renderVideoAndMarkers(state.activeJob);
    };
    list.appendChild(div);
  });
}

function openLightbox(title, url, filename) {
  $("lightboxTitle").textContent = title;
  $("lightboxImg").src = url;
  $("lightboxDownload").href = url;
  $("lightboxDownload").download = filename;
  $("lightbox").classList.remove("hidden");
}

// =========================================================================
// Event Wiring
// =========================================================================
function bindEvents() {
  $("langEnBtn").onclick = () => applyLanguage("en");
  $("langTrBtn").onclick = () => applyLanguage("tr");

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.onclick = () => {
      switchView(btn.dataset.view);
      if (btn.dataset.view === "models") loadModelStatus();
    };
  });

  // Input mode tabs (Video vs CSV)
  document.querySelectorAll("[data-input-tab]").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll("[data-input-tab]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      $("videoForm").classList.toggle("hidden", btn.dataset.inputTab !== "video");
      $("csvForm").classList.toggle("hidden", btn.dataset.inputTab !== "csv");
    };
  });

  // Dashboard sub-tabs
  document.querySelectorAll("[data-dash-tab]").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll("[data-dash-tab]").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".dash-pane").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      $(`pane-${btn.dataset.dashTab}`).classList.add("active");
    };
  });

  // Dropzones
  setupDropzone("videoDropzone", "videoFileInput", "videoFileLabel");
  setupDropzone("csvDropzone", "csvFileInput", "csvFileLabel");

  // 1-Click Sample Demo
  const runDemo = async () => {
    try {
      const teams = state.clubProfile?.teams || [];
      const t0 = teams[0] || { name: "My Club", color: "#528dff" };
      const t1 = teams[1] || { name: "Opponent FC", color: "#ed8996" };
      const resp = await api("/api/jobs/demo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: `${t0.name} vs ${t1.name} (Sample Demo)`,
          team_0_name: t0.name,
          team_1_name: t1.name,
          team_0_color: t0.color || "#528dff",
          team_1_color: t1.color || "#ed8996",
          num_frames: 450,
        }),
      });
      await loadJobs();
      await selectJob(resp.job.id);
      showToast("Sample match demo started!");
    } catch (err) {
      showToast(err.message);
    }
  };
  $("quickDemoBtn").onclick = runDemo;
  $("emptyDemoBtn").onclick = runDemo;
  $("refreshJobsBtn").onclick = loadJobs;

  // Submit Video Analysis
  $("videoForm").onsubmit = async (e) => {
    e.preventDefault();
    const formData = new FormData($("videoForm"));
    if (!$("videoFileInput").files.length) formData.delete("file");
    formData.set("ball_detection", $("videoForm").querySelector('[name="ball_detection"]').checked);
    formData.set("homography", $("videoForm").querySelector('[name="homography"]').checked);
    formData.set("show_radar", $("videoForm").querySelector('[name="show_radar"]').checked);
    try {
      const resp = await api("/api/jobs/video", { method: "POST", body: formData });
      await loadJobs();
      await selectJob(resp.job.id);
      showToast("Video CV + ML analysis started!");
    } catch (err) {
      showToast(err.message);
    }
  };

  // Submit CSV Analysis
  $("csvForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!$("csvFileInput").files.length) {
      showToast("Please select a .csv tracking file first.");
      return;
    }
    const formData = new FormData($("csvForm"));
    formData.set("stabilize_ids", $("csvForm").querySelector('[name="stabilize_ids"]').checked);
    try {
      const resp = await api("/api/jobs/csv", { method: "POST", body: formData });
      await loadJobs();
      await selectJob(resp.job.id);
      showToast("CSV analysis started!");
    } catch (err) {
      showToast(err.message);
    }
  };

  // Cancel / Delete active job
  $("cancelJobBtn").onclick = async () => {
    if (!state.activeJobId) return;
    await api(`/api/jobs/${state.activeJobId}/cancel`, { method: "POST" });
    showToast("Cancellation requested.");
  };
  $("deleteJobBtn").onclick = async () => {
    if (!state.activeJobId) return;
    await api(`/api/jobs/${state.activeJobId}`, { method: "DELETE" });
    state.activeJobId = null;
    state.activeJob = null;
    state.activeSummary = null;
    await loadJobs();
    renderDashboard();
    showToast("Match deleted.");
  };

  // Player filters
  $("playerTeamFilter").onchange = () => {
    if (state.activeJob && state.activeSummary) renderPlayersTable(state.activeJob, state.activeSummary);
  };
  $("playerSortSelect").onchange = () => {
    if (state.activeJob && state.activeSummary) renderPlayersTable(state.activeJob, state.activeSummary);
  };

  // Markers
  $("markerForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.activeJobId) return;
    const t = $("matchVideoPlayer").currentTime || 0;
    const resp = await api(`/api/jobs/${state.activeJobId}/markers`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        time_sec: t,
        label: $("markerLabel").value,
        note: $("markerNote").value,
      }),
    });
    state.activeJob = resp.job;
    $("markerLabel").value = "";
    $("markerNote").value = "";
    renderVideoAndMarkers(state.activeJob);
    showToast("Marker added.");
  };

  // Tactical Q&A
  const sendQuestion = async (question) => {
    if (!state.activeJobId || !question.trim()) return;
    const log = $("chatLog");
    const uDiv = document.createElement("div");
    uDiv.className = "chat-msg user";
    uDiv.textContent = question;
    log.appendChild(uDiv);
    log.scrollTop = log.scrollHeight;

    try {
      const resp = await api(`/api/jobs/${state.activeJobId}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const bDiv = document.createElement("div");
      bDiv.className = "chat-msg bot";
      bDiv.textContent = resp.answer;
      log.appendChild(bDiv);
      log.scrollTop = log.scrollHeight;
    } catch (err) {
      showToast(err.message);
    }
  };
  $("qaForm").onsubmit = async (e) => {
    e.preventDefault();
    const q = $("qaInput").value;
    $("qaInput").value = "";
    await sendQuestion(q);
  };
  document.querySelectorAll(".chip-btn[data-prompt]").forEach((btn) => {
    btn.onclick = () => sendQuestion(btn.dataset.prompt);
  });

  // Club Studio Branding & Logo
  $("uploadLogoBtn").onclick = () => $("logoFileInput").click();
  $("logoFileInput").onchange = async () => {
    const file = $("logoFileInput").files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      state.clubProfile = await api("/api/club/logo", { method: "POST", body: fd });
      renderClubBranding();
      showToast("Club logo updated!");
    } catch (err) {
      showToast(err.message);
    }
  };
  $("removeLogoBtn").onclick = async () => {
    state.clubProfile = await api("/api/club/logo", { method: "DELETE" });
    renderClubBranding();
    showToast("Logo removed.");
  };
  $("brandingForm").onsubmit = async (e) => {
    e.preventDefault();
    state.clubProfile = await api("/api/club", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        club_name: $("clubNameInput").value,
        short_name: $("clubShortInput").value,
        primary_color: $("clubPrimaryColor").value,
        secondary_color: $("clubSecondaryColor").value,
      }),
    });
    renderClubBranding();
    showToast("Club branding saved!");
  };

  // Teams & Squad Players
  $("addTeamForm").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const resp = await api("/api/club/teams", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: $("newTeamName").value,
          color: $("newTeamColor").value,
        }),
      });
      state.clubProfile = resp.profile;
      state.selectedStudioTeamId = resp.team.id;
      $("newTeamName").value = "";
      renderTeamSelectors();
      renderClubStudio();
      showToast(`Added team: ${resp.team.name}`);
    } catch (err) {
      showToast(err.message);
    }
  };
  $("deleteSelectedTeamBtn").onclick = async () => {
    if (!state.selectedStudioTeamId) return;
    const resp = await api(`/api/club/teams/${state.selectedStudioTeamId}`, { method: "DELETE" });
    state.clubProfile = resp.profile;
    state.selectedStudioTeamId = null;
    renderTeamSelectors();
    renderClubStudio();
    showToast("Team deleted.");
  };
  $("addPlayerForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.selectedStudioTeamId) return;
    try {
      const resp = await api(`/api/club/teams/${state.selectedStudioTeamId}/players`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          number: Number($("newPlayerNum").value),
          name: $("newPlayerName").value,
          position: $("newPlayerPos").value,
        }),
      });
      state.clubProfile = resp.profile;
      $("newPlayerNum").value = "";
      $("newPlayerName").value = "";
      renderClubStudio();
      showToast(`Added player: ${resp.player.name}`);
    } catch (err) {
      showToast(err.message);
    }
  };

  // Model download
  $("downloadModelsBtn").onclick = async () => {
    try {
      await api("/api/models/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ overwrite: false }),
      });
      showToast("Model download started in background...");
      setTimeout(loadModelStatus, 1000);
    } catch (err) {
      showToast(err.message);
    }
  };

  // Lightbox close
  $("lightboxClose").onclick = () => $("lightbox").classList.add("hidden");
  $("lightbox").onclick = (e) => {
    if (e.target.id === "lightbox") $("lightbox").classList.add("hidden");
  };
}

function setupDropzone(zoneId, inputId, labelId) {
  const zone = $(zoneId);
  const input = $(inputId);
  const label = $(labelId);
  zone.onclick = () => input.click();
  input.onchange = () => {
    if (input.files.length) label.textContent = `Selected: ${input.files[0].name}`;
  };
  zone.ondragover = (e) => {
    e.preventDefault();
    zone.classList.add("dragover");
  };
  zone.ondragleave = () => zone.classList.remove("dragover");
  zone.ondrop = (e) => {
    e.preventDefault();
    zone.classList.remove("dragover");
    if (e.dataTransfer.files.length) {
      input.files = e.dataTransfer.files;
      label.textContent = `Selected: ${e.dataTransfer.files[0].name}`;
    }
  };
}

async function init() {
  applyLanguage(state.lang);
  bindEvents();
  await Promise.all([loadClubProfile(), loadJobs(), loadModelStatus()]);
}

init();
