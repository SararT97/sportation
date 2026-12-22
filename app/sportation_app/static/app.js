/* Sportation Match Analyzer Frontend v0.2 — Interactive Browser Analytics */

const I18N = {
  en: {
    nav_hub: "Club Hub",
    nav_analyze: "New Match Analysis",
    nav_dashboard: "Match Dashboard",
    nav_leagues: "Leagues & Archive",
    nav_club: "Club & Squad Studio",
    nav_models: "Models & System",
    switch_club_btn: "⇄ Switch Club",
    hub_refresh_btn: "↻ Refresh Live Data",
    hub_upload_btn: "+ Upload Match Video",
    hub_kpi_rank: "League Rank",
    hub_kpi_points: "Points & GD",
    hub_kpi_stadium: "Home Pitch Dimensions",
    hub_kpi_analyzed: "Analyzed Matchweeks",
    hub_trend_title: "Weekly Analyzed Performance Trend",
    hub_trend_sub: "Tracks measured possession % & team running distance across your locally analyzed matchweeks",
    hub_fixtures_title: "Season Fixtures & Matchweeks",
    hub_standings_title: "Live League Standings",
    hub_squad_title: "Squad Roster",
    stadium_label: "Stadium / Venue",
    saved_stadium_label: "Saved Stadium",
    city_label: "City",
    st_link_club_label: "Link to Club (Optional)",
    st_add_btn: "+ Add Stadium",
    stadiums_mgr_title: "🏟 Stadiums & Pitch Dimensions Manager",
    stadiums_mgr_sub: "Add custom stadiums or training pitches, edit dimensions for any club, or remove entries. Changes immediately calibrate CV homography & ML metrics.",
    pitch_length_label: "Pitch Length (m)",
    pitch_width_label: "Pitch Width (m)",
    pitch_dim_hint: "Real stadium pitch dimensions calibrate 2D homography, sprint speed, and running distance accuracy (editable).",
    onb_title: "Choose Your Club",
    onb_sub: "Bind Sportation to your club for automatic stadium dimensions, live league standings, matchweek fixtures, and squad rosters — or continue in Free Analyst Mode.",
    onb_club_label: "Club",
    onb_apply_theme: "Apply club kit colors to workspace theme",
    onb_continue_club: "Continue with Selected Club",
    onb_continue_free: "Continue Without Selecting a Club (Free Analyst Mode)",
    country_label: "Country",
    league_label: "League",
    season_label: "Season",
    matchweek_label: "Matchweek / Round",
    assign_league_btn: "🏷 League",
    assign_league_title: "Assign Match to Country / League / Matchweek",
    leagues_title: "Leagues & Match Archive",
    leagues_sub: "Browse analyzed matches organized by country and league, inspect club averages across fixtures, or add custom leagues and teams.",
    add_custom_btn: "+ Custom League / Team",
    league_team_avgs: "Club Performance Averages (Analyzed Matches)",
    league_matches_title: "Analyzed Matches",
    manual_player_btn: "+ Add Player Manually",
    import_web_btn: "⬇ Fetch Squad from Web",
    bulk_paste_btn: "📋 Bulk Paste",
    recent_matches: "Match Library",
    no_matches: "No analyzed matches yet.",
    quick_demo: "Run 1-Click Sample Demo",
    analyze_title: "Analyze a Match",
    analyze_sub: "Upload match footage for end-to-end CV + ML tracking, pick jersey colors directly from the video frame, or upload a tracking CSV.",
    tab_video: "Match Video (CV → ML)",
    tab_csv: "Tracking CSV (ML Fast Mode)",
    wiz_step1: "Select Match Video",
    wiz_step2: "Teams & Jersey Color Matching",
    wiz_step3: "Quality Preset & Options",
    probe_btn: "Preview Frame",
    eyedropper_hint: "Select Team A or Team B below, then click directly on a player's jersey to extract their color:",
    opt_match_colors: "Auto-match detected teams to selected jersey colors (prevents swapped teams)",
    preset_fast: "Fast",
    preset_balanced: "Balanced",
    preset_best: "Best Quality",
    start_sec_label: "Start Time (sec)",
    end_sec_label: "End Time (sec, blank = full)",
    match_title: "Match Title",
    compute_device: "Compute Device",
    team_a_label: "Team A (Home)",
    team_b_label: "Team B (Away)",
    drop_video: "Drop match video (.mp4) here or click to browse",
    drop_video_hint: "Videos stay 100% on your local machine — nothing is uploaded to external servers.",
    local_video_path: "Or enter a local disk path (ideal for 2–6 GB matches)",
    opt_ball: "Ball Tracking",
    opt_homography: "2D Pitch Homography",
    opt_radar: "2D Tactical Radar Overlay",
    opt_stride: "Custom Frame Stride (1–10)",
    custom_models_title: "Advanced Settings & Custom YOLO Models (Optional)",
    start_video_btn: "Start Video Analysis (CV + ML)",
    drop_csv: "Drop tracking CSV file here or click to browse",
    opt_stabilize: "Run Post-Hoc ID Stabilization",
    start_csv_btn: "Analyze Tracking CSV (ML)",
    no_match_selected: "No Match Selected",
    no_match_selected_sub: "Select a match from the left sidebar, upload a video/CSV, or run the 1-click sample demo.",
    delete_match: "Delete",
    swap_teams: "⇄ Swap Teams",
    flip_dir: "⇆ Flip Direction",
    reanalyze_btn: "⚙ Edit & Re-run ML",
    reanalyze_title: "Adjust Team Info or Thresholds (Re-runs ML in seconds — CV is NOT repeated)",
    print_report: "🖨 PDF Report",
    kpi_possession: "Ball Possession",
    kpi_distance: "Total Running Distance",
    kpi_passes: "Passes & Accuracy",
    kpi_events: "Shots & Crosses",
    dtab_overview: "Overview",
    dtab_replay: "2D Tactical Replay",
    dtab_players: "Players & Squad",
    dtab_charts: "Heatmaps & Charts",
    dtab_events: "Events Timeline",
    dtab_video: "Video & Notes",
    dtab_qa: "Assistant",
    ov_poss_title: "Possession Momentum Timeline",
    click_to_jump: "Click chart to jump to timestamp",
    ov_shape_title: "Team Tactical Shape Averages",
    ov_featured: "Top Performers (Click for Profile)",
    mapping_hint: "Click any row for full player profile; select 2 players to compare on a radar chart.",
    markers_title: "Tactical Video Markers",
    add_marker_btn: "+ Add Marker at Current Time",
    qa_title: "Tactical Match Assistant",
    qa_sub: "Answers strictly from measured match metrics (works offline; uses Gemini/OpenAI when keys are set in .env).",
    club_title: "Club & Squad Personalization Studio",
    club_sub: "Customize your club name, logo, kit colors, teams, and player rosters. Stored privately on your computer.",
    club_branding: "Club Branding & Logo",
    upload_logo: "Upload Club Logo",
    remove_logo: "Remove Logo",
    club_name_label: "Club Name",
    save_branding: "Save Club Branding",
    teams_roster: "Teams & Squad Rosters",
    models_title: "Models & System Diagnostics",
    models_sub: "Check GPU & TensorRT status, verify YOLO weights, download official models, or compile TensorRT FP16 engines (~3x faster).",
    download_models_btn: "Download Official Models",
    optimize_models_btn: "⚡ Optimize for NVIDIA GPU (TensorRT)",
    stop_server_btn: "⏻ Stop Server",
  },
  tr: {
    nav_hub: "Kulüp Merkezi",
    nav_analyze: "Yeni Maç Analizi",
    nav_dashboard: "Maç Paneli",
    nav_leagues: "Ligler & Arşiv",
    nav_club: "Kulüp & Kadro Stüdyosu",
    nav_models: "Modeller & Sistem",
    switch_club_btn: "⇄ Kulüp Değiştir",
    hub_refresh_btn: "↻ Canlı Verileri Yenile",
    hub_upload_btn: "+ Maç Videosu Yükle",
    hub_kpi_rank: "Lig Sırası",
    hub_kpi_points: "Puan & Averaj",
    hub_kpi_stadium: "Saha Ölçüleri",
    hub_kpi_analyzed: "Analiz Edilen Haftalar",
    hub_trend_title: "Haftalık Analiz Performans Trendi",
    hub_trend_sub: "Yerel olarak analiz edilen haftalardaki gerçek topa sahip olma % ve koşu mesafesi takibi",
    hub_fixtures_title: "Sezon Fikstürü & Haftalar",
    hub_standings_title: "Canlı Puan Durumu",
    hub_squad_title: "Takım Kadrosu",
    stadium_label: "Stadyum / Saha",
    saved_stadium_label: "Kayıtlı Stadyum",
    city_label: "Şehir",
    st_link_club_label: "Kulübe Bağla (Opsiyonel)",
    st_add_btn: "+ Stadyum Ekle",
    stadiums_mgr_title: "🏟 Stadyumlar & Saha Ölçüleri Yönetimi",
    stadiums_mgr_sub: "Özel stadyum veya antrenman sahası ekleyin, mevcut kulüplerin saha ölçülerini düzenleyin ya da silin. Değişiklikler CV homografisi ve ML metriklerine anında yansır.",
    pitch_length_label: "Saha Uzunluğu (m)",
    pitch_width_label: "Saha Genişliği (m)",
    pitch_dim_hint: "Gerçek stadyum ölçüleri 2B homografi, sprint hızı ve koşu mesafesi doğruluğunu kalibre eder (düzenlenebilir).",
    onb_title: "Kulübünüzü Seçin",
    onb_sub: "Stadyum ölçüleri, canlı puan durumu, haftalık fikstür ve kadro bilgilerinin otomatik gelmesi için kulübünüzü seçin — veya Serbest Analist Modu ile devam edin.",
    onb_club_label: "Kulüp",
    onb_apply_theme: "Kulüp renklerini arayüz temasına uygula",
    onb_continue_club: "Seçili Kulüp ile Devam Et",
    onb_continue_free: "Kulüp Seçmeden Devam Et (Serbest Mod)",
    country_label: "Ülke",
    league_label: "Lig",
    season_label: "Sezon",
    matchweek_label: "Hafta / Tur",
    assign_league_btn: "🏷 Lig Ata",
    assign_league_title: "Maçı Ülke / Lig / Hafta Bilgisine Ata",
    leagues_title: "Ligler & Maç Arşivi",
    leagues_sub: "Analiz edilmiş maçları ülke ve lige göre inceleyin, takımların maç ortalamalarını görün veya özel lig/takım ekleyin.",
    add_custom_btn: "+ Özel Lig / Takım",
    league_team_avgs: "Takım Performans Ortalamaları (Analiz Edilen Maçlar)",
    league_matches_title: "Analiz Edilen Maçlar",
    manual_player_btn: "+ Manuel Oyuncu Ekle",
    import_web_btn: "⬇ İnternetten Kadro Çek",
    bulk_paste_btn: "📋 Toplu Yapıştır",
    recent_matches: "Maç Kütüphanesi",
    no_matches: "Henüz analiz edilmiş maç yok.",
    quick_demo: "Tek Tıkla Örnek Maç Demosu",
    analyze_title: "Maç Analizi Başlat",
    analyze_sub: "Maç videosu yükleyin, video karesine tıklayarak forma rengini seçin veya takip CSV'si ile hızlı analiz yapın.",
    tab_video: "Maç Videosu (CV → ML)",
    tab_csv: "Takip CSV (Hızlı ML Modu)",
    wiz_step1: "Maç Videosu Seç",
    wiz_step2: "Takımlar & Forma Rengi Eşleme",
    wiz_step3: "Kalite Ön Ayarı & Seçenekler",
    probe_btn: "Kareyi Önizle",
    eyedropper_hint: "Aşağıdan Takım A veya B'yi seçip karedeki oyuncunun formasına tıklayın:",
    opt_match_colors: "Tespit edilen takımları seçilen forma renkleriyle otomatik eşle (ters takım hatasını önler)",
    preset_fast: "Hızlı",
    preset_balanced: "Dengeli",
    preset_best: "En Kaliteli",
    start_sec_label: "Başlangıç (sn)",
    end_sec_label: "Bitiş (sn, boş = tamamı)",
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
    opt_stride: "Özel Kare Atlama (1–10)",
    custom_models_title: "Gelişmiş Ayarlar & Özel YOLO Modelleri (Opsiyonel)",
    start_video_btn: "Video Analizini Başlat (CV + ML)",
    drop_csv: "Takip CSV dosyasını buraya sürükleyin veya seçin",
    opt_stabilize: "ID Stabilizasyonu Çalıştır",
    start_csv_btn: "Takip CSV Analiz Et (ML)",
    no_match_selected: "Maç Seçilmedi",
    no_match_selected_sub: "Sol listeden bir maç seçin, video/CSV yükleyin veya tek tıkla örnek demoyu çalıştırın.",
    delete_match: "Sil",
    swap_teams: "⇄ Takımları Değiştir",
    flip_dir: "⇆ Hücum Yönünü Çevir",
    reanalyze_btn: "⚙ Düzenle & ML Yenile",
    reanalyze_title: "Takım Adı/Rengi veya Eşikleri Değiştir (CV tekrar çalışmaz, saniyeler sürer)",
    print_report: "🖨 PDF Rapor",
    kpi_possession: "Topa Sahip Olma",
    kpi_distance: "Toplam Koşu Mesafesi",
    kpi_passes: "Paslar & İsabet",
    kpi_events: "Şutlar & Ortalar",
    dtab_overview: "Özet",
    dtab_replay: "2B Taktik Replay",
    dtab_players: "Oyuncular & Kadro",
    dtab_charts: "Isı Haritaları & Grafikler",
    dtab_events: "Olay Zaman Çizelgesi",
    dtab_video: "Video & Notlar",
    dtab_qa: "Asistan",
    ov_poss_title: "Topa Sahip Olma Zaman Çizelgesi",
    click_to_jump: "O ana atlamak için grafiğe tıklayın",
    ov_shape_title: "Takım Taktik Şekil Ortalamaları",
    ov_featured: "Öne Çıkan Oyuncular (Profil için tıkla)",
    mapping_hint: "Oyuncu profili için satıra tıklayın; radar karşılaştırması için 2 oyuncu seçin.",
    markers_title: "Taktiksel Video İşaretçileri",
    add_marker_btn: "+ Şu Anki Süreye İşaretçi Ekle",
    qa_title: "Taktiksel Maç Asistanı",
    qa_sub: "Yalnızca ölçülen gerçek maç metriklerinden yanıtlar (çevrimdışı çalışır; .env'de anahtar varsa Gemini/OpenAI kullanır).",
    club_title: "Kulüp & Kadro Kişiselleştirme Stüdyosu",
    club_sub: "Kulüp adınızı, logonuzu, forma renklerinizi, takımlarınızı ve kadronuzu tanımlayın.",
    club_branding: "Kulüp Kimliği & Logo",
    upload_logo: "Kulüp Logosu Yükle",
    remove_logo: "Logoyu Kaldır",
    club_name_label: "Kulüp Adı",
    save_branding: "Kulüp Kimliğini Kaydet",
    teams_roster: "Takımlar & Oyuncu Kadroları",
    models_title: "Modeller & Sistem Durumu",
    models_sub: "GPU & TensorRT durumunu kontrol edin, modelleri indirin veya NVIDIA kartınız için TensorRT FP16 derleyin.",
    download_models_btn: "Resmi Modelleri İndir",
    optimize_models_btn: "⚡ NVIDIA GPU için Optimize Et (TensorRT)",
    stop_server_btn: "⏻ Sunucuyu Durdur",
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
  average_positions: "Average Player Positions",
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
  catalog: { countries: [] },
  leagueTeamsCache: {}, // league_id -> teams[]
  videoKitMode: { 0: "home", 1: "home" },
  videoTitleTouched: false,
  selectedArchiveLeagueId: null,
  selectedArchiveData: null,
  selectedStudioTeamId: null,
  hubData: null,
  hubFxFilter: "all",
  hubFxSearch: "",
  stadiums: [],
  stadiumSearch: "",
  jobs: [],
  jobFilter: "all",
  jobLeagueFilter: "all",
  jobSearch: "",
  activeJobId: null,
  activeJob: null,
  activeSummary: null,
  activeReplay: null,
  activeTimeline: null,
  activeEvents: [],
  activeRosters: { 0: null, 1: null }, // live fetched/cached squads for current match
  activeDashTab: "overview",
  pollTimer: null,
  modelStatus: null,
  pickingTeam: null, // 0 or 1 for eyedropper
  compareKeys: new Set(),
  replayEngine: null,
  loadedInteractiveJobId: null,
};

const $ = (id) => document.getElementById(id);

function fmtSec(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const m = Math.floor(s / 60);
  return `${m}:${String(s % 60).padStart(2, "0")}`;
}

function fmtEta(sec) {
  if (sec == null || !Number.isFinite(sec)) return "";
  const s = Math.max(0, Math.round(sec));
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return m > 0 ? `~${m}m ${rem}s` : `~${rem}s`;
}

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

// =========================================================================
// Hash Routing (#/analyze, #/match/<id>/<tab>, #/club, #/models)
// =========================================================================
function setRouteHash(hash) {
  if (window.location.hash !== hash) {
    history.replaceState(null, "", hash);
  }
}

function switchView(viewName, updateHash = true) {
  document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
  $(`view-${viewName}`).classList.add("active");
  const btn = document.querySelector(`.nav-btn[data-view="${viewName}"]`);
  if (btn) btn.classList.add("active");
  if (updateHash) {
    if (viewName === "dashboard" && state.activeJobId) {
      setRouteHash(`#/match/${state.activeJobId}/${state.activeDashTab}`);
    } else {
      setRouteHash(`#/${viewName}`);
    }
  }
}

function switchDashTab(tabName, updateHash = true) {
  state.activeDashTab = tabName;
  document.querySelectorAll("[data-dash-tab]").forEach((b) => {
    b.classList.toggle("active", b.dataset.dashTab === tabName);
  });
  document.querySelectorAll(".dash-pane").forEach((p) => {
    p.classList.toggle("active", p.id === `pane-${tabName}`);
  });
  if (updateHash && state.activeJobId) {
    setRouteHash(`#/match/${state.activeJobId}/${tabName}`);
  }
  // Trigger chart resize / lazy renders when tab becomes visible
  setTimeout(() => {
    window.dispatchEvent(new Event("resize"));
    if (tabName === "charts" && state.activeSummary) {
      renderChartsTabInteractive();
    } else if (tabName === "overview" && state.activeSummary) {
      renderOverviewCharts();
    } else if (tabName === "replay" && state.replayEngine) {
      state.replayEngine.render();
    }
  }, 30);
}

async function applyHashRoute() {
  const h = (window.location.hash || "").replace(/^#\/?/, "");
  if (!h) {
    if (state.clubProfile?.workspace_mode === "club" && state.clubProfile?.selected_club) {
      switchView("hub", false);
      await loadClubHub(false);
    } else {
      switchView("analyze", false);
    }
    return;
  }
  if (h === "hub") {
    if (state.clubProfile?.workspace_mode === "club" && state.clubProfile?.selected_club) {
      switchView("hub", false);
      await loadClubHub(false);
    } else {
      switchView("analyze", false);
    }
    return;
  }
  if (h === "analyze") {
    switchView("analyze", false);
    return;
  }
  if (h === "club" || h === "models") {
    switchView(h, false);
    if (h === "models") loadModelStatus();
    return;
  }
  const lm = h.match(/^leagues(?:\/([^/]+))?$/);
  if (lm) {
    switchView("leagues", false);
    await loadLeaguesArchive(lm[1] || null);
    return;
  }
  const m = h.match(/^match\/([^/]+)(?:\/([^/]+))?$/);
  if (m) {
    const [, jid, tab] = m;
    if (tab && $(`pane-${tab}`)) state.activeDashTab = tab;
    await selectJob(jid, false);
    switchDashTab(state.activeDashTab, false);
  }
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

  // Club Mode vs Free Mode sidebar cues
  const isClubMode = p.workspace_mode === "club" && Boolean(p.selected_club);
  if ($("navHubBtn")) $("navHubBtn").classList.toggle("hidden", !isClubMode);
  if ($("brandSubText")) {
    if (isClubMode) {
      const sc = p.selected_club;
      $("brandSubText").textContent = `${sc.league_name || "Club Mode"} • ${sc.pitch_length_m || 105}×${sc.pitch_width_m || 68}m`;
    } else if (p.onboarding_completed) {
      $("brandSubText").textContent = state.lang === "tr" ? "Serbest Analist Modu" : "Free Analyst Mode";
    } else {
      $("brandSubText").textContent = "Powered by Sportation CV + ML";
    }
  }
}

function syncSwatches() {
  if ($("swatch0")) $("swatch0").style.background = $("videoTeam0Color").value;
  if ($("swatch1")) $("swatch1").style.background = $("videoTeam1Color").value;
}

// =========================================================================
// Country -> League -> Team Catalog & Kit Clash Logic
// =========================================================================
async function loadCatalog() {
  state.catalog = await api("/api/catalog");
  populateCountrySelects();
  populateCustomCatalogSelects();
}

function populateCountrySelects() {
  const countries = state.catalog?.countries || [];
  const pairs = [
    ["videoCountrySelect", "videoLeagueSelect", "video"],
    ["csvCountrySelect", "csvLeagueSelect", "csv"],
    ["assignCountrySelect", "assignLeagueSelect", "assign"],
  ];

  pairs.forEach(([cId, lId, mode]) => {
    const cSel = $(cId);
    if (!cSel) return;
    const prevVal = cSel.value;
    cSel.innerHTML = `<option value="">-- Select Country --</option>`;
    countries.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = `${c.name} (${c.code})`;
      cSel.appendChild(opt);
    });
    if (prevVal && countries.some((c) => c.id === prevVal)) {
      cSel.value = prevVal;
    } else if (mode === "video" && countries.some((c) => c.id === "eng")) {
      cSel.value = "eng";
    } else if (mode === "csv" && countries.some((c) => c.id === "eng")) {
      cSel.value = "eng";
    }
    populateLeaguesForCountry(cId, lId, mode);
  });
}

async function populateLeaguesForCountry(countrySelId, leagueSelId, mode, desiredLeagueId = null) {
  const cid = $(countrySelId).value;
  const lSel = $(leagueSelId);
  const country = (state.catalog?.countries || []).find((c) => c.id === cid);
  const leagues = country?.leagues || [];

  lSel.innerHTML = `<option value="">-- Select League --</option>`;
  leagues.forEach((lg) => {
    const opt = document.createElement("option");
    opt.value = lg.id;
    opt.textContent = `${lg.name} (${lg.team_count})`;
    lSel.appendChild(opt);
  });

  if (desiredLeagueId && leagues.some((lg) => lg.id === desiredLeagueId)) {
    lSel.value = desiredLeagueId;
  } else if (leagues.length && mode !== "assign") {
    lSel.value = leagues[0].id;
  }

  if (mode === "video" || mode === "csv") {
    await onLeagueSelected(mode, lSel.value);
  }
}

async function fetchLeagueTeams(leagueId) {
  if (!leagueId) return [];
  if (!state.leagueTeamsCache[leagueId]) {
    const data = await api(`/api/catalog/leagues/${leagueId}/teams`);
    state.leagueTeamsCache[leagueId] = data.teams || [];
  }
  return state.leagueTeamsCache[leagueId];
}

async function onLeagueSelected(mode, leagueId) {
  const teams = leagueId ? await fetchLeagueTeams(leagueId) : [];
  const prefix = mode === "video" ? "video" : "csv";
  const s0 = $(`${prefix}Team0Select`);
  const s1 = $(`${prefix}Team1Select`);

  [s0, s1].forEach((sel, idx) => {
    sel.innerHTML = `<option value="">-- Custom / Manual --</option>`;
    teams.forEach((t) => {
      const opt = document.createElement("option");
      opt.value = t.id;
      opt.textContent = `${t.name} (${t.short_name})`;
      sel.appendChild(opt);
    });
    if (teams.length >= 2) {
      sel.value = teams[idx].id;
    } else if (teams.length === 1 && idx === 0) {
      sel.value = teams[0].id;
    }
  });

  if (mode === "video") {
    state.videoKitMode = { 0: "home", 1: "home" };
    applyTeamSelection("video", 0, teams);
    applyTeamSelection("video", 1, teams);
    await checkVideoKitClash(teams);
    autoFillMatchTitle("video");
  } else {
    applyTeamSelection("csv", 0, teams);
    applyTeamSelection("csv", 1, teams);
    autoFillMatchTitle("csv");
  }
}

function applyTeamSelection(mode, slotIdx, teamsList) {
  const prefix = mode === "video" ? "video" : "csv";
  const sel = $(`${prefix}Team${slotIdx}Select`);
  const chosen = (teamsList || []).find((t) => t.id === sel.value);
  const idEl = $(`${prefix}Team${slotIdx}Id`);
  const nameEl = $(`${prefix}Team${slotIdx}Name`);
  const colEl = $(`${prefix}Team${slotIdx}Color`);

  if (!chosen) {
    if (idEl) idEl.value = "";
    return;
  }
  if (idEl) idEl.value = chosen.id;
  nameEl.value = chosen.name;
  const kit = mode === "video" ? state.videoKitMode[slotIdx] : "home";
  colEl.value = (kit === "away" ? chosen.away_color : chosen.home_color) || "#528dff";

  if (mode === "video") {
    $(`videoKit${slotIdx}Home`).classList.toggle("active", kit === "home");
    $(`videoKit${slotIdx}Away`).classList.toggle("active", kit === "away");
    syncSwatches();
  }

  // Auto-fill stadium name & verified pitch dimensions whenever Home Team (Team A) changes
  if (slotIdx === 0) {
    const stEl = $(`${prefix}StadiumName`);
    const lenEl = $(`${prefix}PitchLength`);
    const widEl = $(`${prefix}PitchWidth`);
    if (stEl) stEl.value = chosen.stadium || "";
    if (lenEl) lenEl.value = chosen.pitch_length_m || 105;
    if (widEl) widEl.value = chosen.pitch_width_m || 68;
  }
}

async function checkVideoKitClash(teamsList) {
  const notice = $("videoKitClashNotice");
  if (!notice) return;
  const colA = $("videoTeam0Color").value;
  const colB = $("videoTeam1Color").value;
  try {
    const res = await api(
      `/api/catalog/kit-clash?color_a=${encodeURIComponent(colA)}&color_b=${encodeURIComponent(colB)}`
    );
    if (res.clash && state.videoKitMode[1] === "home") {
      const awayTeam = (teamsList || []).find((t) => t.id === $("videoTeam1Select").value);
      if (awayTeam && awayTeam.away_color) {
        state.videoKitMode[1] = "away";
        applyTeamSelection("video", 1, teamsList);
        notice.textContent =
          state.lang === "tr"
            ? `Forma rengi çakışması algılandı — ${awayTeam.name} için otomatik Deplasman Forması (${awayTeam.away_color}) seçildi.`
            : `Kit color clash detected — automatically switched ${awayTeam.name} to Away Kit (${awayTeam.away_color}).`;
        notice.classList.remove("hidden");
        return;
      }
    }
    notice.classList.add("hidden");
  } catch {
    notice.classList.add("hidden");
  }
}

function autoFillMatchTitle(mode) {
  const prefix = mode === "video" ? "video" : "csv";
  if (mode === "video" && state.videoTitleTouched) return;
  const t0 = $(`${prefix}Team0Name`).value.trim();
  const t1 = $(`${prefix}Team1Name`).value.trim();
  const wk = $(`${prefix}Matchweek`)?.value.trim();
  if (t0 && t1) {
    const titleEl = $(`${prefix}Title`);
    if (titleEl) titleEl.value = wk ? `${t0} vs ${t1} — ${wk}` : `${t0} vs ${t1}`;
  }
}

function populateCustomCatalogSelects() {
  const countries = state.catalog?.countries || [];
  const cSel = $("customLeagueCountry");
  const lSel = $("customTeamLeague");
  if (!cSel || !lSel) return;
  cSel.innerHTML = "";
  lSel.innerHTML = "";
  countries.forEach((c) => {
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = c.name;
    cSel.appendChild(opt);
    (c.leagues || []).forEach((lg) => {
      const lOpt = document.createElement("option");
      lOpt.value = lg.id;
      lOpt.textContent = `${c.name} — ${lg.name}`;
      lSel.appendChild(lOpt);
    });
  });
  cSel.value = "custom";
}

function renderTeamSelectors() {
  // Invalidate custom-club cache when Club Studio teams change
  delete state.leagueTeamsCache["custom-club"];
  if ($("videoLeagueSelect")?.value === "custom-club") onLeagueSelected("video", "custom-club");
  syncSwatches();
}

// =========================================================================
// Stadiums & Pitch Dimensions Manager (Add / Edit / Delete)
// =========================================================================
async function loadStadiums() {
  try {
    const data = await api("/api/stadiums");
    state.stadiums = data.stadiums || [];
    populateStadiumPickers();
    renderStadiumsManager();
  } catch (err) {
    console.error(err);
  }
}

function populateStadiumPickers() {
  const list = state.stadiums || [];
  ["videoStadiumSelect", "csvStadiumSelect"].forEach((id) => {
    const sel = $(id);
    if (!sel) return;
    sel.innerHTML = `<option value="">-- ${state.lang === "tr" ? "Kayıtlı Stadyum Seç" : "Pick Saved Stadium"} (${list.length}) --</option>`;
    list.forEach((st) => {
      const opt = document.createElement("option");
      opt.value = st.id;
      const clubTag = st.team_name ? ` — ${st.team_name}` : st.city ? ` — ${st.city}` : "";
      opt.textContent = `${st.stadium} (${st.pitch_length_m}×${st.pitch_width_m}m)${clubTag}`;
      sel.appendChild(opt);
    });
  });

  // Populate club ID datalist from known stadiums for convenient linking
  const dl = $("stClubsDatalist");
  if (dl) {
    dl.innerHTML = "";
    const seen = new Set();
    list.forEach((st) => {
      if (st.team_id && !seen.has(st.team_id)) {
        seen.add(st.team_id);
        const opt = document.createElement("option");
        opt.value = st.team_id;
        opt.label = st.team_name ? `${st.team_name} (${st.league_name || ""})` : st.team_id;
        dl.appendChild(opt);
      }
    });
  }
}

function resetStadiumForm() {
  $("stEditId").value = "";
  $("stNameInput").value = "";
  $("stCityInput").value = "";
  $("stLengthInput").value = "105";
  $("stWidthInput").value = "68";
  $("stTeamIdInput").value = "";
  $("stSaveBtn").textContent = state.lang === "tr" ? "+ Stadyum Ekle" : "+ Add Stadium";
  $("stCancelEditBtn").classList.add("hidden");
  $("stEditModeHint").textContent = "";
}

function renderStadiumsManager() {
  const tbody = $("stadiumsTableBody");
  if (!tbody) return;
  const q = (state.stadiumSearch || "").trim().toLowerCase();
  const rows = (state.stadiums || []).filter((st) => {
    if (!q) return true;
    return `${st.stadium} ${st.city || ""} ${st.team_name || ""} ${st.league_name || ""} ${st.source || ""}`
      .toLowerCase()
      .includes(q);
  });

  tbody.innerHTML = "";
  if (!rows.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty-hint">No matching stadiums found.</td></tr>`;
    return;
  }

  rows.forEach((st) => {
    const tr = document.createElement("tr");
    const clubTxt = st.team_name
      ? `${st.team_name}${st.league_name ? ` <span class="hint-text">(${st.league_name})</span>` : ""}`
      : `<span class="hint-text">—</span>`;
    const badgeCls = st.is_custom || st.is_override ? "status-badge" : "meta-chip";
    const delLabel = st.is_override ? (state.lang === "tr" ? "↺ Sıfırla" : "↺ Reset") : (state.lang === "tr" ? "Sil" : "Delete");
    tr.innerHTML = `
      <td><strong>${st.stadium}</strong></td>
      <td>${st.city || "—"}</td>
      <td>${clubTxt}</td>
      <td><code>${st.pitch_length_m}m × ${st.pitch_width_m}m</code></td>
      <td><span class="${badgeCls}">${st.source || "Built-in"}</span></td>
      <td style="text-align:right;white-space:nowrap">
        <button type="button" class="btn btn-secondary btn-sm st-edit-btn">✎</button>
        <button type="button" class="btn btn-danger btn-sm st-del-btn">${delLabel}</button>
      </td>
    `;
    tr.querySelector(".st-edit-btn").onclick = () => {
      $("stEditId").value = st.id;
      $("stNameInput").value = st.stadium || "";
      $("stCityInput").value = st.city || "";
      $("stLengthInput").value = st.pitch_length_m || 105;
      $("stWidthInput").value = st.pitch_width_m || 68;
      $("stTeamIdInput").value = st.team_id || "";
      $("stSaveBtn").textContent = state.lang === "tr" ? "Değişiklikleri Kaydet" : "Save Stadium Changes";
      $("stCancelEditBtn").classList.remove("hidden");
      $("stEditModeHint").textContent = `Editing: ${st.stadium}`;
      $("stNameInput").focus();
    };
    tr.querySelector(".st-del-btn").onclick = async () => {
      const msg = st.is_override
        ? `Reset "${st.stadium}" back to official default dimensions?`
        : `Delete stadium "${st.stadium}"?`;
      if (!confirm(msg)) return;
      try {
        const resp = await api(`/api/stadiums/${encodeURIComponent(st.id)}`, { method: "DELETE" });
        state.stadiums = resp.stadiums || [];
        state.leagueTeamsCache = {};
        populateStadiumPickers();
        renderStadiumsManager();
        showToast(resp.action === "reverted" ? `Reverted ${st.stadium} to default.` : `Deleted ${st.stadium}.`);
      } catch (err) {
        showToast(err.message);
      }
    };
    tbody.appendChild(tr);
  });
}

// =========================================================================
// First-Run / Switch Club Onboarding Modal & Club Hub (#/hub)
// =========================================================================
async function openOnboardingModal() {
  const modal = $("clubOnboardingModal");
  if (!modal) return;
  const completed = Boolean(state.clubProfile?.onboarding_completed);
  $("closeOnboardingBtn").classList.toggle("hidden", !completed);

  const countries = (state.catalog?.countries || []).filter((c) => c.id !== "custom");
  const cSel = $("onbCountrySelect");
  cSel.innerHTML = "";
  countries.forEach((c) => {
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = `${c.name} (${c.code})`;
    cSel.appendChild(opt);
  });

  const sc = state.clubProfile?.selected_club;
  if (sc?.country_id && countries.some((c) => c.id === sc.country_id)) {
    cSel.value = sc.country_id;
  } else if (countries.some((c) => c.id === "tur")) {
    cSel.value = "tur";
  } else if (countries.length) {
    cSel.value = countries[0].id;
  }

  await populateOnboardingLeagues(sc?.league_id || null, sc?.team_id || null);
  modal.classList.remove("hidden");
}

async function populateOnboardingLeagues(desiredLeagueId = null, desiredTeamId = null) {
  const cid = $("onbCountrySelect").value;
  const country = (state.catalog?.countries || []).find((c) => c.id === cid);
  const leagues = country?.leagues || [];
  const lSel = $("onbLeagueSelect");
  lSel.innerHTML = "";
  leagues.forEach((lg) => {
    const opt = document.createElement("option");
    opt.value = lg.id;
    opt.textContent = `${lg.name} (${lg.team_count})`;
    lSel.appendChild(opt);
  });
  if (desiredLeagueId && leagues.some((lg) => lg.id === desiredLeagueId)) {
    lSel.value = desiredLeagueId;
  } else if (leagues.length) {
    lSel.value = leagues[0].id;
  }
  await populateOnboardingTeams(desiredTeamId);
}

async function populateOnboardingTeams(desiredTeamId = null) {
  const lid = $("onbLeagueSelect").value;
  const teams = lid ? await fetchLeagueTeams(lid) : [];
  const tSel = $("onbTeamSelect");
  tSel.innerHTML = "";
  teams.forEach((t) => {
    const opt = document.createElement("option");
    opt.value = t.id;
    opt.textContent = `${t.name} (${t.short_name})`;
    tSel.appendChild(opt);
  });
  if (desiredTeamId && teams.some((t) => t.id === desiredTeamId)) {
    tSel.value = desiredTeamId;
  } else if (teams.length) {
    tSel.value = teams[0].id;
  }
  updateOnboardingPreview(teams);
}

function updateOnboardingPreview(teamsList) {
  const tid = $("onbTeamSelect").value;
  const tm = (teamsList || []).find((t) => t.id === tid);
  const cid = $("onbCountrySelect").value;
  const lid = $("onbLeagueSelect").value;
  const country = (state.catalog?.countries || []).find((c) => c.id === cid);
  const league = (country?.leagues || []).find((l) => l.id === lid);
  if (!tm) {
    $("onbPreviewName").textContent = "Select a club";
    $("onbPreviewMeta").textContent = "";
    $("onbPreviewPitch").textContent = "";
    return;
  }
  $("onbClubSwatch").style.background = `linear-gradient(135deg, ${tm.home_color || "#528dff"} 55%, ${tm.away_color || "#51d9c1"} 55%)`;
  $("onbPreviewName").textContent = tm.name;
  $("onbPreviewMeta").textContent = `${league?.name || ""} • ${country?.name || ""}`;
  $("onbPreviewPitch").textContent = `🏟 ${tm.stadium || "Standard Pitch"} • ${tm.pitch_length_m || 105}m × ${tm.pitch_width_m || 68}m`;
}

async function loadClubHub(refresh = false) {
  if (state.clubProfile?.workspace_mode !== "club" || !state.clubProfile?.selected_club) {
    switchView("analyze");
    return;
  }
  if (refresh) {
    showToast(state.lang === "tr" ? "Canlı puan durumu ve fikstür güncelleniyor..." : "Refreshing live standings & fixtures...");
  }
  try {
    const data = await api(`/api/hub?refresh=${refresh ? "true" : "false"}`);
    if (data.mode !== "club") {
      switchView("analyze");
      return;
    }
    state.hubData = data;
    renderClubHub();
    if (refresh) showToast(state.lang === "tr" ? "Kulüp verileri güncellendi!" : "Live club data refreshed!");
  } catch (err) {
    showToast(err.message);
  }
}

function renderClubHub() {
  const data = state.hubData;
  if (!data || !data.selected_club) return;
  const sc = data.selected_club;
  const stRow = data.club_standing;
  const fixtures = data.fixtures || [];
  const trend = data.weekly_trend || [];
  const rosterPlayers = data.roster?.players || [];

  $("hubClubName").textContent = sc.team_name;
  $("hubLeagueBadge").textContent = `${sc.country_name ? `${sc.country_name} • ` : ""}${sc.league_name || ""}`;
  $("hubStadiumBadge").textContent = `🏟 ${sc.stadium || "Home Pitch"} • ${sc.pitch_length_m || 105}m × ${sc.pitch_width_m || 68}m`;

  const wkBadge = $("hubWeekBadge");
  if (data.current_week) {
    wkBadge.textContent = `Week ${data.current_week}`;
    wkBadge.classList.remove("hidden");
  } else {
    wkBadge.classList.add("hidden");
  }

  if (data.next_fixture) {
    const nf = data.next_fixture;
    $("hubNextMatchLine").textContent =
      state.lang === "tr"
        ? `Sıradaki Maç (${nf.matchweek}): ${nf.home_team} vs ${nf.away_team} • ${nf.date} • ${nf.stadium || ""} (${nf.pitch_length_m}×${nf.pitch_width_m}m)`
        : `Next Fixture (${nf.matchweek}): ${nf.home_team} vs ${nf.away_team} • ${nf.date} • ${nf.stadium || ""} (${nf.pitch_length_m}×${nf.pitch_width_m}m)`;
  } else if (data.last_played) {
    const lp = data.last_played;
    $("hubNextMatchLine").textContent = `Last Match (${lp.matchweek}): ${lp.home_team} ${lp.home_score ?? ""}-${lp.away_score ?? ""} ${lp.away_team} (${lp.date})`;
  } else {
    $("hubNextMatchLine").textContent = `${sc.stadium || ""} • ${sc.pitch_length_m || 105}m × ${sc.pitch_width_m || 68}m`;
  }

  // Hero KPIs
  $("hubKpiRank").textContent = stRow ? `#${stRow.rank}` : "—";
  $("hubKpiRecord").textContent = stRow ? `${stRow.played}P • ${stRow.wins}W-${stRow.draws}D-${stRow.losses}L` : "Live table offline";
  $("hubKpiPoints").textContent = stRow ? `${stRow.points} pts` : "—";
  $("hubKpiGoals").textContent = stRow ? `GF ${stRow.gf} / GA ${stRow.ga} (GD ${stRow.gd})` : "—";
  $("hubKpiPitch").textContent = `${sc.pitch_length_m || 105}m × ${sc.pitch_width_m || 68}m`;
  $("hubKpiStadiumName").textContent = sc.stadium || "FIFA Standard";
  $("hubKpiAnalyzed").textContent = `${data.analyzed_count || 0} / ${fixtures.length || "—"}`;
  $("hubKpiSquadCount").textContent = `${rosterPlayers.length} squad players`;

  // Weekly Performance Trend chart
  const trendChartEl = $("hubWeeklyTrendChart");
  const trendEmptyEl = $("hubTrendEmpty");
  if (trend.length) {
    trendEmptyEl.classList.add("hidden");
    trendChartEl.classList.remove("hidden");
    setTimeout(() => {
      window.SportationCharts.renderWeeklyTrendChart(
        trendChartEl,
        trend,
        sc.home_color || "#528dff",
        (jid) => selectJob(jid)
      );
    }, 30);
  } else {
    trendEmptyEl.classList.remove("hidden");
    trendChartEl.classList.add("hidden");
  }

  // Live League Standings
  const tbody = $("hubStandingsBody");
  tbody.innerHTML = "";
  const stRows = data.standings?.rows || [];
  $("hubStandingsMeta").textContent = stRows.length
    ? data.standings.cached
      ? "ESPN • cached"
      : "ESPN • live"
    : "Unavailable offline";
  if (!stRows.length) {
    tbody.innerHTML = `<tr><td colspan="8" class="empty-hint">Live standings unavailable offline.</td></tr>`;
  } else {
    const focusLower = (sc.team_name || "").toLowerCase();
    stRows.forEach((row) => {
      const tr = document.createElement("tr");
      const rLower = (row.team_name || "").toLowerCase();
      const isMine =
        (stRow && row.espn_id && row.espn_id === stRow.espn_id) ||
        rLower === focusLower ||
        rLower.includes(focusLower) ||
        focusLower.includes(rLower);
      if (isMine) tr.className = "is-my-club";
      tr.innerHTML = `
        <td>${row.rank}</td>
        <td>${row.team_name}</td>
        <td>${row.played}</td>
        <td>${row.wins}</td>
        <td>${row.draws}</td>
        <td>${row.losses}</td>
        <td>${row.gd}</td>
        <td><strong>${row.points}</strong></td>
      `;
      tbody.appendChild(tr);
    });
  }

  // Squad Roster preview
  const sqList = $("hubSquadList");
  sqList.innerHTML = "";
  $("hubSquadMeta").textContent = rosterPlayers.length
    ? `${rosterPlayers.length} players (${data.roster.source}${data.roster.cached ? " • cached" : ""})`
    : "No online roster cached yet";
  if (!rosterPlayers.length) {
    sqList.innerHTML = `<div class="empty-hint">Squad will auto-load or can be managed in Club Studio.</div>`;
  } else {
    rosterPlayers.slice(0, 36).forEach((pl) => {
      const chip = document.createElement("span");
      chip.className = "hub-squad-chip";
      chip.innerHTML = `<strong>${pl.number != null ? `#${pl.number}` : "•"}</strong> ${pl.name} <span class="hint-text">${pl.position || ""}</span>`;
      sqList.appendChild(chip);
    });
  }

  renderHubFixtures();
}

function renderHubFixtures() {
  const list = $("hubFixturesList");
  const fixtures = state.hubData?.fixtures || [];
  if (!fixtures.length) {
    list.innerHTML = `<div class="empty-hint">No live fixtures found for this club (offline or custom league). You can still upload any match manually via New Match Analysis.</div>`;
    return;
  }

  const q = state.hubFxSearch.trim().toLowerCase();
  const filtered = fixtures.filter((fx) => {
    if (state.hubFxFilter === "played" && !fx.completed) return false;
    if (state.hubFxFilter === "upcoming" && fx.completed) return false;
    if (state.hubFxFilter === "analyzed" && !fx.analyzed_job_id) return false;
    if (q && !`${fx.matchweek} ${fx.home_team} ${fx.away_team} ${fx.stadium || ""}`.toLowerCase().includes(q)) {
      return false;
    }
    return true;
  });

  if (!filtered.length) {
    list.innerHTML = `<div class="empty-hint">No fixtures match this filter.</div>`;
    return;
  }

  list.innerHTML = "";
  filtered.forEach((fx) => {
    const row = document.createElement("div");
    const isAnalyzed = Boolean(fx.analyzed_job_id);
    row.className = `hub-fixture-row ${isAnalyzed ? "analyzed" : ""}`;
    const scoreHtml =
      fx.completed && fx.home_score != null && fx.away_score != null
        ? `<span class="hub-fx-score">${fx.home_score} - ${fx.away_score}</span>`
        : `<span class="hub-fx-score">vs</span>`;
    const statsHtml = fx.measured_stats
      ? `<div class="hub-fx-stats">✓ Analyzed • Poss ${fx.measured_stats.possession_pct ?? "—"}% • ${(
          (fx.measured_stats.distance_m || 0) / 1000
        ).toFixed(2)} km • Pass Acc ${fx.measured_stats.pass_accuracy_pct ?? "—"}%</div>`
      : isAnalyzed
      ? `<div class="hub-fx-stats">✓ Linked Job (${(fx.analyzed_status || "").toUpperCase()})</div>`
      : "";

    row.innerHTML = `
      <div class="hub-fixture-main">
        <div class="hub-fx-top">
          <span class="hub-fx-week">${fx.matchweek}</span>
          <span class="hint-text">${fx.date || ""}</span>
          <span class="hint-text">🏟 ${fx.stadium || "Standard"} (${fx.pitch_length_m}×${fx.pitch_width_m}m)</span>
        </div>
        <div class="hub-fx-teams">${fx.home_team}${scoreHtml}${fx.away_team}</div>
        ${statsHtml}
      </div>
      <div class="hub-fx-actions"></div>
    `;

    const actions = row.querySelector(".hub-fx-actions");
    if (isAnalyzed) {
      const openBtn = document.createElement("button");
      openBtn.type = "button";
      openBtn.className = "btn btn-teal btn-sm";
      openBtn.textContent = state.lang === "tr" ? "Analizi Aç →" : "Open Analysis →";
      openBtn.onclick = () => selectJob(fx.analyzed_job_id);
      actions.appendChild(openBtn);
    } else {
      const upBtn = document.createElement("button");
      upBtn.type = "button";
      upBtn.className = "btn btn-primary btn-sm";
      upBtn.textContent = state.lang === "tr" ? "📹 Video Yükle & Analiz Et" : "📹 Upload & Analyze Video";
      upBtn.onclick = () => prefillAnalyzeFromFixture(fx);
      actions.appendChild(upBtn);
    }
    list.appendChild(row);
  });
}

function _matchCatalogTeam(teamsList, targetName) {
  const norm = (s) => (s || "").toLowerCase().replace(/[^a-z0-9 ]/g, "").trim();
  const tn = norm(targetName);
  if (!tn) return null;
  let exact = teamsList.find((t) => norm(t.name) === tn);
  if (exact) return exact;
  return (
    teamsList.find((t) => {
      const cn = norm(t.name);
      return cn && (cn.includes(tn) || tn.includes(cn));
    }) || null
  );
}

async function prefillAnalyzeFromFixture(fx) {
  const sc = state.clubProfile?.selected_club;
  switchView("analyze");
  // Ensure Video tab is visible
  document.querySelectorAll("[data-input-tab]").forEach((b) => b.classList.toggle("active", b.dataset.inputTab === "video"));
  $("videoForm").classList.remove("hidden");
  $("csvForm").classList.add("hidden");

  if (sc?.country_id && sc?.league_id) {
    $("videoCountrySelect").value = sc.country_id;
    await populateLeaguesForCountry("videoCountrySelect", "videoLeagueSelect", "video", sc.league_id);
  }
  const lid = $("videoLeagueSelect").value;
  const teams = lid ? await fetchLeagueTeams(lid) : [];

  const homeMatch = _matchCatalogTeam(teams, fx.home_team);
  const awayMatch = _matchCatalogTeam(teams, fx.away_team);
  state.videoKitMode = { 0: "home", 1: "home" };

  if (homeMatch) {
    $("videoTeam0Select").value = homeMatch.id;
    applyTeamSelection("video", 0, teams);
  } else {
    $("videoTeam0Select").value = "";
    $("videoTeam0Id").value = "";
    $("videoTeam0Name").value = fx.home_team;
  }

  if (awayMatch) {
    $("videoTeam1Select").value = awayMatch.id;
    applyTeamSelection("video", 1, teams);
  } else {
    $("videoTeam1Select").value = "";
    $("videoTeam1Id").value = "";
    $("videoTeam1Name").value = fx.away_team;
  }

  await checkVideoKitClash(teams);

  $("videoMatchweek").value = fx.matchweek || "";
  $("videoFixtureId").value = fx.fixture_id || "";
  $("videoStadiumName").value = fx.stadium || "";
  $("videoPitchLength").value = fx.pitch_length_m || 105;
  $("videoPitchWidth").value = fx.pitch_width_m || 68;
  state.videoTitleTouched = false;
  $("videoTitle").value = `${fx.home_team} vs ${fx.away_team} — ${fx.matchweek}`;

  $("videoFixtureBannerText").textContent = `Linked to ${fx.matchweek}: ${fx.home_team} vs ${fx.away_team} • 🏟 ${fx.stadium || "Pitch"} (${fx.pitch_length_m}m × ${fx.pitch_width_m}m)`;
  $("videoFixtureBanner").classList.remove("hidden");
  showToast(`Pre-filled ${fx.matchweek} (${fx.pitch_length_m}×${fx.pitch_width_m}m). Drop your match video to start!`);
}

// =========================================================================
// Leagues & Archive Hub (#/leagues)
// =========================================================================
async function loadLeaguesArchive(preferredLeagueId = null) {
  const data = await api("/api/leagues/overview");
  const leagues = data.leagues || [];
  const grid = $("leagueCardsGrid");
  grid.innerHTML = "";

  if (!leagues.length) {
    grid.innerHTML = `<div class="card empty-hint">No analyzed matches yet. Select a country & league in New Match Analysis to start building your archive.</div>`;
    $("leagueDetailPanel").classList.add("hidden");
    return;
  }

  if (preferredLeagueId) state.selectedArchiveLeagueId = preferredLeagueId;
  if (!state.selectedArchiveLeagueId || !leagues.some((l) => l.league_id === state.selectedArchiveLeagueId)) {
    state.selectedArchiveLeagueId = leagues[0].league_id;
  }

  leagues.forEach((lg) => {
    const card = document.createElement("div");
    card.className = `league-card ${lg.league_id === state.selectedArchiveLeagueId ? "active" : ""}`;
    card.innerHTML = `
      <div class="league-card-top">
        <span class="meta-chip">${lg.country_name || "Archive"}</span>
        <span class="status-badge">${lg.total_matches} ${lg.total_matches === 1 ? "match" : "matches"}</span>
      </div>
      <div class="league-card-name">${lg.league_name}</div>
      <div class="hint-text" style="margin-top:4px">
        ${lg.completed_matches} completed${lg.seasons?.length ? ` • ${lg.seasons.join(", ")}` : ""}
      </div>
    `;
    card.onclick = () => {
      state.selectedArchiveLeagueId = lg.league_id;
      setRouteHash(`#/leagues/${lg.league_id}`);
      loadLeaguesArchive(lg.league_id);
    };
    grid.appendChild(card);
  });

  await loadSelectedLeagueDetail(state.selectedArchiveLeagueId);
}

async function loadSelectedLeagueDetail(leagueId) {
  const data = await api(`/api/leagues/${encodeURIComponent(leagueId)}/standings`);
  state.selectedArchiveData = data;
  $("leagueDetailPanel").classList.remove("hidden");
  $("leagueDetailTitle").textContent = data.league_name;
  $("leagueDetailSub").textContent = `${data.country_name ? `${data.country_name} • ` : ""}${data.matches.length} analyzed match(es)`;
  renderSelectedLeagueBody();
}

function renderSelectedLeagueBody() {
  const data = state.selectedArchiveData;
  if (!data) return;
  const q = ($("leagueTeamFilterInput")?.value || "").trim().toLowerCase();

  const tbody = $("leagueStandingsBody");
  tbody.innerHTML = "";
  const stats = (data.team_stats || []).filter((s) => !q || s.name.toLowerCase().includes(q));
  if (!stats.length) {
    tbody.innerHTML = `<tr><td colspan="6" class="empty-hint">No completed matches in this league yet.</td></tr>`;
  } else {
    stats.forEach((s) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td><span class="team-dot" style="background:${s.color}"></span><strong>${s.name}</strong></td>
        <td>${s.matches}</td>
        <td><strong>${s.avg_possession_pct}%</strong></td>
        <td>${Math.round(s.avg_running_distance_m)} m</td>
        <td>${s.avg_pass_accuracy_pct}%</td>
        <td>${s.successful_passes} / ${s.total_passes}</td>
      `;
      tbody.appendChild(tr);
    });
  }

  const mGrid = $("leagueMatchesGrid");
  mGrid.innerHTML = "";
  const matches = (data.matches || []).filter(
    (m) => !q || `${m.title} ${m.team_0_name} ${m.team_1_name} ${m.matchweek || ""}`.toLowerCase().includes(q)
  );
  matches.forEach((m) => {
    const card = document.createElement("div");
    card.className = "league-match-card";
    const poster = m.has_poster
      ? `<img class="league-match-poster" src="/api/jobs/${m.id}/poster.jpg" alt="" />`
      : "";
    card.innerHTML = `
      ${poster}
      <div style="min-width:0;flex:1">
        <div style="font-weight:700;font-size:13px">${m.title}</div>
        <div class="hint-text">
          <span class="team-dot" style="background:${m.team_0_color}"></span>${m.team_0_name} vs
          <span class="team-dot" style="background:${m.team_1_color}"></span>${m.team_1_name}
        </div>
        <div class="hint-text">${m.matchweek || ""}${m.season ? ` • ${m.season}` : ""} • ${m.status.toUpperCase()}</div>
      </div>
    `;
    card.onclick = () => selectJob(m.id);
    mGrid.appendChild(card);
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
    list.innerHTML = `<div class="empty-hint">No players in this squad yet. Add players above.</div>`;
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
// Video Frame Eyedropper (Step 1 -> Step 2)
// =========================================================================
function drawPickerImage(imgOrVideo, width, height, metaText) {
  const canvas = $("videoFramePickerCanvas");
  const maxW = 860;
  const scale = width > maxW ? maxW / width : 1;
  canvas.width = Math.max(1, Math.round(width * scale));
  canvas.height = Math.max(1, Math.round(height * scale));
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(imgOrVideo, 0, 0, canvas.width, canvas.height);
  $("eyedropperBox").classList.remove("hidden");
  if (metaText) {
    $("videoProbeMeta").textContent = metaText;
    $("videoProbeMeta").classList.remove("hidden");
  }
  syncSwatches();
}

function previewBrowserVideoFile(file) {
  const url = URL.createObjectURL(file);
  const v = document.createElement("video");
  v.muted = true;
  v.preload = "metadata";
  v.src = url;
  v.onloadedmetadata = () => {
    const dur = Number.isFinite(v.duration) ? v.duration : 0;
    v.currentTime = Math.min(1.5, Math.max(0, dur * 0.1));
  };
  v.onseeked = () => {
    const dur = Number.isFinite(v.duration) ? `${v.duration.toFixed(1)}s` : "";
    drawPickerImage(v, v.videoWidth || 640, v.videoHeight || 360, `Video: ${v.videoWidth}×${v.videoHeight} • ${dur}`);
    URL.revokeObjectURL(url);
  };
}

// =========================================================================
// Models & System Diagnostics (with TensorRT Optimizer)
// =========================================================================
async function loadModelStatus() {
  try {
    state.modelStatus = await api("/api/models/status");
    const ms = state.modelStatus;
    const gpu = ms.gpu || {};
    $("deviceChip").textContent = gpu.cuda_available
      ? ms.all_engines_ready
        ? "CUDA • TRT"
        : "CUDA"
      : (ms.device || "cpu").toUpperCase();

    const warn = $("videoModelWarning");
    if (!ms.cv_available) {
      warn.textContent =
        state.lang === "tr"
          ? "CV video motoru kurulu değil (LightMode)."
          : "CV video engine is not installed (LightMode).";
      warn.style.color = "var(--amber)";
    } else if (!ms.all_required_ready) {
      warn.textContent =
        state.lang === "tr"
          ? "YOLO modelleri bulunamadı — 'Modeller & Sistem' sekmesinden indirin."
          : "YOLO weights missing — download in 'Models & System'.";
      warn.style.color = "var(--amber)";
    } else {
      const trtTag = ms.all_engines_ready ? " + TensorRT FP16" : "";
      warn.textContent = `Ready on ${gpu.gpu_name || (ms.device || "cpu").toUpperCase()}${trtTag}`;
      warn.style.color = "var(--teal)";
    }

    const gpuLine = gpu.cuda_available
      ? `${gpu.gpu_name} (${gpu.vram_gb} GB VRAM) ${gpu.tensorrt_installed ? `• TensorRT ${gpu.tensorrt_version}` : ""}`
      : "CPU mode";
    $("modelsSummary").innerHTML = `
      <strong>GPU / Compute:</strong> ${gpuLine} &nbsp;|&nbsp;
      <strong>Models Folder:</strong> <code>${ms.models_dir}</code>
    `;

    // Show TensorRT optimize button when NVIDIA GPU + TensorRT + .pt weights present
    const optBtn = $("optimizeModelsBtn");
    const canOptimize = Boolean(gpu.cuda_available && gpu.tensorrt_installed && ms.all_required_ready);
    optBtn.classList.toggle("hidden", !canOptimize);
    optBtn.disabled = Boolean(ms.optimize?.running);

    const grid = $("modelsGrid");
    grid.innerHTML = "";
    (ms.models || []).forEach((m) => {
      const box = document.createElement("div");
      box.className = "model-box";
      const trtBadge = m.engine_exists ? ` <span class="meta-chip" style="color:var(--teal)">TRT FP16</span>` : "";
      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
          <strong style="text-transform:uppercase">${m.role}${trtBadge}</strong>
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
    } else {
      $("modelDownloadStatus").textContent = "";
    }

    if (ms.optimize?.running) {
      $("modelOptimizeStatus").textContent = ms.optimize.message;
      setTimeout(loadModelStatus, 2500);
    } else if (ms.optimize?.error) {
      $("modelOptimizeStatus").textContent = `Optimization error: ${ms.optimize.error}`;
    } else if (ms.optimize?.message && ms.optimize.message !== "Idle") {
      $("modelOptimizeStatus").textContent = ms.optimize.message;
    } else {
      $("modelOptimizeStatus").textContent = "";
    }
  } catch (err) {
    console.error(err);
  }
}

// =========================================================================
// Match Library Sidebar
// =========================================================================
async function loadJobs() {
  const data = await api("/api/jobs");
  state.jobs = data.jobs || [];
  renderJobsSidebar();
}

function renderJobsSidebar() {
  const list = $("jobsList");
  const lFilter = $("jobLeagueFilter");

  // Rebuild league filter dropdown from active jobs
  const leagueCounts = new Map();
  state.jobs.forEach((j) => {
    const lid = j.league_id || "uncategorized";
    const label = j.league_name
      ? `${j.country_name ? `${j.country_name} • ` : ""}${j.league_name}`
      : state.lang === "tr"
      ? "Kategorisiz"
      : "Uncategorized";
    const cur = leagueCounts.get(lid) || { label, count: 0 };
    cur.count += 1;
    leagueCounts.set(lid, cur);
  });
  if (lFilter) {
    const prev = state.jobLeagueFilter;
    lFilter.innerHTML = `<option value="all">${state.lang === "tr" ? "Tüm Ligler" : "All Leagues"} (${state.jobs.length})</option>`;
    leagueCounts.forEach((info, lid) => {
      const opt = document.createElement("option");
      opt.value = lid;
      opt.textContent = `${info.label} (${info.count})`;
      lFilter.appendChild(opt);
    });
    if (prev === "all" || leagueCounts.has(prev)) lFilter.value = prev;
    else state.jobLeagueFilter = "all";
  }

  const q = state.jobSearch.trim().toLowerCase();
  const filtered = state.jobs.filter((j) => {
    if (state.jobFilter === "completed" && j.status !== "completed") return false;
    if (state.jobFilter === "running" && !["running", "queued"].includes(j.status)) return false;
    const jLid = j.league_id || "uncategorized";
    if (state.jobLeagueFilter !== "all" && jLid !== state.jobLeagueFilter) return false;
    if (
      q &&
      !`${j.title} ${j.team_0_name} ${j.team_1_name} ${j.league_name || ""} ${j.matchweek || ""}`
        .toLowerCase()
        .includes(q)
    ) {
      return false;
    }
    return true;
  });

  if (!filtered.length) {
    list.innerHTML = `<div class="empty-hint">${(I18N[state.lang] || I18N.en).no_matches}</div>`;
    return;
  }

  // Group filtered matches by league
  const groups = new Map();
  filtered.forEach((job) => {
    const lid = job.league_id || "uncategorized";
    const label = job.league_name || (state.lang === "tr" ? "Kategorisiz" : "Uncategorized");
    if (!groups.has(lid)) groups.set(lid, { label, jobs: [] });
    groups.get(lid).jobs.push(job);
  });

  list.innerHTML = "";
  groups.forEach((grp) => {
    const det = document.createElement("details");
    det.className = "league-group";
    det.open = true;
    det.innerHTML = `<summary><span>${grp.label}</span><span>${grp.jobs.length}</span></summary>`;
    const wrap = document.createElement("div");
    wrap.className = "league-group-items";

    grp.jobs.forEach((job) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `job-item ${job.id === state.activeJobId ? "active" : ""}`;
      let statusTxt = job.status;
      if (job.status === "running") statusTxt = `${Math.round(job.progress_pct || 0)}%`;
      else if (job.status === "queued" && job.queue_position) statusTxt = `Queue #${job.queue_position}`;

      const posterHtml = job.has_poster
        ? `<img class="job-poster" src="/api/jobs/${job.id}/poster.jpg" alt="" />`
        : "";
      const metaLeft = job.matchweek ? `${job.matchweek}` : job.mode.toUpperCase();
      btn.innerHTML = `
        <div class="job-item-row">
          ${posterHtml}
          <div class="job-body">
            <div class="job-item-title">${job.title}</div>
            <div class="job-item-meta">
              <span>${metaLeft}</span>
              <span>${statusTxt}</span>
            </div>
          </div>
        </div>
      `;
      btn.onclick = () => selectJob(job.id);
      wrap.appendChild(btn);
    });

    det.appendChild(wrap);
    list.appendChild(det);
  });
}

// =========================================================================
// Active Job & Interactive Data Loading
// =========================================================================
async function selectJob(jobId, updateHash = true) {
  state.activeJobId = jobId;
  state.compareKeys.clear();
  state.loadedInteractiveJobId = null;
  clearTimeout(state.pollTimer);
  switchView("dashboard", updateHash);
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
      if (state.activeSummary && state.loadedInteractiveJobId !== state.activeJob.id) {
        await loadInteractivePayloads(state.activeJob.id);
      }
    }
  } catch (err) {
    showToast(err.message);
  }
}

async function loadInteractivePayloads(jobId) {
  state.loadedInteractiveJobId = jobId;
  const [replay, timeline, evData] = await Promise.all([
    api(`/api/jobs/${jobId}/replay`).catch(() => null),
    api(`/api/jobs/${jobId}/timeline`).catch(() => null),
    api(`/api/jobs/${jobId}/events`).catch(() => ({ events: [] })),
  ]);
  if (state.activeJobId !== jobId) return;
  state.activeReplay = replay;
  state.activeTimeline = timeline;
  state.activeEvents = evData?.events || [];

  setupReplayTab();
  renderOverviewCharts();
  renderEventsList();
  setupHeatmapFilters();
  if (state.activeDashTab === "charts") renderChartsTabInteractive();
  // Fetch both teams' live squads ONCE on load (served from 7-day local cache thereafter)
  if (state.activeJob) {
    loadMatchRosters(state.activeJob, false);
  }
}

async function fetchSingleTeamRoster(job, slotIdx, refresh = false) {
  const name = slotIdx === 0 ? job.team_0_name : job.team_1_name;
  const metaEl = $(`rosterMeta${slotIdx}`);
  if (metaEl) metaEl.textContent = refresh ? "Updating from web..." : "Loading squad...";
  try {
    const params = new URLSearchParams({ team: name, refresh: String(Boolean(refresh)) });
    if (job.league_id) params.set("league", job.league_id);
    const data = await api(`/api/rosters/fetch?${params.toString()}`);
    if (state.activeJobId !== job.id) return;
    state.activeRosters[slotIdx] = data;
    renderMatchRosterBar(job);
    if (state.activeSummary) renderPlayersTable(job, state.activeSummary);
    if (refresh) {
      showToast(
        data.players?.length
          ? `Updated ${data.team_name}: ${data.players.length} players (${data.source})`
          : `No online squad found for ${name} — you can add players manually.`
      );
    }
  } catch {
    if (metaEl) metaEl.textContent = "Offline / Manual";
  }
}

async function loadMatchRosters(job, refresh = false) {
  state.activeRosters = { 0: null, 1: null };
  renderMatchRosterBar(job);
  await Promise.all([
    fetchSingleTeamRoster(job, 0, refresh),
    fetchSingleTeamRoster(job, 1, refresh),
  ]);
}

function renderMatchRosterBar(job) {
  if (!job) return;
  [0, 1].forEach((idx) => {
    const name = idx === 0 ? job.team_0_name : job.team_1_name;
    const color = idx === 0 ? job.team_0_color : job.team_1_color;
    const r = state.activeRosters[idx];
    if ($(`rosterName${idx}`)) $(`rosterName${idx}`).textContent = name;
    if ($(`rosterDot${idx}`)) $(`rosterDot${idx}`).style.background = color || "#528dff";
    if ($(`rosterMeta${idx}`)) {
      if (!r) {
        $(`rosterMeta${idx}`).textContent = "Loading...";
      } else if (r.players?.length) {
        const src = r.cached ? `${r.source} • cached` : r.source;
        $(`rosterMeta${idx}`).textContent = `${r.players.length} players (${src})`;
      } else {
        $(`rosterMeta${idx}`).textContent = "0 found — add manually";
      }
    }
  });
  const mSel = $("manualPlayerTeam");
  if (mSel && mSel.options.length >= 2) {
    mSel.options[0].textContent = job.team_0_name || "Team A";
    mSel.options[1].textContent = job.team_1_name || "Team B";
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
  badge.textContent =
    job.status === "queued" && job.queue_position ? `QUEUED #${job.queue_position}` : job.status.toUpperCase();
  badge.className = `status-badge ${job.status}`;
  $("dashMetaLine").textContent = `${job.team_0_name} vs ${job.team_1_name} • ${new Date(job.created_at).toLocaleString()}`;

  // League badge
  const lgChip = $("dashLeagueChip");
  if (job.league_name) {
    const parts = [job.country_name, job.league_name, job.matchweek, job.season].filter(Boolean);
    lgChip.textContent = parts.join(" • ");
    lgChip.classList.remove("hidden");
  } else {
    lgChip.classList.add("hidden");
  }

  // Stadium & Pitch dimensions badge
  const pChip = $("dashPitchChip");
  if (pChip) {
    const pMeta = summary?.pitch || {};
    const stName = pMeta.stadium_name || job.stadium_name;
    const pLen = pMeta.length_m || job.pitch_length_m || 105;
    const pWid = pMeta.width_m || job.pitch_width_m || 68;
    pChip.textContent = stName ? `🏟 ${stName} • ${pLen}m × ${pWid}m` : `🏟 ${pLen}m × ${pWid}m`;
    pChip.classList.remove("hidden");
  }

  // Attack direction chip
  const dirChip = $("dashDirectionChip");
  const dirs = summary?.attack_directions;
  if (dirs) {
    const t0Name = summary.teams?.["0"]?.name || "Team A";
    dirChip.textContent = dirs.team_0_attacks_right ? `${t0Name} →` : `← ${t0Name}`;
    dirChip.classList.remove("hidden");
  } else {
    dirChip.classList.add("hidden");
  }

  // Progress & Live Preview
  const isRunning = ["queued", "running"].includes(job.status);
  $("progressCard").classList.toggle("hidden", !isRunning);
  if (isRunning) {
    $("progressStage").textContent = job.stage || "running";
    $("progressMessage").textContent = job.message || "";
    $("progressPct").textContent = `${Math.round(job.progress_pct || 0)}%`;
    $("progressFill").style.width = `${Math.min(100, job.progress_pct || 0)}%`;

    const parts = [];
    if (job.processing_fps) parts.push(`${job.processing_fps} fps`);
    if (job.frames_done && job.frames_total) parts.push(`${job.frames_done}/${job.frames_total} frames`);
    if (job.eta_seconds != null) parts.push(`ETA: ${fmtEta(job.eta_seconds)}`);
    $("progressEtaRow").textContent = parts.join("  •  ");

    // Stage stepper highlight
    const st = String(job.stage || "");
    const activeIdx = st.includes("ml") ? 3 : st.includes("encoding") ? 2 : st.includes("processing") ? 1 : 0;
    document.querySelectorAll("#stageStepper .st-pill").forEach((el, i) => {
      el.classList.toggle("done", i < activeIdx);
      el.classList.toggle("active", i === activeIdx);
    });

    const pBox = $("livePreviewBox");
    if (job.has_preview || job.has_poster) {
      pBox.classList.remove("hidden");
      $("livePreviewImg").src = `/api/jobs/${job.id}/preview.jpg?t=${Date.now()}`;
    } else {
      pBox.classList.add("hidden");
    }
  }

  $("errorCard").classList.toggle("hidden", !job.error);
  if (job.error) $("errorText").textContent = job.error;

  const hasSummary = Boolean(summary);
  ["kpiGrid", "dashSubTabs", "dlSummaryBtn", "dlPlayersCsvBtn", "swapTeamsBtn", "flipDirBtn", "reanalyzeToggleBtn", "printReportBtn"].forEach(
    (id) => $(id).classList.toggle("hidden", !hasSummary)
  );

  if (hasSummary) {
    $("dlSummaryBtn").href = `/api/jobs/${job.id}/download/match_summary.json`;
    $("dlPlayersCsvBtn").href = `/api/jobs/${job.id}/download/player_stats.csv`;
    $("printReportBtn").href = `/report/${job.id}`;

    const t0 = summary.teams["0"];
    const t1 = summary.teams["1"];
    $("reTeam0Name").value = t0.name;
    $("reTeam0Color").value = t0.color || "#528dff";
    $("reTeam1Name").value = t1.name;
    $("reTeam1Color").value = t1.color || "#ed8996";

    $("kpiPossession").textContent = `${t0.name} ${t0.possession_pct}% — ${t1.possession_pct}% ${t1.name}`;
    $("possBarA").style.width = `${t0.possession_pct}%`;
    $("possBarA").style.background = t0.color || "var(--club-primary)";
    $("possBarB").style.width = `${t1.possession_pct}%`;
    $("possBarB").style.background = t1.color || "var(--red)";
    $("kpiDistance").textContent = `${Math.round(t0.total_running_distance_m)} m vs ${Math.round(t1.total_running_distance_m)} m`;
    $("kpiPasses").textContent = `${t0.successful_passes}/${t0.total_passes} (${t0.pass_accuracy_pct}%) | ${t1.successful_passes}/${t1.total_passes} (${t1.pass_accuracy_pct}%)`;
    $("kpiEvents").textContent = `${summary.events.shots} Shots • ${summary.events.crosses} Crosses`;

    renderOverviewMeta(job, summary);
    renderChartsGallery(job.id, summary);
    renderPlayersTable(job, summary);
    renderVideoAndMarkers(job);
  }
}

// =========================================================================
// Overview Tab
// =========================================================================
function renderOverviewMeta(job, summary) {
  const t0 = summary.teams["0"];
  const t1 = summary.teams["1"];
  const s0 = t0.shape_averages || {};
  const s1 = t1.shape_averages || {};
  const fmt = (v, unit) => (v != null ? `${v}${unit}` : "—");
  $("overviewShapeGrid").innerHTML = `
    <div class="shape-stat-box"><div class="lbl">Avg Width</div><div class="vals">${fmt(s0.width_m, "m")} vs ${fmt(s1.width_m, "m")}</div></div>
    <div class="shape-stat-box"><div class="lbl">Avg Depth</div><div class="vals">${fmt(s0.depth_m, "m")} vs ${fmt(s1.depth_m, "m")}</div></div>
    <div class="shape-stat-box"><div class="lbl">Compactness (Hull)</div><div class="vals">${fmt(s0.compactness_m2, " m²")} vs ${fmt(s1.compactness_m2, " m²")}</div></div>
    <div class="shape-stat-box"><div class="lbl">Defensive Line</div><div class="vals">${fmt(s0.defensive_line_m, "m")} vs ${fmt(s1.defensive_line_m, "m")}</div></div>
  `;

  const top = [...(summary.players || [])].sort((a, b) => (b.running_distance_m || 0) - (a.running_distance_m || 0)).slice(0, 6);
  const grid = $("featuredPlayersGrid");
  grid.innerHTML = "";
  top.forEach((p) => {
    const tm = summary.teams[String(p.team_id)] || { name: `Team ${p.team_id}`, color: "#528dff" };
    const title = p.display_name ? `${p.display_name} (#${p.roster_number || p.player_id})` : `${tm.name} #${p.player_id}`;
    const avatar = p.has_thumb
      ? `<img class="player-avatar" src="/api/jobs/${job.id}/players/${p.team_id}/${p.player_id}/thumb.jpg" alt="" />`
      : `<div class="player-avatar-fallback" style="background:${tm.color}">#${p.roster_number || p.player_id}</div>`;
    const card = document.createElement("div");
    card.className = "featured-card";
    card.innerHTML = `
      ${avatar}
      <div>
        <div style="font-weight:700;font-size:13px">${title}</div>
        <div class="hint-text">${p.running_distance_m} m • ${p.sprint_count || 0} sprints</div>
        <div class="hint-text">${p.successful_pass_count}/${p.pass_count} passes (${p.pass_accuracy_pct}%)</div>
      </div>
    `;
    card.onclick = () => openPlayerDrawer(p.team_id, p.player_id);
    grid.appendChild(card);
  });
}

function renderOverviewCharts() {
  if (!state.activeTimeline || !state.activeSummary) return;
  window.SportationCharts.renderPossessionTimeline(
    $("overviewPossChart"),
    state.activeTimeline,
    state.activeSummary,
    (sec) => jumpToTimestamp(sec)
  );
}

// =========================================================================
// 2D Tactical Replay Tab
// =========================================================================
function setupReplayTab() {
  const job = state.activeJob;
  const v = $("replayVideo");
  const noV = $("replayNoVideo");
  if (job?.has_video) {
    noV.classList.add("hidden");
    v.classList.remove("hidden");
    const desired = `/api/jobs/${job.id}/video`;
    if (!v.src.endsWith(desired)) v.src = desired;
  } else {
    noV.classList.remove("hidden");
    v.classList.add("hidden");
    v.removeAttribute("src");
  }

  if (!state.replayEngine) {
    state.replayEngine = new window.SportationReplay($("tacticalReplayCanvas"), {
      onSelectPlayer: (tid, pid) => openPlayerDrawer(tid, pid),
      onTimeChange: (cur, dur) => {
        $("replayScrubber").max = Math.max(1, dur);
        $("replayScrubber").value = cur;
        $("replayTimeLabel").textContent = `${fmtSec(cur)} / ${fmtSec(dur)}`;
      },
    });
    v.addEventListener("timeupdate", () => {
      if (state.replayEngine && !v.classList.contains("hidden")) {
        state.replayEngine.syncFromVideo(v.currentTime);
      }
    });
    v.addEventListener("play", () => ($("replayPlayBtn").textContent = "❚❚ Pause"));
    v.addEventListener("pause", () => ($("replayPlayBtn").textContent = "▶ Play"));
  }

  state.replayEngine.load(state.activeReplay, state.activeSummary, state.activeEvents, v);
  const dur = state.replayEngine.duration || 0;
  $("replayScrubber").max = Math.max(1, dur);
  $("replayScrubber").value = 0;
  $("replayTimeLabel").textContent = `0:00 / ${fmtSec(dur)}`;
}

function jumpToTimestamp(sec) {
  switchDashTab("replay");
  setTimeout(() => {
    if (state.replayEngine) state.replayEngine.seek(sec);
    const v = $("replayVideo");
    if (v && !v.classList.contains("hidden") && v.src) {
      v.currentTime = sec;
    }
    const mv = $("matchVideoPlayer");
    if (mv && !mv.classList.contains("hidden") && mv.src) {
      mv.currentTime = sec;
    }
  }, 60);
}

// =========================================================================
// Interactive Heatmaps, Pass Network & Shape Charts Tab
// =========================================================================
function setupHeatmapFilters() {
  const sum = state.activeSummary;
  if (!sum) return;
  const dur = Math.max(1, Math.ceil(sum.duration_seconds || 60));
  $("hmStartRange").max = dur;
  $("hmEndRange").max = dur;
  $("hmStartRange").value = 0;
  $("hmEndRange").value = dur;
  $("hmStartVal").textContent = fmtSec(0);
  $("hmEndVal").textContent = fmtSec(dur);

  const t0 = sum.teams["0"]?.name || "Team A";
  const t1 = sum.teams["1"]?.name || "Team B";
  $("hmTeamSelect").options[0].textContent = t0;
  $("hmTeamSelect").options[1].textContent = t1;
  $("pnTeamSelect").options[0].textContent = t0;
  $("pnTeamSelect").options[1].textContent = t1;

  populateHeatmapPlayerSelect();
}

function populateHeatmapPlayerSelect() {
  const sum = state.activeSummary;
  if (!sum) return;
  const teamVal = $("hmTeamSelect").value;
  const sel = $("hmPlayerSelect");
  sel.innerHTML = `<option value="all">All Players</option>`;
  (sum.players || [])
    .filter((p) => teamVal === "all" || String(p.team_id) === teamVal)
    .forEach((p) => {
      const opt = document.createElement("option");
      opt.value = `${p.team_id}:${p.player_id}`;
      opt.textContent = p.display_name ? `#${p.roster_number || p.player_id} ${p.display_name}` : `Tracker #${p.player_id}`;
      sel.appendChild(opt);
    });
}

async function refreshInteractiveHeatmap() {
  if (!state.activeJobId || !state.activeSummary) return;
  const teamVal = $("hmTeamSelect").value;
  const plVal = $("hmPlayerSelect").value;
  const start = Number($("hmStartRange").value);
  const end = Number($("hmEndRange").value);
  $("hmStartVal").textContent = fmtSec(start);
  $("hmEndVal").textContent = fmtSec(end);

  const params = new URLSearchParams({ start: String(Math.min(start, end)), end: String(Math.max(start, end)) });
  if (plVal !== "all") {
    const [tid, pid] = plVal.split(":");
    params.set("team", tid);
    params.set("player", pid);
  } else if (teamVal !== "all") {
    params.set("team", teamVal);
  }
  const grid = await api(`/api/jobs/${state.activeJobId}/heatmap?${params.toString()}`);
  $("hmSamplesLabel").textContent = `${grid.samples} tracking samples`;
  const accent = teamVal === "1" ? state.activeSummary.teams["1"]?.color : state.activeSummary.teams["0"]?.color;
  window.SportationCharts.renderInteractiveHeatmap($("interactiveHeatmapChart"), grid, accent, state.activeSummary.pitch);
}

function renderChartsTabInteractive() {
  if (!state.activeSummary) return;
  refreshInteractiveHeatmap();
  window.SportationCharts.renderPassNetwork(
    $("passNetworkChart"),
    state.activeSummary.pass_network,
    state.activeSummary,
    Number($("pnTeamSelect").value),
    (tid, pid) => openPlayerDrawer(tid, pid)
  );
  if (state.activeTimeline) {
    window.SportationCharts.renderTeamShapeChart(
      $("teamShapeChart"),
      state.activeTimeline,
      state.activeSummary,
      $("shapeMetricSelect").value
    );
  }
}

function renderChartsGallery(jobId, summary) {
  const grid = $("chartsGrid");
  grid.innerHTML = "";
  const entries = Object.entries(summary.charts || {});
  if (!entries.length) {
    grid.innerHTML = `<div class="card empty-hint">No static PNG charts generated.</div>`;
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

// =========================================================================
// Events Timeline Tab
// =========================================================================
function renderEventsList() {
  const list = $("eventsList");
  const typeF = $("eventTypeFilter").value;
  const teamF = $("eventTeamFilter").value;
  const sum = state.activeSummary;

  const filtered = (state.activeEvents || []).filter((e) => {
    if (typeF !== "all" && e.type !== typeF) return false;
    if (teamF !== "all" && String(e.team_id) !== teamF) return false;
    return true;
  });

  $("eventsCountLabel").textContent = `${filtered.length} events • Click any row to jump`;
  list.innerHTML = "";
  if (!filtered.length) {
    list.innerHTML = `<div class="empty-hint">No matching events.</div>`;
    return;
  }
  filtered.slice(0, 300).forEach((ev) => {
    const tm = sum?.teams?.[String(ev.team_id)] || { name: `Team ${ev.team_id}`, color: "#94a3b8" };
    const desc =
      ev.type === "pass" || ev.type === "turnover"
        ? `#${ev.player_id} → #${ev.to_player_id} (${ev.distance_m ?? "—"} m)`
        : `#${ev.player_id} (${ev.speed_ms ? `${ev.speed_ms} m/s` : ""})`;
    const row = document.createElement("div");
    row.className = "event-row";
    row.innerHTML = `
      <div>
        <span class="marker-time">${fmtSec(ev.time_sec)}</span>
        <span class="event-tag ${ev.type}">${ev.type}</span>
        <span class="team-dot" style="background:${tm.color};margin-left:6px"></span>
        <strong>${tm.name}</strong> ${desc}
      </div>
      <span class="hint-text">Jump ▶</span>
    `;
    row.onclick = () => jumpToTimestamp(ev.time_sec);
    list.appendChild(row);
  });
}

// =========================================================================
// Players Table + Thumbnails + Profile Drawer + Compare Radar
// =========================================================================
function updateCompareButton() {
  const btn = $("compareSelectedBtn");
  const n = state.compareKeys.size;
  btn.classList.toggle("hidden", n !== 2);
  btn.textContent = `Compare Selected (${n})`;
}

function renderPlayersTable(job, summary) {
  const tbody = $("playersTableBody");
  const filterTeam = $("playerTeamFilter").value;
  const sortBy = $("playerSortSelect").value;
  renderMatchRosterBar(job);

  // Build map of already-assigned player names per team so analysts spot duplicates immediately
  const assignedByTeam = { 0: new Map(), 1: new Map() };
  Object.entries(job.player_mappings || {}).forEach(([k, info]) => {
    const [tidStr, pidStr] = k.split(":");
    const tid = Number(tidStr);
    if ((tid === 0 || tid === 1) && info?.name) {
      assignedByTeam[tid].set(info.name.toLowerCase(), Number(pidStr));
    }
  });

  // Club Studio squads (matched to Team 0 / Team 1 by name if present, else shown in Other Squads)
  const clubTeams = state.clubProfile?.teams || [];
  const getPrimarySquad = (teamIdx, teamName) => {
    const merged = [];
    const seen = new Set();
    const pushPlayer = (pl) => {
      const k = (pl.name || "").toLowerCase();
      if (!k || seen.has(k)) return;
      seen.add(k);
      merged.push(pl);
    };
    // 1) Club Studio team with matching name (if user customized it)
    const lowerName = (teamName || "").trim().toLowerCase();
    const matchedClub = clubTeams.find((t) => (t.name || "").trim().toLowerCase() === lowerName);
    if (matchedClub) (matchedClub.players || []).forEach(pushPlayer);
    // 2) Live web-fetched + manual match squad
    const live = state.activeRosters[teamIdx]?.players || [];
    live.forEach(pushPlayer);
    merged.sort((a, b) => (a.number ?? 999) - (b.number ?? 999) || a.name.localeCompare(b.name));
    return merged;
  };

  const otherClubPlayers = [];
  clubTeams.forEach((t) => {
    (t.players || []).forEach((p) => otherClubPlayers.push({ teamName: t.name, ...p }));
  });

  let rows = [...(summary.players || [])];
  if (filterTeam !== "all") rows = rows.filter((r) => String(r.team_id) === filterTeam);
  rows.sort((a, b) => (Number(b[sortBy]) || 0) - (Number(a[sortBy]) || 0));

  tbody.innerHTML = "";
  rows.forEach((p) => {
    const teamMeta = summary.teams[String(p.team_id)] || { name: `Team ${p.team_id}`, color: "#94a3b8" };
    const key = `${p.team_id}:${p.player_id}`;
    const tr = document.createElement("tr");

    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.checked = state.compareKeys.has(key);
    chk.onclick = (e) => {
      e.stopPropagation();
      if (chk.checked) {
        if (state.compareKeys.size >= 2) {
          chk.checked = false;
          showToast("Select at most 2 players to compare.");
          return;
        }
        state.compareKeys.add(key);
      } else {
        state.compareKeys.delete(key);
      }
      updateCompareButton();
    };

    const select = document.createElement("select");
    select.onclick = (e) => e.stopPropagation();
    select.innerHTML = `<option value="">-- Unassigned (#${p.player_id}) --</option>`;

    const primarySquad = getPrimarySquad(p.team_id, teamMeta.name);
    let matchedSelected = false;

    if (primarySquad.length) {
      const grp = document.createElement("optgroup");
      grp.label = `${teamMeta.name} (${primarySquad.length})`;
      primarySquad.forEach((sp) => {
        const opt = document.createElement("option");
        opt.value = JSON.stringify({ name: sp.name, number: sp.number ?? null, position: sp.position || "MID" });
        const assignedPid = assignedByTeam[p.team_id]?.get(sp.name.toLowerCase());
        const dupTag = assignedPid != null && assignedPid !== p.player_id ? ` ✓ (#${assignedPid})` : "";
        const numPrefix = sp.number != null ? `#${sp.number} ` : "";
        opt.textContent = `${numPrefix}${sp.name} (${sp.position || "MID"})${dupTag}`;
        if (p.display_name && p.display_name.toLowerCase() === sp.name.toLowerCase()) {
          opt.selected = true;
          matchedSelected = true;
        }
        grp.appendChild(opt);
      });
      select.appendChild(grp);
    }

    if (otherClubPlayers.length) {
      const grp2 = document.createElement("optgroup");
      grp2.label = "Club Studio Squads";
      otherClubPlayers.forEach((sp) => {
        const opt = document.createElement("option");
        opt.value = JSON.stringify({ name: sp.name, number: sp.number ?? null, position: sp.position || "MID" });
        opt.textContent = `#${sp.number} ${sp.name} (${sp.position}) — ${sp.teamName}`;
        if (!matchedSelected && p.display_name && p.display_name.toLowerCase() === sp.name.toLowerCase()) {
          opt.selected = true;
          matchedSelected = true;
        }
        grp2.appendChild(opt);
      });
      select.appendChild(grp2);
    }

    // Preserve previously mapped name even if not in current squad list
    if (p.display_name && !matchedSelected) {
      const opt = document.createElement("option");
      opt.value = JSON.stringify({
        name: p.display_name,
        number: p.roster_number ?? null,
        position: p.roster_position || "MID",
      });
      opt.textContent = `${p.roster_number ? `#${p.roster_number} ` : ""}${p.display_name} (Saved)`;
      opt.selected = true;
      select.appendChild(opt);
    }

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
      renderPlayersTable(state.activeJob, state.activeSummary);
      showToast(val.name ? `Mapped #${p.player_id} → ${val.name}` : `Cleared mapping for #${p.player_id}`);
    };

    const speedTxt = p.avg_speed_kmh != null ? `${p.avg_speed_kmh} / ${p.max_speed_kmh ?? "—"}` : "—";
    const thumbHtml = p.has_thumb
      ? `<img class="player-mini-thumb" src="/api/jobs/${job.id}/players/${p.team_id}/${p.player_id}/thumb.jpg" alt="" />`
      : `<span class="team-dot" style="background:${teamMeta.color}"></span>`;

    tr.innerHTML = `
      <td class="cmp-cell"></td>
      <td><div class="player-cell">${thumbHtml}<div><strong>#${p.player_id}</strong><div class="hint-text">${teamMeta.name}</div></div></div></td>
      <td class="map-cell"></td>
      <td><strong>${p.running_distance_m} m</strong></td>
      <td>${speedTxt}</td>
      <td>${p.sprint_count || 0} <span class="hint-text">(${Math.round((p.high_intensity_m || 0) + (p.sprint_m || 0))} m)</span></td>
      <td>${p.successful_pass_count} / ${p.pass_count}</td>
      <td>${p.pass_accuracy_pct}%</td>
      <td>+${p.ball_gain} / -${p.ball_loss}</td>
    `;
    tr.querySelector(".cmp-cell").appendChild(chk);
    tr.querySelector(".map-cell").appendChild(select);
    tr.onclick = () => openPlayerDrawer(p.team_id, p.player_id);
    tbody.appendChild(tr);
  });
  updateCompareButton();
}

async function openPlayerDrawer(teamId, playerId) {
  if (!state.activeJobId) return;
  try {
    const prof = await api(`/api/jobs/${state.activeJobId}/players/${teamId}/${playerId}`);
    const p = prof.player;
    const tm = prof.team || { name: `Team ${teamId}`, color: "#528dff" };
    $("drawerPlayerName").textContent = p.display_name
      ? `#${p.roster_number || p.player_id} ${p.display_name}`
      : `${tm.name} — Tracker #${p.player_id}`;
    $("drawerPlayerSub").textContent = `${tm.name}${p.roster_position ? ` • ${p.roster_position}` : ""}`;

    const th = $("drawerPlayerThumb");
    if (p.has_thumb) {
      th.src = `/api/jobs/${state.activeJobId}/players/${teamId}/${playerId}/thumb.jpg`;
      th.classList.remove("hidden");
    } else {
      th.classList.add("hidden");
    }

    $("drawerKpis").innerHTML = `
      <div class="drawer-kpi"><div class="k">Distance</div><div class="v">${p.running_distance_m} m</div></div>
      <div class="drawer-kpi"><div class="k">Max Speed</div><div class="v">${p.max_speed_kmh ?? "—"} km/h</div></div>
      <div class="drawer-kpi"><div class="k">Sprints</div><div class="v">${p.sprint_count || 0}</div></div>
      <div class="drawer-kpi"><div class="k">Passes</div><div class="v">${p.successful_pass_count}/${p.pass_count}</div></div>
      <div class="drawer-kpi"><div class="k">Pass Acc</div><div class="v">${p.pass_accuracy_pct}%</div></div>
      <div class="drawer-kpi"><div class="k">Gain / Loss</div><div class="v">+${p.ball_gain} / -${p.ball_loss}</div></div>
    `;

    $("playerDrawerBackdrop").classList.remove("hidden");
    setTimeout(() => {
      window.SportationCharts.renderSpeedZones($("drawerSpeedZonesChart"), p);
      window.SportationCharts.renderPerMinuteDistance($("drawerPerMinChart"), p, tm.color);
      window.SportationCharts.renderInteractiveHeatmap($("drawerHeatmapChart"), prof.heatmap, tm.color, state.activeSummary?.pitch);
    }, 30);

    const evList = $("drawerEventsList");
    evList.innerHTML = "";
    const evs = prof.events || [];
    if (!evs.length) {
      evList.innerHTML = `<div class="empty-hint">No events recorded for this player.</div>`;
    } else {
      evs.slice(0, 60).forEach((ev) => {
        const r = document.createElement("div");
        r.className = "event-row";
        r.innerHTML = `<span><span class="marker-time">${fmtSec(ev.time_sec)}</span> <span class="event-tag ${ev.type}">${ev.type}</span></span><span class="hint-text">Jump ▶</span>`;
        r.onclick = () => {
          $("playerDrawerBackdrop").classList.add("hidden");
          jumpToTimestamp(ev.time_sec);
        };
        evList.appendChild(r);
      });
    }
  } catch (err) {
    showToast(err.message);
  }
}

// =========================================================================
// Video & Markers (with visual dots + keyboard shortcuts)
// =========================================================================
function renderVideoAndMarkers(job) {
  const player = $("matchVideoPlayer");
  const notice = $("noVideoNotice");
  const dotsBar = $("markerDotsBar");
  if (job.has_video) {
    notice.classList.add("hidden");
    player.classList.remove("hidden");
    const desiredSrc = `/api/jobs/${job.id}/video`;
    if (!player.src.endsWith(desiredSrc)) player.src = desiredSrc;
  } else {
    notice.classList.remove("hidden");
    player.classList.add("hidden");
    dotsBar.classList.add("hidden");
    player.removeAttribute("src");
  }

  const list = $("markersList");
  const markers = job.markers || [];
  list.innerHTML = "";
  dotsBar.innerHTML = "";
  const dur = state.activeSummary?.duration_seconds || player.duration || 0;
  dotsBar.classList.toggle("hidden", !(job.has_video && markers.length && dur > 0));

  if (!markers.length) {
    list.innerHTML = `<div class="empty-hint">No tactical markers yet. Press M while watching to add one!</div>`;
    return;
  }
  markers.forEach((m) => {
    if (dur > 0) {
      const dot = document.createElement("div");
      dot.className = "marker-dot";
      dot.style.left = `${Math.min(100, (m.time_sec / dur) * 100)}%`;
      dot.title = `${fmtSec(m.time_sec)} — ${m.label}`;
      dot.onclick = () => {
        player.currentTime = m.time_sec;
        player.play().catch(() => {});
      };
      dotsBar.appendChild(dot);
    }

    const div = document.createElement("div");
    div.className = "marker-item";
    div.innerHTML = `
      <div>
        <span class="marker-time">${fmtSec(m.time_sec)}</span> — <strong>${m.label}</strong>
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
  window.addEventListener("hashchange", applyHashRoute);

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.onclick = () => {
      switchView(btn.dataset.view);
      if (btn.dataset.view === "hub") loadClubHub(false);
      if (btn.dataset.view === "models") loadModelStatus();
      if (btn.dataset.view === "leagues") loadLeaguesArchive();
    };
  });

  // Onboarding Modal & Club Hub controls
  $("openOnboardingBtn").onclick = openOnboardingModal;
  $("hubSwitchClubBtn").onclick = openOnboardingModal;
  $("closeOnboardingBtn").onclick = () => $("clubOnboardingModal").classList.add("hidden");
  $("onbCountrySelect").onchange = () => populateOnboardingLeagues();
  $("onbLeagueSelect").onchange = () => populateOnboardingTeams();
  $("onbTeamSelect").onchange = async () => {
    const teams = await fetchLeagueTeams($("onbLeagueSelect").value);
    updateOnboardingPreview(teams);
  };
  $("onbSelectClubBtn").onclick = async () => {
    const lid = $("onbLeagueSelect").value;
    const tid = $("onbTeamSelect").value;
    if (!lid || !tid) {
      showToast("Please select a club first.");
      return;
    }
    try {
      const resp = await api("/api/club/select-team", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          mode: "club",
          league_id: lid,
          team_id: tid,
          apply_theme: $("onbApplyThemeChk").checked,
        }),
      });
      state.clubProfile = resp.profile;
      renderClubBranding();
      $("clubOnboardingModal").classList.add("hidden");
      const sc = state.clubProfile.selected_club;
      if (sc?.country_id && sc?.league_id) {
        $("videoCountrySelect").value = sc.country_id;
        await populateLeaguesForCountry("videoCountrySelect", "videoLeagueSelect", "video", sc.league_id);
      }
      switchView("hub");
      await loadClubHub(false);
      showToast(`Welcome to ${sc.team_name} Hub!`);
    } catch (err) {
      showToast(err.message);
    }
  };
  $("onbFreeModeBtn").onclick = async () => {
    try {
      const resp = await api("/api/club/select-team", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode: "free" }),
      });
      state.clubProfile = resp.profile;
      renderClubBranding();
      $("clubOnboardingModal").classList.add("hidden");
      switchView("analyze");
      showToast("Free Multi-Team Analyst Mode active.");
    } catch (err) {
      showToast(err.message);
    }
  };

  $("refreshHubBtn").onclick = () => loadClubHub(true);
  $("hubQuickUploadBtn").onclick = async () => {
    const nf = state.hubData?.next_fixture;
    if (nf) {
      await prefillAnalyzeFromFixture(nf);
    } else {
      switchView("analyze");
    }
  };
  $("hubOpenStudioBtn").onclick = () => switchView("club");
  $("hubFixtureSearch").oninput = (e) => {
    state.hubFxSearch = e.target.value;
    renderHubFixtures();
  };
  document.querySelectorAll("[data-hub-fx-filter]").forEach((btn) => {
    btn.onclick = () => {
      state.hubFxFilter = btn.dataset.hubFxFilter;
      document.querySelectorAll("[data-hub-fx-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderHubFixtures();
    };
  });
  $("clearVideoFixtureBtn").onclick = () => {
    $("videoFixtureId").value = "";
    $("videoFixtureBanner").classList.add("hidden");
  };

  // Saved Stadium quick-pickers in New Match Analysis (Video & CSV)
  ["video", "csv"].forEach((mode) => {
    const sel = $(`${mode}StadiumSelect`);
    if (sel) {
      sel.onchange = () => {
        const st = (state.stadiums || []).find((s) => s.id === sel.value);
        if (!st) return;
        $(`${mode}StadiumName`).value = st.stadium;
        $(`${mode}PitchLength`).value = st.pitch_length_m;
        $(`${mode}PitchWidth`).value = st.pitch_width_m;
      };
    }
  });

  // Stadium Manager CRUD events (Club & Squad Studio)
  $("stadiumSearchInput").oninput = (e) => {
    state.stadiumSearch = e.target.value;
    renderStadiumsManager();
  };
  $("stCancelEditBtn").onclick = resetStadiumForm;
  $("stadiumCrudForm").onsubmit = async (e) => {
    e.preventDefault();
    const editId = $("stEditId").value.trim();
    const payload = {
      stadium: $("stNameInput").value,
      city: $("stCityInput").value || null,
      pitch_length_m: Number($("stLengthInput").value) || 105,
      pitch_width_m: Number($("stWidthInput").value) || 68,
      team_id: $("stTeamIdInput").value.trim() || null,
    };
    try {
      const resp = editId
        ? await api(`/api/stadiums/${encodeURIComponent(editId)}`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          })
        : await api("/api/stadiums", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          });
      state.stadiums = resp.stadiums || [];
      state.leagueTeamsCache = {};
      populateStadiumPickers();
      renderStadiumsManager();
      resetStadiumForm();
      showToast(editId ? `Updated ${resp.stadium.stadium}!` : `Added stadium: ${resp.stadium.stadium}!`);
    } catch (err) {
      showToast(err.message);
    }
  };

  // Country -> League -> Team cascading selectors (Video, CSV, Assign)
  $("videoCountrySelect").onchange = () => populateLeaguesForCountry("videoCountrySelect", "videoLeagueSelect", "video");
  $("videoLeagueSelect").onchange = () => onLeagueSelected("video", $("videoLeagueSelect").value);
  $("csvCountrySelect").onchange = () => populateLeaguesForCountry("csvCountrySelect", "csvLeagueSelect", "csv");
  $("csvLeagueSelect").onchange = () => onLeagueSelected("csv", $("csvLeagueSelect").value);
  $("assignCountrySelect").onchange = () => populateLeaguesForCountry("assignCountrySelect", "assignLeagueSelect", "assign");

  ["video", "csv"].forEach((mode) => {
    [0, 1].forEach((slotIdx) => {
      $(`${mode}Team${slotIdx}Select`).onchange = async () => {
        const lid = $(`${mode}LeagueSelect`).value;
        const teams = await fetchLeagueTeams(lid);
        if (mode === "video") state.videoKitMode[slotIdx] = "home";
        applyTeamSelection(mode, slotIdx, teams);
        if (mode === "video") await checkVideoKitClash(teams);
        autoFillMatchTitle(mode);
      };
    });
  });

  // Home / Away Kit switches for Video form
  [0, 1].forEach((slotIdx) => {
    $(`videoKit${slotIdx}Home`).onclick = async () => {
      state.videoKitMode[slotIdx] = "home";
      const teams = await fetchLeagueTeams($("videoLeagueSelect").value);
      applyTeamSelection("video", slotIdx, teams);
    };
    $(`videoKit${slotIdx}Away`).onclick = async () => {
      state.videoKitMode[slotIdx] = "away";
      const teams = await fetchLeagueTeams($("videoLeagueSelect").value);
      applyTeamSelection("video", slotIdx, teams);
    };
  });
  $("videoTitle").oninput = () => {
    state.videoTitleTouched = Boolean($("videoTitle").value.trim());
  };
  $("videoMatchweek").oninput = () => autoFillMatchTitle("video");
  $("csvMatchweek").oninput = () => autoFillMatchTitle("csv");

  // Sidebar league filter
  $("jobLeagueFilter").onchange = (e) => {
    state.jobLeagueFilter = e.target.value;
    renderJobsSidebar();
  };

  // Assign / Move Match League panel on Dashboard
  $("assignLeagueBtn").onclick = () => {
    if (!state.activeJob) return;
    const panel = $("leagueAssignForm");
    panel.classList.toggle("hidden");
    if (!panel.classList.contains("hidden")) {
      $("assignCountrySelect").value = state.activeJob.country_id || "eng";
      populateLeaguesForCountry("assignCountrySelect", "assignLeagueSelect", "assign", state.activeJob.league_id || null);
      $("assignSeasonInput").value = state.activeJob.season || "2025/26";
      $("assignWeekInput").value = state.activeJob.matchweek || "";
    }
  };
  $("closeLeagueAssignBtn").onclick = () => $("leagueAssignForm").classList.add("hidden");
  $("leagueAssignForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.activeJobId) return;
    const lid = $("assignLeagueSelect").value;
    const resp = await api(`/api/jobs/${state.activeJobId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        country_id: $("assignCountrySelect").value || null,
        league_id: lid || null,
        clear_league: !lid,
        season: $("assignSeasonInput").value,
        matchweek: $("assignWeekInput").value,
      }),
    });
    state.activeJob = resp.job;
    $("leagueAssignForm").classList.add("hidden");
    renderDashboard();
    await loadJobs();
    showToast("League assignment saved!");
  };

  // Leagues & Archive view controls + Custom League/Team forms
  $("toggleCustomCatalogBtn").onclick = () => $("customCatalogPanel").classList.toggle("hidden");
  $("leagueTeamFilterInput").oninput = renderSelectedLeagueBody;
  $("newMatchInLeagueBtn").onclick = async () => {
    const lid = state.selectedArchiveLeagueId;
    switchView("analyze");
    if (lid && lid !== "uncategorized") {
      const lg = await api(`/api/catalog/leagues/${encodeURIComponent(lid)}/teams`).catch(() => null);
      if (lg) {
        $("videoCountrySelect").value = lg.country_id;
        await populateLeaguesForCountry("videoCountrySelect", "videoLeagueSelect", "video", lg.id);
      }
    }
  };
  $("addCustomLeagueForm").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const resp = await api("/api/catalog/leagues", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          country_id: $("customLeagueCountry").value,
          name: $("customLeagueName").value,
        }),
      });
      state.catalog = resp.catalog;
      $("customLeagueName").value = "";
      populateCountrySelects();
      populateCustomCatalogSelects();
      showToast(`Created league: ${resp.league.name}`);
    } catch (err) {
      showToast(err.message);
    }
  };
  $("addCustomTeamForm").onsubmit = async (e) => {
    e.preventDefault();
    const lid = $("customTeamLeague").value;
    try {
      const resp = await api(`/api/catalog/leagues/${encodeURIComponent(lid)}/teams`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: $("customTeamName").value,
          short_name: $("customTeamShort").value || null,
          home_color: $("customTeamHomeColor").value,
          away_color: $("customTeamAwayColor").value,
        }),
      });
      delete state.leagueTeamsCache[lid];
      $("customTeamName").value = "";
      $("customTeamShort").value = "";
      await loadCatalog();
      showToast(`Added team: ${resp.team.name}`);
    } catch (err) {
      showToast(err.message);
    }
  };

  // Match library search & filter
  $("jobSearchInput").oninput = (e) => {
    state.jobSearch = e.target.value;
    renderJobsSidebar();
  };
  document.querySelectorAll("[data-job-filter]").forEach((btn) => {
    btn.onclick = () => {
      state.jobFilter = btn.dataset.jobFilter;
      document.querySelectorAll("[data-job-filter]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      renderJobsSidebar();
    };
  });

  // Input mode tabs
  document.querySelectorAll("[data-input-tab]").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll("[data-input-tab]").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      $("videoForm").classList.toggle("hidden", btn.dataset.inputTab !== "video");
      $("csvForm").classList.toggle("hidden", btn.dataset.inputTab !== "csv");
    };
  });

  // Quality presets sync stride input
  document.querySelectorAll("#qualityPresets .preset-card").forEach((card) => {
    card.onclick = () => {
      document.querySelectorAll("#qualityPresets .preset-card").forEach((c) => c.classList.remove("active"));
      card.classList.add("active");
      $("videoStrideInput").value = card.dataset.stride;
    };
  });

  // Eyedropper jersey color picker
  $("videoTeam0Color").oninput = syncSwatches;
  $("videoTeam1Color").oninput = syncSwatches;
  $("pickTeam0Btn").onclick = () => {
    state.pickingTeam = 0;
    $("pickTeam0Btn").classList.add("picking");
    $("pickTeam1Btn").classList.remove("picking");
    showToast("Click on a Team A player's jersey in the preview frame.");
  };
  $("pickTeam1Btn").onclick = () => {
    state.pickingTeam = 1;
    $("pickTeam1Btn").classList.add("picking");
    $("pickTeam0Btn").classList.remove("picking");
    showToast("Click on a Team B player's jersey in the preview frame.");
  };
  $("videoFramePickerCanvas").onclick = (e) => {
    if (state.pickingTeam === null) return;
    const canvas = $("videoFramePickerCanvas");
    const rect = canvas.getBoundingClientRect();
    const x = Math.floor(((e.clientX - rect.left) / rect.width) * canvas.width);
    const y = Math.floor(((e.clientY - rect.top) / rect.height) * canvas.height);
    const ctx = canvas.getContext("2d", { willReadFrequently: true });
    // Average 5x5 patch for clean jersey color
    const px = ctx.getImageData(Math.max(0, x - 2), Math.max(0, y - 2), 5, 5).data;
    let r = 0, g = 0, b = 0, n = 0;
    for (let i = 0; i < px.length; i += 4) {
      r += px[i]; g += px[i + 1]; b += px[i + 2]; n++;
    }
    const hex = `#${[r / n, g / n, b / n].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
    const targetInput = state.pickingTeam === 0 ? $("videoTeam0Color") : $("videoTeam1Color");
    targetInput.value = hex;
    syncSwatches();
    showToast(`Team ${state.pickingTeam === 0 ? "A" : "B"} jersey color set to ${hex.toUpperCase()}`);
    state.pickingTeam = null;
    $("pickTeam0Btn").classList.remove("picking");
    $("pickTeam1Btn").classList.remove("picking");
  };

  // Probe local disk path for frame preview
  $("probeLocalVideoBtn").onclick = async () => {
    const p = $("localVideoPath").value.trim();
    if (!p) {
      showToast("Enter a local video path first.");
      return;
    }
    try {
      const fd = new FormData();
      fd.append("local_video_path", p);
      const meta = await api("/api/video/probe", { method: "POST", body: fd });
      if (meta.frame_data_url) {
        const img = new Image();
        img.onload = () => {
          drawPickerImage(
            img,
            img.naturalWidth,
            img.naturalHeight,
            `Video: ${meta.width}×${meta.height} @ ${meta.fps} fps • ${meta.duration_sec}s (${meta.total_frames} frames)`
          );
        };
        img.src = meta.frame_data_url;
      }
    } catch (err) {
      showToast(err.message);
    }
  };

  // Dashboard sub-tabs
  document.querySelectorAll("[data-dash-tab]").forEach((btn) => {
    btn.onclick = () => switchDashTab(btn.dataset.dashTab);
  });

  // Dropzones
  setupDropzone("videoDropzone", "videoFileInput", "videoFileLabel", (file) => previewBrowserVideoFile(file));
  setupDropzone("csvDropzone", "csvFileInput", "csvFileLabel");

  // 1-Click Sample Demo (inherits currently selected league & teams!)
  const runDemo = async () => {
    try {
      const lid = $("videoLeagueSelect")?.value || null;
      const cid = $("videoCountrySelect")?.value || null;
      const t0Name = $("videoTeam0Name")?.value?.trim() || "My Club";
      const t1Name = $("videoTeam1Name")?.value?.trim() || "Opponent FC";
      const t0Col = $("videoTeam0Color")?.value || "#528dff";
      const t1Col = $("videoTeam1Color")?.value || "#ed8996";
      const resp = await api("/api/jobs/demo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: `${t0Name} vs ${t1Name} (Sample Demo)`,
          team_0_name: t0Name,
          team_1_name: t1Name,
          team_0_color: t0Col,
          team_1_color: t1Col,
          country_id: cid || null,
          league_id: lid || null,
          season: $("videoSeason")?.value || "2025/26",
          matchweek: $("videoMatchweek")?.value || "Demo",
          team_0_id: $("videoTeam0Id")?.value || null,
          team_1_id: $("videoTeam1Id")?.value || null,
          fixture_id: $("videoFixtureId")?.value || null,
          stadium_name: $("videoStadiumName")?.value || null,
          pitch_length_m: Number($("videoPitchLength")?.value) || 105,
          pitch_width_m: Number($("videoPitchWidth")?.value) || 68,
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
    if (!$("videoEndSec").value) formData.delete("end_sec");
    formData.set("ball_detection", $("videoForm").querySelector('[name="ball_detection"]').checked);
    formData.set("homography", $("videoForm").querySelector('[name="homography"]').checked);
    formData.set("show_radar", $("videoForm").querySelector('[name="show_radar"]').checked);
    formData.set("match_team_colors", $("matchTeamColorsChk").checked);
    try {
      const resp = await api("/api/jobs/video", { method: "POST", body: formData });
      await loadJobs();
      await selectJob(resp.job.id);
      showToast("Video analysis queued!");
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

  // Rename, Swap Teams, Flip Attack Direction, Re-run ML
  $("renameJobBtn").onclick = async () => {
    if (!state.activeJob) return;
    const next = prompt("Match title:", state.activeJob.title);
    if (!next || !next.trim()) return;
    const resp = await api(`/api/jobs/${state.activeJobId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: next.trim() }),
    });
    state.activeJob = resp.job;
    renderDashboard();
    await loadJobs();
    showToast("Match renamed.");
  };

  $("swapTeamsBtn").onclick = async () => {
    if (!state.activeJobId) return;
    try {
      showToast("Swapping teams & refreshing ML analytics...");
      const resp = await api(`/api/jobs/${state.activeJobId}/swap-teams`, { method: "POST" });
      state.activeJob = resp.job;
      state.activeSummary = resp.summary;
      state.loadedInteractiveJobId = null;
      renderDashboard();
      await loadInteractivePayloads(state.activeJobId);
      showToast("Teams swapped successfully!");
    } catch (err) {
      showToast(err.message);
    }
  };

  $("flipDirBtn").onclick = async () => {
    if (!state.activeJobId || !state.activeSummary) return;
    const curRight = Boolean(state.activeSummary.attack_directions?.team_0_attacks_right);
    try {
      showToast("Flipping attack direction & recalculating zones...");
      const resp = await api(`/api/jobs/${state.activeJobId}/reanalyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ team_0_attacks_right: !curRight }),
      });
      state.activeJob = resp.job;
      state.activeSummary = resp.summary;
      state.loadedInteractiveJobId = null;
      renderDashboard();
      await loadInteractivePayloads(state.activeJobId);
      showToast("Attack direction flipped!");
    } catch (err) {
      showToast(err.message);
    }
  };

  $("reanalyzeToggleBtn").onclick = () => $("reanalyzeForm").classList.toggle("hidden");
  $("closeReanalyzeBtn").onclick = () => $("reanalyzeForm").classList.add("hidden");
  $("reanalyzeForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.activeJobId) return;
    try {
      showToast("Re-running ML analytics...");
      const resp = await api(`/api/jobs/${state.activeJobId}/reanalyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          team_0_name: $("reTeam0Name").value,
          team_0_color: $("reTeam0Color").value,
          team_1_name: $("reTeam1Name").value,
          team_1_color: $("reTeam1Color").value,
          shot_speed_m_per_s: Number($("reShotSpeed").value) || 30,
        }),
      });
      state.activeJob = resp.job;
      state.activeSummary = resp.summary;
      state.loadedInteractiveJobId = null;
      $("reanalyzeForm").classList.add("hidden");
      renderDashboard();
      await loadInteractivePayloads(state.activeJobId);
      await loadJobs();
      showToast("Analytics updated!");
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

  // Replay controls
  $("replayPlayBtn").onclick = () => {
    if (!state.replayEngine) return;
    const isPlaying = state.replayEngine.togglePlay();
    $("replayPlayBtn").textContent = isPlaying ? "❚❚ Pause" : "▶ Play";
  };
  $("replayScrubber").oninput = (e) => {
    if (state.replayEngine) state.replayEngine.seek(Number(e.target.value));
  };
  $("replaySpeedSelect").onchange = (e) => {
    if (state.replayEngine) state.replayEngine.setPlaybackRate(Number(e.target.value));
  };
  ["layerTrails", "layerHull", "layerDefLine", "layerPasses"].forEach((id) => {
    const map = { layerTrails: "trails", layerHull: "hull", layerDefLine: "defLine", layerPasses: "passes" };
    $(id).onchange = (e) => {
      if (state.replayEngine) state.replayEngine.setLayer(map[id], e.target.checked);
    };
  });

  // Heatmap, Pass Network & Shape controls
  $("hmTeamSelect").onchange = () => {
    populateHeatmapPlayerSelect();
    refreshInteractiveHeatmap();
  };
  $("hmPlayerSelect").onchange = refreshInteractiveHeatmap;
  $("hmStartRange").oninput = refreshInteractiveHeatmap;
  $("hmEndRange").oninput = refreshInteractiveHeatmap;
  $("pnTeamSelect").onchange = renderChartsTabInteractive;
  $("shapeMetricSelect").onchange = renderChartsTabInteractive;

  // Events filters
  $("eventTypeFilter").onchange = renderEventsList;
  $("eventTeamFilter").onchange = renderEventsList;

  // Match Live Roster refresh buttons & manual player add
  $("refreshRoster0Btn").onclick = () => {
    if (state.activeJob) fetchSingleTeamRoster(state.activeJob, 0, true);
  };
  $("refreshRoster1Btn").onclick = () => {
    if (state.activeJob) fetchSingleTeamRoster(state.activeJob, 1, true);
  };
  $("toggleManualPlayerBtn").onclick = () => {
    $("manualMatchPlayerForm").classList.toggle("hidden");
    if (!$("manualMatchPlayerForm").classList.contains("hidden")) $("manualPlayerName").focus();
  };
  $("manualMatchPlayerForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.activeJob) return;
    const slotIdx = Number($("manualPlayerTeam").value);
    const teamName = slotIdx === 0 ? state.activeJob.team_0_name : state.activeJob.team_1_name;
    const numRaw = $("manualPlayerNum").value;
    try {
      const resp = await api("/api/rosters/manual-player", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          team_name: teamName,
          league_id: state.activeJob.league_id || null,
          name: $("manualPlayerName").value,
          number: numRaw ? Number(numRaw) : null,
          position: $("manualPlayerPos").value,
        }),
      });
      if (!state.activeRosters[slotIdx]) {
        state.activeRosters[slotIdx] = { team_name: teamName, source: "manual", cached: false, players: [] };
      }
      state.activeRosters[slotIdx].players = resp.players || [];
      $("manualPlayerName").value = "";
      $("manualPlayerNum").value = "";
      renderMatchRosterBar(state.activeJob);
      if (state.activeSummary) renderPlayersTable(state.activeJob, state.activeSummary);
      showToast(`Added ${resp.player.name} to ${teamName} squad!`);
    } catch (err) {
      showToast(err.message);
    }
  };

  // Player filters & Compare radar
  $("playerTeamFilter").onchange = () => {
    if (state.activeJob && state.activeSummary) renderPlayersTable(state.activeJob, state.activeSummary);
  };
  $("playerSortSelect").onchange = () => {
    if (state.activeJob && state.activeSummary) renderPlayersTable(state.activeJob, state.activeSummary);
  };
  $("compareSelectedBtn").onclick = () => {
    const keys = [...state.compareKeys];
    if (keys.length !== 2 || !state.activeSummary) return;
    const find = (k) => {
      const [tid, pid] = k.split(":").map(Number);
      return (state.activeSummary.players || []).find((p) => p.team_id === tid && p.player_id === pid);
    };
    const pA = find(keys[0]);
    const pB = find(keys[1]);
    if (!pA || !pB) return;
    $("compareModal").classList.remove("hidden");
    setTimeout(() => window.SportationCharts.renderCompareRadar($("compareRadarChart"), pA, pB, state.activeSummary), 30);
  };
  $("closeCompareBtn").onclick = () => $("compareModal").classList.add("hidden");
  $("compareModal").onclick = (e) => {
    if (e.target.id === "compareModal") $("compareModal").classList.add("hidden");
  };

  // Drawer close
  $("closeDrawerBtn").onclick = () => $("playerDrawerBackdrop").classList.add("hidden");
  $("playerDrawerBackdrop").onclick = (e) => {
    if (e.target.id === "playerDrawerBackdrop") $("playerDrawerBackdrop").classList.add("hidden");
  };

  // Video keyboard shortcuts (when on Video & Notes tab and not typing in an input)
  document.addEventListener("keydown", (e) => {
    if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement?.tagName)) return;
    if (state.activeDashTab !== "video" || !$("view-dashboard").classList.contains("active")) return;
    const v = $("matchVideoPlayer");
    if (!v || v.classList.contains("hidden")) return;
    if (e.code === "Space") {
      e.preventDefault();
      if (v.paused) v.play().catch(() => {});
      else v.pause();
    } else if (e.code === "ArrowLeft") {
      e.preventDefault();
      v.currentTime = Math.max(0, v.currentTime - 5);
    } else if (e.code === "ArrowRight") {
      e.preventDefault();
      v.currentTime = Math.min(v.duration || v.currentTime + 5, v.currentTime + 5);
    } else if (e.key.toLowerCase() === "m") {
      e.preventDefault();
      $("markerLabel").focus();
      showToast(`Adding marker at ${fmtSec(v.currentTime)}`);
    }
  });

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

  // Tactical Q&A with clickable #player links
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
      const safe = resp.answer.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
      bDiv.innerHTML = safe.replace(/#(\d+)/g, '<button type="button" class="qa-player-link" data-pid="$1">#$1</button>');
      bDiv.querySelectorAll(".qa-player-link").forEach((link) => {
        link.onclick = () => {
          const pid = Number(link.dataset.pid);
          const match = (state.activeSummary?.players || []).find((p) => p.player_id === pid);
          if (match) openPlayerDrawer(match.team_id, match.player_id);
        };
      });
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
        body: JSON.stringify({ name: $("newTeamName").value, color: $("newTeamColor").value }),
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

  // Club Studio: Import squad from web & Bulk paste
  $("importClubWebBtn").onclick = async () => {
    if (!state.selectedStudioTeamId) return;
    const team = (state.clubProfile?.teams || []).find((t) => t.id === state.selectedStudioTeamId);
    const defaultName = team ? team.name : "";
    const query = prompt(
      state.lang === "tr"
        ? "İnternetten çekilecek kulüp adı (örn. Chelsea, Galatasaray):"
        : "Club name to fetch squad from web (e.g. Chelsea, Galatasaray):",
      defaultName
    );
    if (!query || !query.trim()) return;
    try {
      showToast(`Fetching ${query.trim()} squad from web...`);
      const resp = await api(`/api/club/teams/${state.selectedStudioTeamId}/import-web`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ team_name: query.trim(), replace: false, refresh: true }),
      });
      state.clubProfile = resp.profile;
      renderClubStudio();
      showToast(`Imported ${resp.imported_count} players for ${resp.matched_team} (${resp.source})!`);
    } catch (err) {
      showToast(err.message);
    }
  };
  $("toggleBulkPasteBtn").onclick = () => $("bulkPasteForm").classList.toggle("hidden");
  $("cancelBulkPasteBtn").onclick = () => $("bulkPasteForm").classList.add("hidden");
  $("bulkPasteForm").onsubmit = async (e) => {
    e.preventDefault();
    if (!state.selectedStudioTeamId) return;
    try {
      const resp = await api(`/api/club/teams/${state.selectedStudioTeamId}/bulk-players`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: $("bulkPasteInput").value, replace: false }),
      });
      state.clubProfile = resp.profile;
      $("bulkPasteInput").value = "";
      $("bulkPasteForm").classList.add("hidden");
      renderClubStudio();
      showToast(`Added ${resp.added_count} players!`);
    } catch (err) {
      showToast(err.message);
    }
  };

  // Model download & TensorRT optimize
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
  $("optimizeModelsBtn").onclick = async () => {
    try {
      await api("/api/models/optimize", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fmt: "engine", overwrite: false }),
      });
      showToast("TensorRT FP16 optimization started (~2-4 min)...");
      setTimeout(loadModelStatus, 1500);
    } catch (err) {
      showToast(err.message);
    }
  };
  $("stopServerBtn").onclick = async () => {
    const msg =
      state.lang === "tr"
        ? "Yerel Sportation sunucusu durdurulsun mu? (Daha sonra start_sportation.bat ile tekrar açabilirsiniz.)"
        : "Stop the local Sportation server? (You can reopen it anytime via start_sportation.bat.)";
    if (!confirm(msg)) return;
    try {
      await api("/api/system/shutdown", { method: "POST" });
      showToast(
        state.lang === "tr"
          ? "Sunucu durduruldu — tarayıcı sekmesini kapatabilirsiniz."
          : "Server stopped — you can close this browser tab."
      );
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

function setupDropzone(zoneId, inputId, labelId, onFile) {
  const zone = $(zoneId);
  const input = $(inputId);
  const label = $(labelId);
  zone.onclick = () => input.click();
  input.onchange = () => {
    if (input.files.length) {
      label.textContent = `Selected: ${input.files[0].name}`;
      if (onFile) onFile(input.files[0]);
    }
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
      if (onFile) onFile(e.dataTransfer.files[0]);
    }
  };
}

async function init() {
  applyLanguage(state.lang);
  bindEvents();
  await Promise.all([loadClubProfile(), loadCatalog(), loadStadiums(), loadJobs(), loadModelStatus()]);
  if (!state.clubProfile?.onboarding_completed) {
    await applyHashRoute();
    await openOnboardingModal();
  } else {
    await applyHashRoute();
  }
}

init();
