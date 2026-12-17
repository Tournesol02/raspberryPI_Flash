#!/usr/bin/env python3
"""Interface locale pour explorer les sessions et lancer memomove_processor.py."""

import argparse
import json
import mimetypes
import re
import subprocess
import sys
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse


BASE_DIR = Path(__file__).resolve().parent
LOGS_DIR = BASE_DIR / "memomove_logs"
PROCESSOR = BASE_DIR / "memomove_processor.py"
JOBS = {}
JOBS_LOCK = threading.Lock()
SESSION_PATTERN = re.compile(r"^session_[A-Za-z0-9_-]+$")


HTML = r'''<!DOCTYPE html>
<html lang="fr">
    <head>
        <meta charset="utf-8"/>
        <meta content="width=device-width,initial-scale=1" name="viewport"/>
        <title>
            MemoMove &middot; Sessions
        </title>
        <style>
            :root {
                font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;
                color:#17221e;
                background:#f3f6f3;
                font-synthesis:none
            }
            * {
                box-sizing:border-box
            }
            body {
                margin:0
            }
            button,select {
                font:inherit
            }
            button {
                cursor:pointer;
                border:0;
                border-radius:10px;
                padding:10px 14px;
                background:#1f7557;
                color:#fff;
                font-weight:650
            }
            button:disabled {
                opacity:.55;
                cursor:wait
            }
            .layout {
                display:grid;
                grid-template-columns:280px 1fr;
                min-height:100vh
            }
            .sidebar {
                background:#173d32;
                color:#e7f2ec;
                padding:24px 16px
            }
            .brand {
                font-size:20px;
                font-weight:750;
                margin:0 8px 6px
            }
            .subbrand {
                font-size:12px;
                color:#b5d0c4;
                margin:0 8px 22px
            }
            .session-list {
                display:grid;
                gap:7px
            }
            .session {
                background:transparent;
                color:#e4f0e9;
                text-align:left;
                width:100%;
                padding:12px;
                border:1px solid #ffffff20
            }
            .session:hover,.session.selected {
                background:#2c604d;
                border-color:#76b99b
            }
            .session small {
                display:block;
                color:#b8d2c5;
                margin-top:4px
            }
            .main {
                padding:28px;
                max-width:1500px;
                width:100%;
                margin:auto
            }
            .top {
                display:flex;
                justify-content:space-between;
                align-items:flex-start;
                gap:16px;
                margin-bottom:20px
            }
            .top h1 {
                margin:0;
                font-size:27px
            }
            .muted {
                color:#718078
            }
            .controls {
                display:flex;
                align-items:center;
                gap:10px;
                flex-wrap:wrap
            }
            .check {
                font-size:13px;
                color:#52645b
            }
            .cards {
                display:grid;
                grid-template-columns:repeat(4,minmax(130px,1fr));
                gap:12px;
                margin:18px 0
            }
            .card,.panel {
                background:#fff;
                border:1px solid #e3eae5;
                border-radius:14px;
                box-shadow:0 3px 12px #20352b08
            }
            .card {
                padding:16px
            }
            .card .value {
                font-size:25px;
                font-weight:750;
                margin-top:7px
            }
            .card .label {
                font-size:12px;
                color:#728078
            }
            .panel {
                padding:18px;
                margin:14px 0
            }
            .panel h2 {
                font-size:17px;
                margin:0 0 14px
            }
            .rounds {
                display:flex;
                gap:8px;
                flex-wrap:wrap
            }
            .round-button {
                background:#edf4ef;
                color:#264438;
                border:1px solid #dce8df
            }
            .round-button.active {
                background:#1f7557;
                color:#fff
            }
            .toolbar {
                display:flex;
                gap:10px;
                flex-wrap:wrap;
                margin-bottom:13px
            }
            .toolbar select {
                padding:8px 10px;
                border:1px solid #d7e1d9;
                border-radius:9px;
                background:#fff;
                color:#23372e
            }
            .moves {
                display:grid;
                grid-template-columns:repeat(auto-fill,minmax(230px,1fr));
                gap:11px
            }
            .move {
                border:1px solid #e1e9e3;
                border-radius:12px;
                padding:12px;
                min-width:0
            }
            .move h3 {
                margin:0 0 8px;
                font-size:14px
            }
            .move p {
                font-size:12px;
                line-height:1.55;
                margin:3px 0;
                color:#52645b
            }
            .move img {
                width:100%;
                height:220px;
                object-fit:contain;
                background:#f4f6f4;
                border-radius:8px;
                margin-top:8px
            }
            .timeline {
                width:100%;
                height:auto;
                border-radius:9px;
                border:1px solid #e5ebe6
            }
            .status {
                white-space:pre-wrap;
                background:#172b24;
                color:#d9f3e5;
                padding:12px;
                border-radius:10px;
                font:12px/1.5 ui-monospace,monospace;
                max-height:230px;
                overflow:auto
            }
            .pill {
                display:inline-block;
                padding:3px 8px;
                border-radius:99px;
                background:#edf3ef;
                font-size:11px;
                color:#476153
            }
            .pill.ok {
                background:#e2f4e9;
                color:#1c7046
            }
            .pill.no {
                background:#fce9e5;
                color:#a34131
            }
            .empty {
                padding:32px;
                text-align:center;
                color:#718078
            }
            .hidden {
                display:none!important
            }
            .summary-line {
                display:flex;
                gap:9px;
                flex-wrap:wrap;
                font-size:13px;
                color:#52645b
            }
            .subheading {
                margin:20px 0 9px;
                font-size:14px;
                font-weight:700
            }
            @media(max-width:850px) {
                .layout {
                    grid-template-columns:1fr
                }
                .sidebar {
                    padding:16px
                }
                .session-list {
                    display:flex;
                    overflow:auto
                }
                .session {
                    min-width:210px
                }
                .main {
                    padding:18px
                }
                .cards {
                    grid-template-columns:repeat(2,1fr)
                }
                .top {
                    display:block
                }
                .controls {
                    margin-top:12px
                }
            }
        </style>
    </head>
    <body>
        <div class="layout">
            <aside class="sidebar">
                <div class="brand">
                    MemoMove
                </div>
                <div class="subbrand">
                    Sessions d'analyse
                </div>
                <div class="session-list" id="sessions">
                </div>
            </aside>
            <main class="main">
                <div class="top">
                    <div>
                        <h1 id="title">
                            Choisis une session
                        </h1>
                        <div class="muted" id="subtitle">
                            Les captures et analyses disponibles appara&icirc;tront ici.
                        </div>
                    </div>
                    <div class="controls">
                        <label class="check">
                            <input id="gif" type="checkbox"/>
                            G&eacute;n&eacute;rer les GIF
                        </label>
                        <button disabled="" id="analyze">
                            Lancer l'analyse
                        </button>
                        <button id="refresh" style="background:#e5eee8;color:#254437">
                            Actualiser
                        </button>
                    </div>
                </div>
                <div class="hidden" id="content">
                    <section class="cards" id="metrics">
                    </section>
                    <section class="panel">
                        <h2>
                            Manches du jeu
                        </h2>
                        <div class="rounds" id="rounds">
                        </div>
                    </section>
                    <section class="panel">
                        <h2>
                            Statistiques par mouvement
                        </h2>
                        <div class="rounds" id="move-stats">
                        </div>
                    </section>
                    <section class="panel">
                        <h2>
                            Mouvements vid&eacute;o
                        </h2>
                        <div class="toolbar">
                            <select id="round-filter">
                                <option value="all">
                                    Toutes les manches
                                </option>
                            </select>
                            <select id="move-filter">
                                <option value="all">
                                    Tous les mouvements
                                </option>
                            </select>
                            <select id="kind-filter">
                                <option value="all">
                                    Gestes et neutres
                                </option>
                                <option value="active">
                                    Gestes actifs
                                </option>
                                <option value="base">
                                    Neutres / absence
                                </option>
                            </select>
                        </div>
                        <div class="moves" id="moves">
                        </div>
                    </section>
                    <section class="panel">
                        <h2>
                            Frise de la session
                        </h2>
                        <img alt="Frise chronologique" class="timeline hidden" id="timeline"/>
                        <div class="muted" id="no-timeline">
                            Lance l'analyse pour g&eacute;n&eacute;rer la frise.
                        </div>
                    </section>
                    <section class="panel hidden" id="job-panel">
                        <h2>
                            Analyse
                        </h2>
                        <div class="muted" id="job-status">
                        </div>
                        <pre class="status" id="job-output"></pre>
                    </section>
                </div>
                <div class="empty" id="empty">
                    S&eacute;lectionne une session dans la colonne de gauche.
                </div>
            </main>
        </div>
        <script>
        const $ = id => document.getElementById(id);
        let selected = null;
        let sessionData = null;
        let segments = [];
        let jobTimer = null;

        const moveNames = {
            1: 'Marche avant',
            2: 'Marche arrière',
            3: 'Pas à droite',
            4: 'Pas à gauche',
            5: 'Bras gauche levé',
            6: 'Bras droit levé',
            7: 'Deux bras levés'
        };

        function esc(s) {
            return String(s ?? '').replace(/[&<>"']/g, c => ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#39;'
            }[c]));
        }

        async function api(url, opts) {
            const r = await fetch(url, opts);
            const d = await r.json();

            if (!r.ok) {
                throw Error(d.error || r.statusText);
            }

            return d;
        }

        async function loadSessions() {
            const data = await api('/api/sessions');

            $('sessions').innerHTML = data.sessions.map(s => `
                <button class="session ${selected === s.name ? 'selected' : ''}" data-name="${esc(s.name)}">
                    ${esc(s.name)}
                    <small>${s.motion_count} frames · ${s.has_analysis ? 'analyse disponible' : 'à analyser'}</small>
                </button>
            `).join('') || '<div class="muted">Aucune session trouvée.</div>';

            document.querySelectorAll('.session').forEach(b => {
                b.onclick = () => selectSession(b.dataset.name);
            });

            if (selected && !data.sessions.some(s => s.name === selected)) {
                selected = null;
                sessionData = null;
                render();
            }
        }

        async function selectSession(name) {
            selected = name;
            await loadSessions();

            $('title').textContent = name;
            $('subtitle').textContent = 'Chargement…';
            $('analyze').disabled = false;

            try {
                sessionData = await api('/api/session/' + encodeURIComponent(name));
                segments = sessionData.segments || [];

                $('subtitle').textContent = `${sessionData.motion_count} frames de mouvement · ${sessionData.pose_count} frames de pose`;
                $('content').classList.remove('hidden');
                $('empty').classList.add('hidden');
                render();
            } catch (e) {
                $('subtitle').textContent = e.message;
            }
        }

        function render() {
            if (!sessionData) {
                return;
            }

            const a = sessionData.analysis || {};
            const rate = a.success_rate == null ? '—' : `${Math.round(a.success_rate * 100)}%`;
            const values = [
                ['Manches réussies', `${a.successful_attempt_count ?? 0}/${a.completed_attempt_count ?? 0}`],
                ['Taux de réussite', rate],
                ['Reprises', a.replay_event_count ?? 0],
                ['Temps de réaction moyen', a.mean_reaction_time_s == null ? '—' : `${a.mean_reaction_time_s.toFixed(2)} s`]
            ];

            $('metrics').innerHTML = values.map(([label, value]) => `
                <div class="card">
                    <div class="label">${esc(label)}</div>
                    <div class="value">${esc(value)}</div>
                </div>
            `).join('');

            const rounds = a.attempts || [];
            $('rounds').innerHTML = rounds.length
                ? rounds.map((r, i) => `
                    <div class="move">
                        <button class="round-button" data-index="${i}">
                            Manche ${r.round} · essai ${Number(r.replay_count || 0) + 1} · ${r.correct === true ? 'réussie' : r.correct === false ? 'échouée' : 'en cours'}
                        </button>
                        <p>Attendu : ${esc((r.expected_sequence || []).map(x => moveNames[x] || x).join(' → '))}</p>
                        <p>Validé : ${esc((r.player_input || []).map(x => moveNames[x] || x).join(' → ') || '—')}</p>
                        <p>Vidéo brute : ${esc((r.detected_motion_sequence || []).map(x => moveNames[x] || x).join(' → ') || '—')}</p>
                    </div>
                `).join('')
                : '<span class="muted">Pas de résultats de jeu.</span>';

            document.querySelectorAll('.round-button').forEach(b => {
                b.onclick = () => {
                    $('round-filter').value = b.dataset.index;
                    renderMoves();
                };
            });

            const rf = $('round-filter');
            const old = rf.value;

            rf.innerHTML = '<option value="all">Toutes les manches</option>' + rounds.map((r, i) => `
                <option value="${i}">Manche ${r.round} · essai ${Number(r.replay_count || 0) + 1}</option>
            `).join('');

            if ([...rf.options].some(o => o.value === old)) {
                rf.value = old;
            }

            const ids = [...new Set(segments.flatMap(s => {
                const state = s.state || {};
                const id = state.dynamic_event === 'PAS_DROIT' ? 3
                    : state.dynamic_event === 'PAS_GAUCHE' ? 4
                    : state.walk === 'MARCHE_AVANT' ? 1
                    : state.walk === 'MARCHE_ARRIERE' ? 2
                    : ({
                        'BRAS_GAUCHE_LEVE': 5,
                        'BRAS_DROIT_LEVE': 6,
                        'DEUX_BRAS_LEVES': 7
                    }[state.posture]);

                return id ? [id] : [];
            }))].sort((x, y) => x - y);

            const mf = $('move-filter');
            const oldMove = mf.value;

            mf.innerHTML = '<option value="all">Tous les mouvements</option>' + ids.map(id => `
                <option value="${id}">${id} · ${moveNames[id]}</option>
            `).join('');

            if ([...mf.options].some(o => o.value === oldMove)) {
                mf.value = oldMove;
            }

            const moveStats = Object.entries(a.moves || {});
            $('move-stats').innerHTML = moveStats.length
                ? moveStats.map(([id, m]) => `
                    <div class="move">
                        <h3>${esc(moveNames[id] || `Mouvement ${id}`)}</h3>
                        <p>${m.detected} détections · ${m.correct} acceptées · ${m.wrong} refusées</p>
                        <p>Taux d'acceptation : ${m.accuracy == null ? '—' : `${Math.round(m.accuracy * 100)}%`}</p>
                    </div>
                `).join('')
                : '<span class="muted">Aucune statistique de mouvement disponible.</span>';

            const timeline = $('timeline');
            const timelineUrl = `/media?session=${encodeURIComponent(selected)}&file=timeline.png`;

            if (sessionData.has_timeline) {
                timeline.src = timelineUrl;
                timeline.classList.remove('hidden');
                $('no-timeline').classList.add('hidden');
            } else {
                timeline.classList.add('hidden');
                $('no-timeline').classList.remove('hidden');
            }

            renderMoves();
        }

        function renderMoves() {
            if (!sessionData) {
                return;
            }

            const rounds = sessionData.analysis?.attempts || [];
            const roundValue = $('round-filter').value;
            const attempt = roundValue === 'all' ? null : rounds[Number(roundValue)];
            const wantedRound = attempt ? attempt.round : null;
            const attemptStart = attempt?.start_elapsed_s;
            const attemptEnd = attempt?.end_elapsed_s;
            const moveFilter = $('move-filter').value;
            const kind = $('kind-filter').value;

            const shown = segments.filter(s => {
                if (wantedRound !== null) {
                    if (s.game_round !== wantedRound) {
                        return false;
                    }

                    if (attemptStart != null && s.core_start_elapsed_s < attemptStart - 0.01) {
                        return false;
                    }

                    if (attemptEnd != null && s.core_start_elapsed_s > attemptEnd + 0.01) {
                        return false;
                    }
                }

                if (kind === 'active' && !s.is_active_gesture) {
                    return false;
                }

                if (kind === 'base' && s.is_active_gesture) {
                    return false;
                }

                if (moveFilter !== 'all') {
                    const st = s.state || {};
                    const id = st.dynamic_event === 'PAS_DROIT' ? 3
                        : st.dynamic_event === 'PAS_GAUCHE' ? 4
                        : st.walk === 'MARCHE_AVANT' ? 1
                        : st.walk === 'MARCHE_ARRIERE' ? 2
                        : ({
                            'BRAS_GAUCHE_LEVE': 5,
                            'BRAS_DROIT_LEVE': 6,
                            'DEUX_BRAS_LEVES': 7
                        }[st.posture]);

                    if (Number(moveFilter) !== id) {
                        return false;
                    }
                }

                return true;
            });

            $('moves').innerHTML = shown.length
                ? shown.map(s => {
                    const state = s.state || {};
                    const moveId = state.dynamic_event === 'PAS_DROIT' ? 3
                        : state.dynamic_event === 'PAS_GAUCHE' ? 4
                        : state.walk === 'MARCHE_AVANT' ? 1
                        : state.walk === 'MARCHE_ARRIERE' ? 2
                        : ({
                            'BRAS_GAUCHE_LEVE': 5,
                            'BRAS_DROIT_LEVE': 6,
                            'DEUX_BRAS_LEVES': 7
                        }[state.posture]);
                    const image = `/media?session=${encodeURIComponent(selected)}&file=segment_${String(s.segment_id).padStart(2, '0')}_skeleton.png`;
                    const gif = `/media?session=${encodeURIComponent(selected)}&file=segment_${String(s.segment_id).padStart(2, '0')}_replay.gif`;
                    const gameEvent = s.game_event
                        ? `Jeu : ${s.game_event} · détecté ${moveNames[s.game_detected_move] || s.game_detected_move} · attendu ${moveNames[s.game_expected_move] || s.game_expected_move}`
                        : '';

                    return `
                        <article class="move">
                            <h3>#${s.segment_id} · ${esc(moveId ? moveNames[moveId] : s.state_label)}</h3>
                            <p>${s.is_active_gesture ? 'Geste actif' : 'Neutre / base'} · manche ${s.game_round ?? '—'} · noyau ${Number(s.core_duration_s).toFixed(2)} s</p>
                            <p>${Number(s.core_start_elapsed_s).toFixed(2)} → ${Number(s.core_end_elapsed_s).toFixed(2)} s · confiance ${Number(s.mean_confidence).toFixed(2)}</p>
                            <p>${esc(s.state_label)}</p>
                            ${gameEvent ? `<p>${esc(gameEvent)}</p>` : ''}
                            ${s.has_skeleton ? `<img loading="lazy" src="${image}" alt="Squelette du mouvement ${s.segment_id}">` : ''}
                            ${s.has_gif ? `
                                <details>
                                    <summary>Voir l'animation</summary>
                                    <img loading="lazy" src="${gif}" alt="Animation du mouvement ${s.segment_id}">
                                </details>
                            ` : ''}
                        </article>
                    `;
                }).join('')
                : '<div class="muted">Aucun mouvement ne correspond aux filtres.</div>';
        }

        async function runAnalysis() {
            if (!selected) {
                return;
            }

            $('analyze').disabled = true;
            $('job-panel').classList.remove('hidden');
            $('job-status').textContent = 'Démarrage…';
            $('job-output').textContent = '';

            try {
                const job = await api('/api/analyze', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        session: selected,
                        gif: $('gif').checked
                    })
                });

                pollJob(job.id);
            } catch (e) {
                $('job-status').textContent = e.message;
                $('analyze').disabled = false;
            }
        }

        async function pollJob(id) {
            try {
                const j = await api('/api/jobs/' + id);

                $('job-status').textContent = j.status === 'running'
                    ? 'Analyse en cours…'
                    : j.status === 'done'
                        ? 'Analyse terminée.'
                        : `Échec (code ${j.returncode})`;
                $('job-output').textContent = j.output || '';
                $('job-output').scrollTop = $('job-output').scrollHeight;

                if (j.status !== 'running') {
                    $('analyze').disabled = false;

                    if (j.status === 'done') {
                        await loadSessions();
                        await selectSession(selected);
                    }

                    return;
                }

                jobTimer = setTimeout(() => pollJob(id), 900);
            } catch (e) {
                $('job-status').textContent = e.message;
                $('analyze').disabled = false;
            }
        }

        $('analyze').onclick = runAnalysis;
        $('refresh').onclick = loadSessions;
        ['round-filter', 'move-filter', 'kind-filter'].forEach(id => {
            $(id).onchange = renderMoves;
        });

        loadSessions();</script>
    </body>
</html>
'''


def _session_path(name):
    if not SESSION_PATTERN.fullmatch(name):
        raise ValueError("Nom de session invalide")
    path = (LOGS_DIR / name).resolve()
    if path.parent != LOGS_DIR.resolve() or not path.is_dir():
        raise ValueError("Session introuvable")
    return path


def _read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _line_count(path):
    try:
        with path.open("r", encoding="utf-8") as source:
            return sum(1 for line in source if line.strip())
    except OSError:
        return 0


def _sessions():
    sessions = []
    if not LOGS_DIR.exists():
        return sessions
    for path in LOGS_DIR.iterdir():
        if not path.is_dir() or not SESSION_PATTERN.fullmatch(path.name):
            continue
        processed = path / "processed"
        analysis = _read_json(processed / "game_analysis.json", {})
        sessions.append({
            "name": path.name,
            "motion_count": _line_count(path / "detected_motion.jsonl"),
            "pose_count": _line_count(path / "pose_keypoints.jsonl"),
            "has_analysis": (processed / "grouped_movements.json").is_file(),
            "successful_attempt_count": analysis.get("successful_attempt_count", 0),
        })
    return sorted(sessions, key=lambda item: item["name"], reverse=True)


def _session_details(name):
    path = _session_path(name)
    processed = path / "processed"
    grouped = _read_json(processed / "grouped_movements.json", {})
    analysis = _read_json(processed / "game_analysis.json", {})
    game_segment_details = {}
    for attempt in analysis.get("attempts", []):
        for detail in attempt.get("detected_segments", []):
            game_segment_details[detail.get("segment_id")] = detail
    segments = []
    for raw in grouped.get("segments", []):
        segment = {k: v for k, v in raw.items() if k != "frames"}
        segment.update({
            key: value
            for key, value in game_segment_details.get(raw.get("segment_id"), {}).items()
            if key in ("game_event", "game_detected_move", "game_expected_move")
        })
        segment["has_skeleton"] = (processed / f"segment_{int(raw.get('segment_id', 0)):02d}_skeleton.png").is_file()
        segment["has_gif"] = (processed / f"segment_{int(raw.get('segment_id', 0)):02d}_replay.gif").is_file()
        segments.append(segment)
    return {
        "motion_count": _line_count(path / "detected_motion.jsonl"),
        "pose_count": _line_count(path / "pose_keypoints.jsonl"),
        "analysis": analysis,
        "segments": segments,
        "has_timeline": (processed / "timeline.png").is_file(),
    }


def _run_processor(job_id, session_path, options):
    command = [
        sys.executable, str(PROCESSOR),
        "--session-dir", str(session_path),
        "--pre-margin", str(options["pre_margin"]),
        "--post-margin", str(options["post_margin"]),
        "--max-overlap", str(options["max_overlap"]),
        "--min-movement-duration", str(options["min_duration"]),
    ]
    if options["gif"]:
        command.append("--gif")
    try:
        process = subprocess.Popen(
            command,
            cwd=str(BASE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        with JOBS_LOCK:
            JOBS[job_id]["process"] = process
        output = []
        for line in process.stdout:
            output.append(line.rstrip())
            if len(output) > 250:
                output.pop(0)
            with JOBS_LOCK:
                JOBS[job_id]["output"] = "\n".join(output)
        returncode = process.wait()
        with JOBS_LOCK:
            JOBS[job_id].update({
                "status": "done" if returncode == 0 else "failed",
                "returncode": returncode,
                "output": "\n".join(output),
            })
    except Exception as exc:
        with JOBS_LOCK:
            JOBS[job_id].update({"status": "failed", "returncode": -1, "output": str(exc)})


class DashboardHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"[dashboard] {self.address_string()} - {fmt % args}")

    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/api/sessions":
            self._json({"sessions": _sessions()})
            return
        if parsed.path.startswith("/api/session/"):
            try:
                self._json(_session_details(unquote(parsed.path.rsplit("/", 1)[-1])))
            except ValueError as exc:
                self._json({"error": str(exc)}, 404)
            return
        if parsed.path.startswith("/api/jobs/"):
            job_id = parsed.path.rsplit("/", 1)[-1]
            with JOBS_LOCK:
                job = JOBS.get(job_id)
                if job:
                    result = {k: v for k, v in job.items() if k != "process"}
                else:
                    result = None
            self._json(result or {"error": "Analyse introuvable"}, 404 if result is None else 200)
            return
        if parsed.path == "/media":
            query = parse_qs(parsed.query)
            try:
                session_path = _session_path(query.get("session", [""])[0])
                filename = query.get("file", [""])[0]
                if filename != "timeline.png" and not re.fullmatch(
                    r"segment_\d+_(?:skeleton\.png|replay\.gif)", filename
                ):
                    raise ValueError("Fichier de visualisation invalide")
                media = (session_path / "processed" / filename).resolve()
                if media.parent != (session_path / "processed").resolve() or not media.is_file():
                    raise ValueError("Fichier de visualisation introuvable")
                payload = media.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.guess_type(media.name)[0] or "application/octet-stream")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
            except ValueError as exc:
                self._json({"error": str(exc)}, 404)
            return
        self._json({"error": "Route inconnue"}, 404)

    def do_POST(self):
        if urlparse(self.path).path != "/api/analyze":
            self._json({"error": "Route inconnue"}, 404)
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 4096)
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            session_path = _session_path(payload.get("session", ""))
            options = {
                "gif": bool(payload.get("gif", False)),
                "pre_margin": float(payload.get("pre_margin", 0.4)),
                "post_margin": float(payload.get("post_margin", 0.4)),
                "max_overlap": float(payload.get("max_overlap", 0.1)),
                "min_duration": float(payload.get("min_duration", 0.35)),
            }
            if any(not 0 <= options[key] <= 10 for key in ("pre_margin", "post_margin", "max_overlap", "min_duration")):
                raise ValueError("Les durées doivent être comprises entre 0 et 10 secondes")
            with JOBS_LOCK:
                running = any(job["status"] == "running" for job in JOBS.values())
                if running:
                    self._json({"error": "Une analyse est déjà en cours"}, 409)
                    return
                job_id = uuid.uuid4().hex
                JOBS[job_id] = {"status": "running", "returncode": None, "output": ""}
            threading.Thread(
                target=_run_processor,
                args=(job_id, session_path, options),
                daemon=True,
            ).start()
            self._json({"id": job_id}, 202)
        except (ValueError, json.JSONDecodeError, TypeError) as exc:
            self._json({"error": str(exc)}, 400)


def main():
    parser = argparse.ArgumentParser(description="Interface locale d'analyse des sessions MemoMove")
    parser.add_argument("--host", default="127.0.0.1", help="Adresse d'écoute (défaut : 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port HTTP (défaut : 8765)")
    args = parser.parse_args()
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((args.host, args.port), DashboardHandler)
    print(f"MemoMove Dashboard disponible sur http://{args.host}:{args.port}")
    print("Arrête le serveur avec Ctrl+C.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nArrêt du dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
