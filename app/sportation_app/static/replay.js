/* Sportation 2D Tactical Replay — Video-synced interactive HTML5 Canvas pitch */

(function () {
  const DEFAULT_PITCH_L = 105.0;
  const DEFAULT_PITCH_W = 68.0;

  function convexHull(pts) {
    if (pts.length < 3) return pts;
    const p = [...pts].sort((a, b) => (a[0] === b[0] ? a[1] - b[1] : a[0] - b[0]));
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [];
    for (const pt of p) {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], pt) <= 0) lower.pop();
      lower.push(pt);
    }
    const upper = [];
    for (let i = p.length - 1; i >= 0; i--) {
      const pt = p[i];
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], pt) <= 0) upper.pop();
      upper.push(pt);
    }
    upper.pop();
    lower.pop();
    return lower.concat(upper);
  }

  class SportationReplay {
    constructor(canvas, opts = {}) {
      this.canvas = canvas;
      this.ctx = canvas.getContext("2d");
      this.onSelectPlayer = opts.onSelectPlayer || null;
      this.onTimeChange = opts.onTimeChange || null;
      this.replay = null;
      this.summary = null;
      this.events = [];
      this.video = null;
      this.pitchL = DEFAULT_PITCH_L;
      this.pitchW = DEFAULT_PITCH_W;
      this.stadiumName = null;

      this.currentTime = 0;
      this.duration = 0;
      this.playing = false;
      this.playbackRate = 1.0;
      this._rafId = null;
      this._lastTs = 0;

      this.selectedPlayer = null; // { team_id, player_id }
      this.layers = {
        trails: true,
        hull: true,
        defLine: true,
        passes: true,
      };
      this._lastRenderedDots = [];
      this._bindCanvasClick();
    }

    _bindCanvasClick() {
      this.canvas.addEventListener("click", (e) => {
        if (!this._lastRenderedDots.length) return;
        const rect = this.canvas.getBoundingClientRect();
        const scaleX = this.canvas.width / Math.max(rect.width, 1);
        const scaleY = this.canvas.height / Math.max(rect.height, 1);
        const cx = (e.clientX - rect.left) * scaleX;
        const cy = (e.clientY - rect.top) * scaleY;
        let best = null;
        let bestD = 22;
        for (const dot of this._lastRenderedDots) {
          const d = Math.hypot(dot.x - cx, dot.y - cy);
          if (d < bestD) {
            bestD = d;
            best = dot;
          }
        }
        if (best) {
          this.selectedPlayer = { team_id: best.team_id, player_id: best.player_id };
          this.render();
          if (this.onSelectPlayer) this.onSelectPlayer(best.team_id, best.player_id);
        } else {
          this.selectedPlayer = null;
          this.render();
        }
      });
    }

    load(replayData, summary, events, videoEl) {
      this.stop();
      this.replay = replayData;
      this.summary = summary;
      this.events = events || [];
      this.video = videoEl || null;
      this.selectedPlayer = null;
      this.pitchL = Number(replayData?.pitch_length_m || summary?.pitch?.length_m || DEFAULT_PITCH_L);
      this.pitchW = Number(replayData?.pitch_width_m || summary?.pitch?.width_m || DEFAULT_PITCH_W);
      this.stadiumName = summary?.pitch?.stadium_name || null;

      const frames = replayData?.frames || [];
      this.duration = frames.length ? frames[frames.length - 1].t : 0;
      this.currentTime = 0;
      this._buildPlayerLabelMap();
      this.render();
    }

    _buildPlayerLabelMap() {
      this._labelMap = {};
      (this.summary?.players || []).forEach((p) => {
        const key = `${p.team_id}:${p.player_id}`;
        this._labelMap[key] = p.roster_number ? String(p.roster_number) : String(p.player_id);
      });
    }

    setLayer(name, enabled) {
      this.layers[name] = Boolean(enabled);
      this.render();
    }

    setPlaybackRate(rate) {
      this.playbackRate = Number(rate) || 1.0;
      if (this.video && !this.video.classList.contains("hidden")) {
        this.video.playbackRate = this.playbackRate;
      }
    }

    seek(sec) {
      this.currentTime = Math.max(0, Math.min(this.duration || 0, Number(sec) || 0));
      if (this.video && !this.video.classList.contains("hidden") && Number.isFinite(this.video.duration)) {
        if (Math.abs(this.video.currentTime - this.currentTime) > 0.12) {
          this.video.currentTime = Math.min(this.video.duration, this.currentTime);
        }
      }
      this.render();
      if (this.onTimeChange) this.onTimeChange(this.currentTime, this.duration);
    }

    togglePlay() {
      if (this.video && !this.video.classList.contains("hidden") && this.video.src) {
        if (this.video.paused) this.video.play().catch(() => {});
        else this.video.pause();
        return !this.video.paused;
      }
      if (this.playing) {
        this.stop();
        return false;
      }
      if (this.currentTime >= this.duration && this.duration > 0) this.currentTime = 0;
      this.playing = true;
      this._lastTs = performance.now();
      const tick = (ts) => {
        if (!this.playing) return;
        const dt = Math.min(0.1, (ts - this._lastTs) / 1000) * this.playbackRate;
        this._lastTs = ts;
        this.currentTime += dt;
        if (this.currentTime >= this.duration) {
          this.currentTime = this.duration;
          this.playing = false;
        }
        this.render();
        if (this.onTimeChange) this.onTimeChange(this.currentTime, this.duration);
        if (this.playing) this._rafId = requestAnimationFrame(tick);
      };
      this._rafId = requestAnimationFrame(tick);
      return true;
    }

    stop() {
      this.playing = false;
      if (this._rafId) cancelAnimationFrame(this._rafId);
      this._rafId = null;
    }

    syncFromVideo(timeSec) {
      this.currentTime = Number(timeSec) || 0;
      this.render();
      if (this.onTimeChange) this.onTimeChange(this.currentTime, this.duration);
    }

    _findFrameIndex(timeSec) {
      const frames = this.replay?.frames || [];
      if (!frames.length) return -1;
      let lo = 0;
      let hi = frames.length - 1;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (frames[mid].t < timeSec) lo = mid + 1;
        else hi = mid;
      }
      return lo;
    }

    _coords(xm, ym, pad, pw, ph) {
      const pL = this.pitchL || DEFAULT_PITCH_L;
      const pW = this.pitchW || DEFAULT_PITCH_W;
      const cx = pad + (Math.max(0, Math.min(pL, xm)) / pL) * pw;
      const cy = pad + (Math.max(0, Math.min(pW, ym)) / pW) * ph;
      return [cx, cy];
    }

    _drawPitch(ctx, W, H, pad) {
      const pL = this.pitchL || DEFAULT_PITCH_L;
      const pW = this.pitchW || DEFAULT_PITCH_W;
      const pw = W - pad * 2;
      const ph = H - pad * 2;
      ctx.fillStyle = "#0e221b";
      ctx.fillRect(0, 0, W, H);

      // Alternating grass stripes
      const stripes = 12;
      for (let i = 0; i < stripes; i++) {
        ctx.fillStyle = i % 2 === 0 ? "#133126" : "#16382b";
        ctx.fillRect(pad + (i * pw) / stripes, pad, pw / stripes, ph);
      }

      ctx.strokeStyle = "rgba(255,255,255,0.45)";
      ctx.lineWidth = 1.6;
      ctx.strokeRect(pad, pad, pw, ph);

      // Halfway line & center circle
      const midX = pad + pw / 2;
      const midY = pad + ph / 2;
      ctx.beginPath();
      ctx.moveTo(midX, pad);
      ctx.lineTo(midX, pad + ph);
      ctx.stroke();

      const rCenter = (9.15 / pL) * pw;
      ctx.beginPath();
      ctx.arc(midX, midY, rCenter, 0, Math.PI * 2);
      ctx.stroke();

      ctx.fillStyle = "rgba(255,255,255,0.6)";
      ctx.beginPath();
      ctx.arc(midX, midY, 2.5, 0, Math.PI * 2);
      ctx.fill();

      // Penalty boxes & 6-yard boxes
      const penL = (16.5 / pL) * pw;
      const penW = (40.32 / pW) * ph;
      const sixL = (5.5 / pL) * pw;
      const sixW = (18.32 / pW) * ph;

      ctx.strokeRect(pad, midY - penW / 2, penL, penW);
      ctx.strokeRect(pad + pw - penL, midY - penW / 2, penL, penW);
      ctx.strokeRect(pad, midY - sixW / 2, sixL, sixW);
      ctx.strokeRect(pad + pw - sixL, midY - sixW / 2, sixL, sixW);

      // Pitch calibration dimensions watermark
      ctx.save();
      ctx.fillStyle = "rgba(255,255,255,0.42)";
      ctx.font = "600 10px Inter, sans-serif";
      ctx.textAlign = "right";
      ctx.textBaseline = "bottom";
      const dimTxt = this.stadiumName
        ? `${this.stadiumName} • ${pL}m × ${pW}m`
        : `${pL}m × ${pW}m`;
      ctx.fillText(dimTxt, pad + pw - 6, pad + ph - 5);
      ctx.restore();
      return { pw, ph };
    }

    render() {
      const ctx = this.ctx;
      const W = this.canvas.width;
      const H = this.canvas.height;
      const pad = 22;
      const { pw, ph } = this._drawPitch(ctx, W, H, pad);
      this._lastRenderedDots = [];

      const frames = this.replay?.frames || [];
      if (!frames.length) {
        ctx.fillStyle = "rgba(255,255,255,0.55)";
        ctx.font = "14px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("No replay coordinates available for this match.", W / 2, H / 2);
        return;
      }

      const idx = this._findFrameIndex(this.currentTime);
      const frame = frames[idx];
      if (!frame) return;

      const t0Color = this.summary?.teams?.["0"]?.color || "#528dff";
      const t1Color = this.summary?.teams?.["1"]?.color || "#ed8996";
      const dirs = this.summary?.attack_directions || { team_0_attacks_right: true };

      // 1) Tactical overlays: Convex hull & Defensive line
      for (const tid of [0, 1]) {
        const teamPts = frame.p.filter((p) => p[0] === tid && p[1] > 0);
        const col = tid === 0 ? t0Color : t1Color;
        if (this.layers.hull && teamPts.length >= 3) {
          const screenPts = teamPts.map((p) => this._coords(p[2], p[3], pad, pw, ph));
          const hull = convexHull(screenPts);
          if (hull.length >= 3) {
            ctx.save();
            ctx.beginPath();
            ctx.moveTo(hull[0][0], hull[0][1]);
            for (let i = 1; i < hull.length; i++) ctx.lineTo(hull[i][0], hull[i][1]);
            ctx.closePath();
            ctx.fillStyle = col;
            ctx.globalAlpha = 0.14;
            ctx.fill();
            ctx.globalAlpha = 0.45;
            ctx.strokeStyle = col;
            ctx.lineWidth = 1.4;
            ctx.stroke();
            ctx.restore();
          }
        }
        if (this.layers.defLine && teamPts.length >= 2) {
          const atkRight = tid === 0 ? Boolean(dirs.team_0_attacks_right) : !Boolean(dirs.team_0_attacks_right);
          const xs = teamPts.map((p) => p[2]).sort((a, b) => a - b);
          const k = Math.min(4, xs.length);
          const lineX = atkRight
            ? xs.slice(0, k).reduce((a, b) => a + b, 0) / k
            : xs.slice(-k).reduce((a, b) => a + b, 0) / k;
          const [sx] = this._coords(lineX, 0, pad, pw, ph);
          ctx.save();
          ctx.setLineDash([6, 5]);
          ctx.strokeStyle = col;
          ctx.globalAlpha = 0.7;
          ctx.lineWidth = 1.6;
          ctx.beginPath();
          ctx.moveTo(sx, pad);
          ctx.lineTo(sx, pad + ph);
          ctx.stroke();
          ctx.restore();
        }
      }

      // 2) Recent pass arrows (within +/- 1.5s of current time)
      if (this.layers.passes && this.events.length) {
        const near = this.events.filter(
          (ev) =>
            (ev.type === "pass" || ev.type === "turnover") &&
            Math.abs(ev.time_sec - frame.t) <= 1.5 &&
            ev.x_m != null &&
            ev.to_x_m != null
        );
        for (const ev of near) {
          const [x1, y1] = this._coords(ev.x_m, ev.y_m, pad, pw, ph);
          const [x2, y2] = this._coords(ev.to_x_m, ev.to_y_m, pad, pw, ph);
          ctx.save();
          ctx.strokeStyle = ev.successful ? "#51d9c1" : "#ed8996";
          ctx.lineWidth = 2.4;
          ctx.globalAlpha = 0.85;
          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.stroke();
          // Arrowhead
          const ang = Math.atan2(y2 - y1, x2 - x1);
          ctx.fillStyle = ctx.strokeStyle;
          ctx.beginPath();
          ctx.moveTo(x2, y2);
          ctx.lineTo(x2 - 8 * Math.cos(ang - 0.4), y2 - 8 * Math.sin(ang - 0.4));
          ctx.lineTo(x2 - 8 * Math.cos(ang + 0.4), y2 - 8 * Math.sin(ang + 0.4));
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }
      }

      // 3) 3-second motion trails (selected player + ball, or all players subtly)
      if (this.layers.trails) {
        const startIdx = Math.max(0, idx - 15);
        const ballTrail = [];
        const selTrail = [];
        for (let i = startIdx; i <= idx; i++) {
          const fr = frames[i];
          if (fr.b) ballTrail.push(this._coords(fr.b[0], fr.b[1], pad, pw, ph));
          if (this.selectedPlayer) {
            const found = fr.p.find(
              (p) => p[0] === this.selectedPlayer.team_id && p[1] === this.selectedPlayer.player_id
            );
            if (found) selTrail.push(this._coords(found[2], found[3], pad, pw, ph));
          }
        }
        if (ballTrail.length >= 2) {
          ctx.save();
          ctx.strokeStyle = "rgba(255,255,255,0.65)";
          ctx.lineWidth = 2;
          ctx.beginPath();
          ballTrail.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
          ctx.stroke();
          ctx.restore();
        }
        if (selTrail.length >= 2) {
          ctx.save();
          ctx.strokeStyle = "#facc15";
          ctx.lineWidth = 3;
          ctx.beginPath();
          selTrail.forEach(([x, y], i) => (i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)));
          ctx.stroke();
          ctx.restore();
        }
      }

      // 4) Players & Goalkeepers
      for (const pl of frame.p) {
        const [tid, pid, xm, ym, spd] = pl;
        const [sx, sy] = this._coords(xm, ym, pad, pw, ph);
        const isGk = tid === -2 || tid === -3;
        const fill = isGk ? (tid === -2 ? "#111827" : "#f97316") : tid === 0 ? t0Color : t1Color;
        const isSelected =
          this.selectedPlayer && this.selectedPlayer.team_id === tid && this.selectedPlayer.player_id === pid;

        if (isSelected) {
          ctx.beginPath();
          ctx.arc(sx, sy, 15, 0, Math.PI * 2);
          ctx.strokeStyle = "#facc15";
          ctx.lineWidth = 2.5;
          ctx.stroke();
        }

        ctx.beginPath();
        ctx.arc(sx, sy, isGk ? 9 : 10.5, 0, Math.PI * 2);
        ctx.fillStyle = fill;
        ctx.fill();
        ctx.strokeStyle = "#0b0f13";
        ctx.lineWidth = 1.6;
        ctx.stroke();

        const lbl = isGk ? "GK" : this._labelMap[`${tid}:${pid}`] || String(pid);
        ctx.fillStyle = "#ffffff";
        ctx.font = "bold 9.5px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(lbl, sx, sy + 0.5);

        if (isSelected && spd != null) {
          ctx.fillStyle = "#facc15";
          ctx.font = "bold 10px Inter, sans-serif";
          ctx.fillText(`${spd} km/h`, sx, sy - 19);
        }

        if (!isGk && (tid === 0 || tid === 1)) {
          this._lastRenderedDots.push({ x: sx, y: sy, team_id: tid, player_id: pid });
        }
      }

      // 5) Ball
      if (frame.b) {
        const [bx, by] = this._coords(frame.b[0], frame.b[1], pad, pw, ph);
        ctx.beginPath();
        ctx.arc(bx, by, 5.5, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.strokeStyle = "#111315";
        ctx.lineWidth = 1.8;
        ctx.stroke();
      }
    }
  }

  window.SportationReplay = SportationReplay;
})();
