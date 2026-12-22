/* Sportation Interactive Charts powered by offline Apache ECharts 5 */

(function () {
  const instances = new Map();

  function getChart(el) {
    if (!el || typeof echarts === "undefined") return null;
    let inst = instances.get(el);
    if (inst && !inst.isDisposed()) return inst;
    inst = echarts.init(el, null, { renderer: "canvas" });
    instances.set(el, inst);
    return inst;
  }

  window.addEventListener("resize", () => {
    instances.forEach((inst) => {
      if (inst && !inst.isDisposed()) inst.resize();
    });
  });

  function fmtTime(sec) {
    const m = Math.floor(sec / 60);
    const s = String(Math.floor(sec % 60)).padStart(2, "0");
    return `${m}:${s}`;
  }

  function renderPossessionTimeline(el, timeline, summary, onSeek) {
    const chart = getChart(el);
    if (!chart) return;
    const pts = timeline?.points || [];
    const t0 = summary?.teams?.["0"] || { name: "Team A", color: "#528dff" };
    const t1 = summary?.teams?.["1"] || { name: "Team B", color: "#ed8996" };

    chart.setOption({
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "#181b1e",
        borderColor: "#2b3035",
        textStyle: { color: "#eef1f4", fontSize: 12 },
        formatter: (params) => {
          if (!params.length) return "";
          const sec = params[0].dataIndex;
          const p = pts[sec];
          if (!p) return "";
          return `<strong>${fmtTime(p.sec)}</strong> (click to jump)<br/>
            ${t0.name}: <b>${p.poss_0}%</b><br/>
            ${t1.name}: <b>${p.poss_1}%</b>`;
        },
      },
      legend: { data: [t0.name, t1.name], textStyle: { color: "#929ba5" }, top: 0 },
      grid: { left: 42, right: 16, top: 32, bottom: 28 },
      xAxis: {
        type: "category",
        data: pts.map((p) => fmtTime(p.sec)),
        axisLabel: { color: "#929ba5", fontSize: 11 },
        axisLine: { lineStyle: { color: "#2b3035" } },
      },
      yAxis: {
        type: "value",
        min: 0,
        max: 100,
        axisLabel: { color: "#929ba5", formatter: "{value}%" },
        splitLine: { lineStyle: { color: "#23282d" } },
      },
      series: [
        {
          name: t0.name,
          type: "line",
          smooth: true,
          showSymbol: false,
          areaStyle: { opacity: 0.28 },
          lineStyle: { width: 2, color: t0.color },
          itemStyle: { color: t0.color },
          data: pts.map((p) => p.poss_0),
        },
        {
          name: t1.name,
          type: "line",
          smooth: true,
          showSymbol: false,
          areaStyle: { opacity: 0.18 },
          lineStyle: { width: 2, color: t1.color },
          itemStyle: { color: t1.color },
          data: pts.map((p) => p.poss_1),
        },
      ],
    });
    chart.off("click");
    if (onSeek) {
      chart.on("click", (params) => {
        const pt = pts[params.dataIndex];
        if (pt) onSeek(pt.sec);
      });
    }
  }

  function renderTeamShapeChart(el, timeline, summary, metricKey) {
    const chart = getChart(el);
    if (!chart) return;
    const pts = timeline?.points || [];
    const t0 = summary?.teams?.["0"] || { name: "Team A", color: "#528dff" };
    const t1 = summary?.teams?.["1"] || { name: "Team B", color: "#ed8996" };

    const meta = {
      width: { k0: "t0_width", k1: "t1_width", unit: "m" },
      depth: { k0: "t0_depth", k1: "t1_depth", unit: "m" },
      compact: { k0: "t0_compact", k1: "t1_compact", unit: "m²" },
      def_line: { k0: "t0_def_line", k1: "t1_def_line", unit: "m" },
    }[metricKey || "def_line"];

    chart.setOption({
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "#181b1e",
        borderColor: "#2b3035",
        textStyle: { color: "#eef1f4", fontSize: 12 },
      },
      legend: { data: [t0.name, t1.name], textStyle: { color: "#929ba5" }, top: 0 },
      grid: { left: 48, right: 16, top: 32, bottom: 28 },
      xAxis: {
        type: "category",
        data: pts.map((p) => fmtTime(p.sec)),
        axisLabel: { color: "#929ba5", fontSize: 11 },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#929ba5", formatter: `{value} ${meta.unit}` },
        splitLine: { lineStyle: { color: "#23282d" } },
      },
      series: [
        {
          name: t0.name,
          type: "line",
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 2, color: t0.color },
          itemStyle: { color: t0.color },
          data: pts.map((p) => p[meta.k0]),
        },
        {
          name: t1.name,
          type: "line",
          smooth: true,
          showSymbol: false,
          lineStyle: { width: 2, color: t1.color },
          itemStyle: { color: t1.color },
          data: pts.map((p) => p[meta.k1]),
        },
      ],
    });
  }

  function renderInteractiveHeatmap(el, grid, accentColor, pitchMeta) {
    const chart = getChart(el);
    if (!chart) return;
    const nx = grid?.nx || 52;
    const ny = grid?.ny || 34;
    const pitchL = Number(grid?.pitch_length_m || pitchMeta?.length_m || 105.0);
    const pitchW = Number(grid?.pitch_width_m || pitchMeta?.width_m || 68.0);
    const cells = grid?.cells || [];

    chart.setOption({
      backgroundColor: "#10281f",
      tooltip: {
        position: "top",
        backgroundColor: "#181b1e",
        borderColor: "#2b3035",
        textStyle: { color: "#eef1f4", fontSize: 11 },
        formatter: (p) => {
          const xm = ((p.value[0] / nx) * pitchL).toFixed(1);
          const ym = ((p.value[1] / ny) * pitchW).toFixed(1);
          return `Pitch (${xm}m, ${ym}m)<br/>Intensity: <b>${Math.round(p.value[2] * 100)}%</b>`;
        },
      },
      grid: { left: 12, right: 12, top: 12, bottom: 12 },
      xAxis: { type: "category", data: Array.from({ length: nx }, (_, i) => i), show: false },
      yAxis: { type: "category", data: Array.from({ length: ny }, (_, i) => i), show: false, inverse: true },
      visualMap: {
        min: 0,
        max: 1,
        show: false,
        inRange: {
          color: ["rgba(16,40,31,0)", "#1d4ed8", "#10b981", "#facc15", accentColor || "#ef4444"],
        },
      },
      series: [
        {
          type: "heatmap",
          data: cells,
          progressive: 0,
        },
      ],
    });
  }

  function renderPassNetwork(el, network, summary, teamId, onSelectPlayer) {
    const chart = getChart(el);
    if (!chart) return;
    const teamKey = String(teamId);
    const data = network?.[teamKey] || { nodes: [], edges: [] };
    const tMeta = summary?.teams?.[teamKey] || { name: `Team ${teamId}`, color: "#528dff" };

    const nameMap = {};
    (summary?.players || []).forEach((p) => {
      if (String(p.team_id) === teamKey) {
        nameMap[p.player_id] = p.display_name
          ? `#${p.roster_number || p.player_id} ${p.display_name}`
          : `#${p.player_id}`;
      }
    });

    const maxEdge = Math.max(1, ...data.edges.map((e) => e.count));
    const nodes = data.nodes.map((n) => ({
      name: String(n.player_id),
      value: [n.x_m, n.y_m, n.touches],
      playerId: n.player_id,
      displayLabel: nameMap[n.player_id] || `#${n.player_id}`,
      symbolSize: Math.max(18, Math.min(40, 16 + n.touches * 1.4)),
      itemStyle: { color: tMeta.color, borderColor: "#ffffff", borderWidth: 1.5 },
    }));

    const links = data.edges.map((e) => ({
      source: String(e.from),
      target: String(e.to),
      value: e.count,
      lineStyle: {
        width: 1.2 + (e.count / maxEdge) * 6.5,
        color: "rgba(255,255,255,0.6)",
        curveness: 0.12,
      },
    }));

    chart.setOption({
      backgroundColor: "#10281f",
      tooltip: {
        backgroundColor: "#181b1e",
        borderColor: "#2b3035",
        textStyle: { color: "#eef1f4", fontSize: 12 },
        formatter: (p) => {
          if (p.dataType === "edge") {
            const s = nameMap[p.data.source] || `#${p.data.source}`;
            const t = nameMap[p.data.target] || `#${p.data.target}`;
            return `${s} → ${t}: <b>${p.data.value} passes</b>`;
          }
          return `<b>${p.data.displayLabel}</b><br/>Pass involvements: ${p.data.value[2]}`;
        },
      },
      grid: { left: 16, right: 16, top: 16, bottom: 16 },
      xAxis: { type: "value", min: 0, max: Number(summary?.pitch?.length_m || 105), show: false },
      yAxis: { type: "value", min: 0, max: Number(summary?.pitch?.width_m || 68), inverse: true, show: false },
      series: [
        {
          type: "graph",
          coordinateSystem: "cartesian2d",
          roam: false,
          edgeSymbol: ["none", "arrow"],
          edgeSymbolSize: 7,
          label: {
            show: true,
            color: "#fff",
            fontSize: 10,
            fontWeight: "bold",
            formatter: (p) => `#${p.data.playerId}`,
          },
          data: nodes,
          links,
        },
      ],
    });

    chart.off("click");
    if (onSelectPlayer) {
      chart.on("click", (params) => {
        if (params.dataType === "node" && params.data?.playerId != null) {
          onSelectPlayer(Number(teamId), Number(params.data.playerId));
        }
      });
    }
  }

  function renderSpeedZones(el, player) {
    const chart = getChart(el);
    if (!chart || !player) return;
    const zones = [
      { name: "Walk (<7)", val: player.walk_m || 0, color: "#64748b" },
      { name: "Jog (7-15)", val: player.jog_m || 0, color: "#38bdf8" },
      { name: "Run (15-20)", val: player.run_m || 0, color: "#51d9c1" },
      { name: "HI (20-25)", val: player.high_intensity_m || 0, color: "#edbc6c" },
      { name: "Sprint (>25)", val: player.sprint_m || 0, color: "#ed8996" },
    ];
    chart.setOption({
      backgroundColor: "transparent",
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      grid: { left: 46, right: 12, top: 12, bottom: 28 },
      xAxis: {
        type: "category",
        data: zones.map((z) => z.name),
        axisLabel: { color: "#929ba5", fontSize: 10 },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#929ba5", formatter: "{value}m" },
        splitLine: { lineStyle: { color: "#23282d" } },
      },
      series: [
        {
          type: "bar",
          barWidth: "56%",
          data: zones.map((z) => ({ value: z.val, itemStyle: { color: z.color, borderRadius: [4, 4, 0, 0] } })),
        },
      ],
    });
  }

  function renderPerMinuteDistance(el, player, color) {
    const chart = getChart(el);
    if (!chart || !player) return;
    const curve = player.per_minute_distance || [];
    chart.setOption({
      backgroundColor: "transparent",
      tooltip: { trigger: "axis" },
      grid: { left: 42, right: 12, top: 12, bottom: 26 },
      xAxis: {
        type: "category",
        data: curve.map((c) => `${c.minute}'`),
        axisLabel: { color: "#929ba5", fontSize: 10 },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#929ba5", formatter: "{value}m" },
        splitLine: { lineStyle: { color: "#23282d" } },
      },
      series: [
        {
          type: "line",
          smooth: true,
          areaStyle: { opacity: 0.25 },
          lineStyle: { width: 2, color: color || "#51d9c1" },
          itemStyle: { color: color || "#51d9c1" },
          data: curve.map((c) => c.distance_m),
        },
      ],
    });
  }

  function renderCompareRadar(el, pA, pB, summary) {
    const chart = getChart(el);
    if (!chart || !pA || !pB) return;
    const all = summary?.players || [pA, pB];
    const maxOf = (key, floor) => Math.max(floor, ...all.map((p) => Number(p[key]) || 0));
    const nameOf = (p) =>
      p.display_name ? `${p.display_name} (#${p.roster_number || p.player_id})` : `T${p.team_id} #${p.player_id}`;

    const tA = summary?.teams?.[String(pA.team_id)]?.color || "#528dff";
    const tB = summary?.teams?.[String(pB.team_id)]?.color || "#51d9c1";

    chart.setOption({
      backgroundColor: "transparent",
      tooltip: {},
      legend: { data: [nameOf(pA), nameOf(pB)], textStyle: { color: "#eef1f4" }, top: 0 },
      radar: {
        radius: "66%",
        center: ["50%", "56%"],
        indicator: [
          { name: "Distance (m)", max: maxOf("running_distance_m", 100) },
          { name: "Max Speed", max: maxOf("max_speed_kmh", 25) },
          { name: "Passes", max: maxOf("pass_count", 5) },
          { name: "Pass Acc %", max: 100 },
          { name: "Sprints", max: maxOf("sprint_count", 3) },
          { name: "Ball Gains", max: maxOf("ball_gain", 3) },
        ],
        axisName: { color: "#929ba5", fontSize: 11 },
        splitArea: { areaStyle: { color: ["rgba(255,255,255,0.02)", "rgba(255,255,255,0.05)"] } },
        splitLine: { lineStyle: { color: "#2b3035" } },
      },
      series: [
        {
          type: "radar",
          data: [
            {
              name: nameOf(pA),
              value: [
                pA.running_distance_m || 0,
                pA.max_speed_kmh || 0,
                pA.pass_count || 0,
                pA.pass_accuracy_pct || 0,
                pA.sprint_count || 0,
                pA.ball_gain || 0,
              ],
              lineStyle: { color: tA, width: 2 },
              itemStyle: { color: tA },
              areaStyle: { color: tA, opacity: 0.25 },
            },
            {
              name: nameOf(pB),
              value: [
                pB.running_distance_m || 0,
                pB.max_speed_kmh || 0,
                pB.pass_count || 0,
                pB.pass_accuracy_pct || 0,
                pB.sprint_count || 0,
                pB.ball_gain || 0,
              ],
              lineStyle: { color: tB, width: 2 },
              itemStyle: { color: tB },
              areaStyle: { color: tB, opacity: 0.22 },
            },
          ],
        },
      ],
    });
  }

  function renderWeeklyTrendChart(el, weeklyTrend, clubColor, onOpenJob) {
    const chart = getChart(el);
    if (!chart) return;
    const items = weeklyTrend || [];
    const primary = clubColor || "#528dff";

    chart.setOption({
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "#181b1e",
        borderColor: "#2b3035",
        textStyle: { color: "#eef1f4", fontSize: 12 },
        formatter: (params) => {
          if (!params.length) return "";
          const row = items[params[0].dataIndex];
          if (!row) return "";
          return `<strong>${row.matchweek} — ${row.label}</strong> (click to open)<br/>
            Possession: <b>${row.possession_pct}%</b><br/>
            Running Distance: <b>${row.distance_km} km</b><br/>
            Pass Accuracy: <b>${row.pass_accuracy_pct}%</b>`;
        },
      },
      legend: {
        data: ["Possession %", "Distance (km)"],
        textStyle: { color: "#929ba5" },
        top: 0,
      },
      grid: { left: 46, right: 48, top: 34, bottom: 28 },
      xAxis: {
        type: "category",
        data: items.map((r) => r.label),
        axisLabel: { color: "#929ba5", fontSize: 11 },
        axisLine: { lineStyle: { color: "#2b3035" } },
      },
      yAxis: [
        {
          type: "value",
          min: 0,
          max: 100,
          axisLabel: { color: "#929ba5", formatter: "{value}%" },
          splitLine: { lineStyle: { color: "#23282d" } },
        },
        {
          type: "value",
          axisLabel: { color: "#51d9c1", formatter: "{value} km" },
          splitLine: { show: false },
        },
      ],
      series: [
        {
          name: "Possession %",
          type: "bar",
          barMaxWidth: 34,
          itemStyle: { color: primary, borderRadius: [6, 6, 0, 0], opacity: 0.85 },
          data: items.map((r) => r.possession_pct),
        },
        {
          name: "Distance (km)",
          type: "line",
          yAxisIndex: 1,
          smooth: true,
          symbolSize: 8,
          lineStyle: { width: 2.5, color: "#51d9c1" },
          itemStyle: { color: "#51d9c1" },
          data: items.map((r) => r.distance_km),
        },
      ],
    });
    chart.off("click");
    if (onOpenJob) {
      chart.on("click", (params) => {
        const row = items[params.dataIndex];
        if (row?.job_id) onOpenJob(row.job_id);
      });
    }
  }

  window.SportationCharts = {
    renderPossessionTimeline,
    renderTeamShapeChart,
    renderInteractiveHeatmap,
    renderPassNetwork,
    renderSpeedZones,
    renderPerMinuteDistance,
    renderCompareRadar,
    renderWeeklyTrendChart,
  };
})();
