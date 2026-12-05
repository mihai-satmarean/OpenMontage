# OpenMontage as production supervisor: feasibility and opportunity study

Date: 5 Dec 2026. Branch: `feat/supervisor-study`. Base: `main` at 2e003e6. Upstream `origin/main` was fetched read-only and is at ba0f204, one commit ahead (`fix(video_compose): isolate props for concurrent Remotion renders (#1000)`), which does not touch supervision. Nothing was pushed.

Question from Mihai: can OpenMontage act as the production supervisor for our AI films (shot status, approval gates, QC gates, refusing assembly until shots are approved), and what would we have to add?

Paths below are relative to this checkout unless they start with `/`. Our own files are given as full absolute paths in section 9.

## 1. Verdict

- **Feasible.** OpenMontage already has the skeleton: stage checkpoints with a code-enforced human-approval rule, a reviewer protocol, a decision log, and composition and audio tools. It has no shot-level state, no approval bound to a file hash, no prop or dissolve gate, and no loudness check after the AAC encode.
- **Build the supervisor as a thin layer we own** (a shot store, approval records, gate scripts, and a build step that refuses to assemble). Call it from OpenMontage's stages where it helps, but do not rely on the agent to honour it: the refusal must live in the build script.
- **Effort:** about 14.5 developer-days for the core (work items W1 to W10 in section 7), plus about 4 days optional for Kitsu and OpenRV hooks.
- **Upstream:** the repo accepts focused, tested contributions (CONTRIBUTING.md says no CLA; the CLA bot on PR 241 asked for one, see section 8b.3). Two open upstream PRs overlap this area (978, 981). Recommendation in section 8: build on our fork branch, prove it on the Congo film, then offer a small generic module upstream.

## 2. What was read

- OpenMontage: `AGENTS.md`, `CLAUDE.md`, `docs/ARCHITECTURE.md`, `lib/checkpoint.py` (approval and gate code), `lib/events.py`, `skills/meta/checkpoint-protocol.md`, `skills/meta/reviewer.md` (headings and steps), `pipeline_defs/cinematic.yaml` (stage gates), `config.yaml`, `.env.example` (key names only), `tools/analysis/visual_qa.py`, `tools/audio/audio_mixer.py` (loudness path), `tools/video/video_compose.py` and `tools/video/hyperframes_compose.py` (runtime calls), `tools/_comfyui/` (local adapter), `backlot/server.py` (routes), `schemas/artifacts/decision_log.schema.json`, `remotion-composer/package.json`.
- Upstream (GitHub, read-only): issue and PR search for review, QC, approval, supervision and checkpoint; the full body of PR 978 (`cut_check`) and its file list; the file list of PR 981 (script supervisor); CONTRIBUTING.md and docs/PR_REVIEW_GUIDE.md.
- Our method: `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/PRODUCTION-SUPERVISION.md`, `AGENT-PIPELINE.md`, `EDITING.md`, `AI-VIDEO-PROPS-QA.md`.
- Our scripts: `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-connected/videos/2026-12-12-connected-congo/scripts/` (`edit_cc.py`, `mix_cc.py`, `gate_sheets_cc.py`, `emblem_on_shield.py`, `official_shield_cc.py`, `wait_gpu_cc.sh`, `voice_cc.py`) and the prop-count tools in `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi/brand/scripts/prop_count.py` and `.../brand/prop_count/gate/prop_count_gate.py`.
- Not read in full: the 35 KB supervision doc's sources, the Congo README, and the Remotion composer internals. Vendor prices for frontier vision APIs were not read in this round (section 6, option c).

## 3. What OpenMontage already has for supervision

| Capability | Where | What it does | Limit for us |
|---|---|---|---|
| Stage checkpoints (JSON) | `lib/checkpoint.py`, `write_checkpoint()` | Writes status `pending`, `in_progress`, `awaiting_human`, `completed`, `failed` per stage, with artifacts, cost snapshot and review block | Stage level only. Nothing per shot. |
| Human-approval gate in code | `lib/checkpoint.py`, `write_checkpoint()` | Raises `CheckpointValidationError` ("GATE VIOLATION") if a gated stage is written `completed` without `human_approved=True`. The gate comes from `human_approval_default` in the manifest. | `human_approved` is a boolean the calling agent passes. Nothing checks that a human said yes, and no hash of the approved file is recorded. |
| Predecessor check | `lib/checkpoint.py`, `_enforce_stage_prerequisites()`, called from `write_checkpoint()` at line 516 | Refuses to advance when an earlier gated stage is not complete and approved | Stage order only. Covers upstream issue 414, which is closed. |
| Manifest gates | `pipeline_defs/cinematic.yaml` | `human_approval_default: true` on proposal, script, scene_plan, assets and publish; false on research, edit and compose | Edit and compose, where our cut and mix gates belong, are not gated in the cinematic manifest. |
| Checkpoint protocol text | `skills/meta/checkpoint-protocol.md`, Step 5 | Write `awaiting_human`, present a summary, end the turn, continue only after the user's reply. "Approval is per-gate." | A text rule for the agent. The code only enforces the flag. |
| Reviewer skill | `skills/meta/reviewer.md` | Stage-specific review (edit, compose, publish), decision log review, final self-review, with severity and a decision in each round | Written by a model in the same session that made the work. This is the "agent approves its own output" case our rule forbids. |
| Decision log | `schemas/artifacts/decision_log.schema.json` | Append-only record with categories, including `approval_policy` (line 44 of the schema) | Good place for approval records. Upstream issue 591 still shows open in search, but the enum in this checkout already has the value. |
| Frame extraction for review | `tools/analysis/visual_qa.py`, `_review()` | Extracts five frames: 1 s, 25 %, 50 %, 75 % and end minus 1 s | Sampling. Our rule is every frame at zoom. |
| Frame sampler | `tools/analysis/frame_sampler.py` | Interval, count or timestamp extraction | No zoom, no crops, no contact sheets for every frame. |
| Loudness in mix | `tools/audio/audio_mixer.py`, `_loudnorm_filter()` | `loudnorm=I=-16:LRA=11:TP=-1.5` inside the mix graph | One pass, before the AAC encode. Nothing measures the delivered file. Our EDITING.md records that loudnorm missed the target on our films. |
| Caption and picture composition | `tools/video/video_compose.py`, `hyperframes_compose.py`, `remotion_caption_burn.py` | Remotion, HyperFrames and FFmpeg compose paths; word captions | Remotion and HyperFrames call `npx` (see section 4). |
| Local generation adapter | `tools/_comfyui/client.py`, `comfyui_video.py`, `comfyui_image.py`, `comfyui_music.py`; `VIDEO_GEN_LOCAL_ENABLED`, `COMFYUI_SERVER_URL` in `.env.example` | Local ComfyUI video, image and music generation through selectors | Not our H3 Ref2VA workflow. Would need a workflow adapter for our takes. |
| Cost tracker | `tools/cost_tracker.py` | Estimate, reserve, reconcile, cap mode | Not constructed anywhere in `lib/`, `tools/`, `pipeline_defs/` or `scripts/` (grep, this checkout). Upstream issue 723 reports the same. `config.yaml` budget is inert. |
| Backlot board | `backlot/server.py` | FastAPI and SSE, read-only | The server has no POST, PUT, PATCH or DELETE routes. Approval cannot be given in the board; it is only written by the agent. |
| LLM provider setting | `config.yaml` (`llm.provider`), `lib/config_model.py` | Lists ollama and others | No code path under `lib/` or `tools/` uses ollama (grep). Treat as a stub. |

Summary: OpenMontage gives us stage-level gate enforcement and a good place to record decisions. It does not give us a shot ledger, approval bound to hashes, or any gate on the picture or sound that our films failed on.

## 4. Gaps against our method

Our rules are in `PRODUCTION-SUPERVISION.md` (sections 1 to 7) and `AI-VIDEO-PROPS-QA.md` (section 2).

| Our rule | OpenMontage today | Gap |
|---|---|---|
| Shot is the unit of control, one status each (TODO, GEN, QC, REVIEW, RETAKE, APPROVED, LOCKED, FINAL) | Stage status only | Missing: shot store, status transitions |
| Nothing assembled before every shot is APPROVED; build refuses | `write_checkpoint` checks stage order, not shots. `video_compose` and `audio_mixer` do not read any shot status | Missing: refusal in the build step |
| Only a human approves; the maker never approves | `human_approved` is a boolean the agent writes | Missing: approval written only by a human-run command, bound to a file SHA-256 |
| Every frame of a prop shot checked at zoom, in 16:9 and 9:16, record zoom and frame range | Five sampled frames (`visual_qa`) | Missing: per-frame contact sheets at fixed zoom, frame range in the record |
| Prop count and rear-shield flags (OWLv2, rim check, Qwen crops) | None | Missing: `prop_count.py` integration (lives in gardien-anssi) |
| Dissolve check on every cut; hard cuts between Guardian shots | None. Scene detection (`cut_check`, PR 978) may miss soft dissolves, as its own description says | Missing: dissolve check tied to shot tags |
| 9:16 safe box: Meta's 14 % top, 35 % bottom, 6 % sides, drawn on the preview | `auto_reframe` exists, no safe-box overlay | Missing: overlay and check |
| Voice id is the approved one; mix refuses others | `mix_cc.py` reads pre-made `prod/audio/vo/*.mp3` with no id check (verified in this study). `voice_cc.py` also has no id check. The only id check is in `voice_pace_cc.py`, lines 137-139 (SHA-256 against the approved id). OpenMontage has no voice-id lock. | Missing in both. Our doc `PRODUCTION-SUPERVISION.md` section 4.5 says the mix refuses other ids. That is not true of `mix_cc.py` and must be corrected (section 9). |
| Loudness and true peak measured after AAC encode, on the delivered file, tolerance and per-segment check | Loudnorm before encode, no post-encode measurement | Missing: post-encode gate (cut_check PR 978 would give this) |
| No dependency on `npx` (version pinning, no latest) | `hyperframes_compose.py` lists `cmd:npx` and `npx hyperframes`; `video_compose.py` line 1070 runs `npx remotion render`; `remotion-composer/package.json` uses caret ranges (`^4.0.484`) | Violates our rule. We use FFmpeg for our films, and pin any Node tool if we use it. |
| Cost and budget caps | Not wired (issue 723) | Our film budgets are tracked by hand in the ticket for now |
| Provider routing to our hardware first (Dell4, Mac) | ComfyUI adapter and selectors; no local-first preference visible in the code we read | Needs a routing rule for our endpoints as parameters, not hardcoded hosts |
| Versions never overwritten; hash recorded | Checkpoints are archived to `history/` on supersede (checkpoint-protocol Step 5). No file hash | Missing: hash per delivered file in the shot record |

## 5. Design: a "supervisor" stage

### 5.1 Principles

- The gates are plain Python (uv, pinned), run from a shell. They need no LLM. An agent may run them, a person may run them, and a different tool may run them.
- A check can flag or pass a number. Only a human approval command writes APPROVED.
- The build refuses. A script that assembles the cut reads the shot store and stops on the first shot that is not approved for the file it is about to use.
- The store is in the film folder, as text, so it lives in git.

### 5.2 State store

Two files in the film folder, for example `<film>/supervisor/`:

- `shots.csv` (current state, one row per shot and format): `shot_id, scene, format, guardian_in_shot, take_id, seed, take_file, take_sha256, version, status, flags, flag_frames, zoom_checked, frames_checked, note`.
- `approvals.jsonl` (append-only, one JSON line per human decision): `shot_id, version, format, file_sha256, verdict (APPROVED or RETAKE), zoom, frame_range, approver, time, note`.

Status values: TODO, GEN, QC, REVIEW, RETAKE, APPROVED, LOCKED, FINAL (as in `PRODUCTION-SUPERVISION.md` section 3.1). Only `supervise approve` writes `APPROVED` and only with a matching `file_sha256`. An agent may write GEN, QC, REVIEW and RETAKE (the flag commands), never APPROVED.

Kitsu uses five statuses (TODO, Work In Progress, Waiting For Approval, Retake, Done). Our superset maps to them one to one in section 6 option (b).

### 5.3 Commands (proposed)

- `supervise init <film>`: creates `shots.csv` from `shots.json` and the picks file.
- `supervise flag <film>`: runs `prop_count.py detect` and `flag` and the dissolve check on the take files; writes flags and frame ranges; moves GEN to QC. Never changes APPROVED.
- `supervise sheets <film> --fmt 16,9`: writes every-frame zoom sheets (fixed crop around the prop box, 100 %) and the 9:16 safe-box previews. Moves QC to REVIEW.
- `supervise approve <film> <shot> --verdict APPROVED|RETAKE --zoom 100 --frames 0-191 --approver mihai`: run by Mihai in his terminal. Appends to `approvals.jsonl` and updates `shots.csv`. Not in any agent's tool list.
- `supervise assemble <film> --cut picture|final`: reads `shots.csv` and `approvals.jsonl`; refuses unless every shot in the list is APPROVED for the `file_sha256` of the take file it would use, and for the same version. On refusal it prints the list. On success it writes `cut-lock.md` with the hashes and calls the cut script.
- `supervise check-sound <film>`: voice id lock (the id is read from the approved `voice.json`, never typed), text match (Whisper), music without vocals, loudness and true peak on the mix.
- `supervise check-delivery <film>`: post-encode loudness, true peak, ffprobe duration and frame count, SHA-256 of the delivered file into `delivery.md`.

### 5.4 Gates G0 to G5 mapped to OpenMontage stages

| Gate (ours) | OpenMontage stage | Enforcement |
|---|---|---|
| G0 Brief and bible | `proposal`, `script`, `scene_plan` (already `human_approval_default: true`) | Manifest, plus `supervise init` requires the bible gate result |
| G1 Shot approved | `assets` (already gated) | Per-shot `approvals.jsonl` entries; flags and sheets before REVIEW |
| G2 Picture lock | `edit` (not gated in cinematic.yaml, `false`) | Our fork sets `human_approval_default: true` for `edit`; `supervise assemble` refuses otherwise |
| G3 Sound approved | No sound stage in cinematic.yaml; sound sits in `compose` | Our fork adds a `sound` stage with the gate; `check-sound` |
| G4 Final QC | `compose` (not gated, `false`) | Our fork sets true; `check-delivery` |
| G5 Delivery and labels | `publish` (already gated) | Manifest; AI-disclosure decision in `delivery.md` (Mihai only) |

Note on the manifest: `checkpoint-protocol.md` says the manifest is the binding source for gates. The gates G2 to G4 are therefore set in our fork's manifest, not only in the scripts, so the code path and the scripts agree.

### 5.5 Checks, with the measured limits from our own tests

- Prop count and rear-shield flags: OWLv2 base, revision `cfd3195ba4ea9592eec887ded089f4c08eff231d` (our pin), score 0.2, two or more shield boxes. Measured recall 99.4 % with 40.3 % false alarms, so it is a pre-filter that flags candidate frames. Qwen3.6-27B on a crop: 55.7 % recall, 1.3 % false alarms. Qwen3-VL-8B: 0 % on the rear-shield defect. No checker clears a frame.
- Dissolve check (`prop_count_gate.py`, mean difference 3.0, run of 3): 32.5 % recall on the rear shield, 88.9 % on cross-fade ghosts, 14.6 % false alarms. Used only on cuts.
- Every-frame zoom sheets: generated for every frame of every shot with a shield, at 100 % on the prop and 200 % on the emblem rim, both formats. The human clears them.
- 9:16 safe box: Meta's image-ad figures (14 % top, 35 % bottom, 6 % sides), drawn on the 9:16 preview. Logo, emblem and face must sit inside. Our doc marks these as a conservative proposal, not a verified platform spec.
- Post-encode loudness: integrated -16 LUFS (tolerance plus or minus 1 LU, our proposal), true peak at most -1.5 dBTP, measured on the delivered file. Per-segment plus or minus 2 LU.
- Hard cuts: the `edit` step refuses any xfade longer than one frame between two shots tagged `guardian_in_shot=yes`.

### 5.6 Optional hooks

- **Kitsu** (self-hosted, open): status sync for the shot list, with the statuses above. Only if more than one film runs at a time.
- **OpenRV** (open, ASWF): side-by-side and zoom for the REVIEW list, so the human does not need our sheets for the picture check. Not tested on our files (our doc, section 9).
- **Frame.io** (commercial): only if a client has to comment in a browser. Not in the core.

### 5.7 Team proposal (who reads, who writes, which model, where it runs)

Proposal only. Build on Mihai's go.

- **Coordinator**: an agent session in OpenMontage (any agent that can run commands). It runs the flag and sheet commands and writes the status table. It cannot approve.
- **Gate scripts**: `supervise` (Python, uv, pinned), on the Mac or on Dell4 CPU. No LLM.
- **Flaggers**: OWLv2 on the Dell4 GPU (open, pinned); optional Qwen3.6-27B and Qwen3-VL-8B on Dell4 for crop questions, as hints only, never as a gate.
- **Approver**: Mihai, from his terminal. He is the only writer of `approvals.jsonl`.
- **Storage**: film folder in the gardien repo; media on Dell4 `/export/avatar-rnd/...`, seen on the Mac through `/Volumes/avatar-rnd/`. Dell4 is volatile, so every host and path is a parameter.

## 6. Options, in Mihai's order: (a) own and local, (b) open source, (c) commercial

Anthropic is one option among several here, not the default. Nothing in this study needs a particular vendor.

### (a) What we already run or can run

- **ffmpeg and ffprobe** (on the Mac and Dell4). Cost: none. Needs: installed binaries. Cannot: judge a frame. Switch away: already ours.
- **uv and Python scripts** (`prop_count.py`, `prop_sheet.py`, `gate_sheets_cc.py`, `edit_cc.py`, `mix_cc.py`). Cost: none. Needs: Python 3.11+, pinned versions. Cannot: approve anything. Switch away: plain files.
- **OWLv2** on Dell4 GPU, **Qwen3.6-27B** on Dell4 (under `/mnt/beegfs/models`, per `AI-VIDEO-PROPS-QA.md` section 5), **Qwen3-VL-8B** on Dell4 (location not checked in this study), **SAM 2** for masks. Cost: GPU time and the lock protocol (`wait_gpu_cc.sh`). Cannot: clear a frame (section 5.5). Switch away: any other local vision model with a crop prompt, measured with the same bake-off set.
- **Piper** (local TTS, fallback only). Cannot: be the approved Guardian voice unless it passes the voice check.
- **OpenMontage's ComfyUI adapter** (`tools/_comfyui/`) for generation on a local ComfyUI server (`COMFYUI_SERVER_URL`). Cost: GPU. Cannot: run our H3 Ref2VA workflow without a new workflow file.

### (b) Open source and self-hostable

- **Kitsu** (CGWire): tracker with Waiting For Approval and Retake statuses. Cost: a server. Needs: a database and an HTTP host. Cannot: enforce hashes. Switch away: the CSV store is the source; Kitsu only mirrors it.
- **OpenRV** (Academy Software Foundation): playback and review, side by side. Platforms per its repository (macOS, Windows, Rocky Linux). Cannot: check frames by itself. Switch away: ffplay at 100 %.
- **DJV**: free player with A/B comparison; annotation reported in one article, so test before relying on it.
- **QCTools** (BAVC): signal statistics from ffmpeg. Cannot: decide. Switch away: ffmpeg filters, which we already run.
- **MediaConch**: file conformance. Switch away: ffprobe.
- **cut_check** (upstream PR 978, not merged): measured background jumps at cuts, clicks, silences, black and freeze, shot sync against source, loudness and true peak. Cost: none; it uses ffmpeg. Needs: ffmpeg. Cannot: judge intent. Switch away: our own `supervise check-delivery`, the same measurements.
- **SAM 2**: masks. Licence to check before any client use (our doc, section 9).
- **MiniMax-Remover**: clean plates; weights CC BY-NC 4.0. Noted, not used as a filter (licence rule, 1 Dec 2026). Check before a release.

### (c) Commercial, several vendors

- **Frame.io** (Adobe): Free, Pro 15 USD per member per month, Team 25 USD (prices read in the earlier round, recorded in `PRODUCTION-SUPERVISION.md` section 6.1). Data residency not stated. Read the privacy terms before uploading client material.
- **Autodesk Flow Production Tracking (ShotGrid)**: no public price on the page read; a third-party figure is unverified.
- **Telestream Vidchecker** and **Interra BATON**: broadcast QC, enterprise pricing, no public price. More than we need for online files.
- **ElevenLabs** (approved voice): plans and prices as recorded in `PRODUCTION-SUPERVISION.md` section 6.5. No retention statement on the pricing page.
- **Frontier vision and generation APIs** (for example from OpenAI, Google, or others): not priced or compared in this study. Before any is used in a gate, read its price and data-retention page and run the same bake-off set. Three vendors at least, not one by default.

## 7. Effort estimate (work items)

Developer-days, one engineer, excluding review time for the human.

| ID | Work item | Days |
|---|---|---|
| W1 | Shot store schema (`shots.csv`, `approvals.jsonl`), validator, `supervise init` | 2 |
| W2 | `supervise approve` (human-run), SHA-256 binding, append-only check | 1 |
| W3 | `supervise assemble` refusal in our edit and mix scripts; hard-cut check on guardian shots | 1.5 |
| W4 | Every-frame zoom sheets and 9:16 safe-box overlay (wrap `prop_sheet.py`) | 1 |
| W5 | Flag step: `prop_count.py detect`, `flag`, `prop_count_gate.py` dissolve, on Dell4 with the GPU lock | 2 |
| W6 | Voice-id lock in the mix (read approved `voice.json`; refuse others) and text check | 0.5 |
| W7 | Post-encode loudness and true peak gate (`check-delivery`) | 1 |
| W8 | OpenMontage fork: manifest gates for edit, compose, sound; supervisor as a tool or stage hook | 3 |
| W9 | Tests on synthetic media (pytest, ffmpeg-generated clips with known defects) | 2 |
| W10 | Runbook next to the result, and a plain Markdown copy of the procedure | 0.5 |
| **Core total** | | **14.5** |
| O1 | Kitsu sync (optional) | 3 |
| O2 | OpenRV session file (optional) | 1 |

These are estimates from the code we read, not measured. W8 is the largest risk, because the OpenMontage pipeline has no shot concept.

## 8. Risks and recommendation

### Risks

1. **Enforcement can be skipped by the agent.** OpenMontage's gate is a flag the agent writes. Mitigation: the refusal is in our build script, the approval is written only by a human-run command, and `approvals.jsonl` is committed by Mihai. An agent that edits `shots.csv` by hand still cannot make the build pass without a matching hash in `approvals.jsonl`.
2. **Overlap with upstream work in flight.** PR 978 (`cut_check`) and PR 981 (script supervisor for multi-take fiction, with `prompt_preflight.py` and `raccord_sheet.py`) cover parts of this. Duplicate code is a waste. Mitigation: use PR 978's measurements or reuse its code under AGPL; coordinate with PR 981 before writing a second preflight.
3. **Upstream is large and moving.** The search showed 441 open PRs and a fast main. Mitigation: pin our fork to 2e003e6 (or a later reviewed commit), never to `main`.
4. **`npx` in two compose paths.** Our rule forbids unpinned `npx`. Mitigation: the Congo films use FFmpeg only; any Remotion or HyperFrames use is pinned and built locally.
5. **Vision models do not clear frames.** Measured (section 5.5). Mitigation: flags and sheets only.
6. **Client material on third-party services.** Frame.io, vision APIs, ElevenLabs. Mitigation: local tools first; no client frame to a vendor without a data check.
7. **Dell4 volatility and quotas.** Agents stop at usage limits (AGENT-PIPELINE section 5). Mitigation: the gate scripts run without an agent; endpoints are parameters.
8. **Licences.** OpenMontage and cut_check are AGPLv3; MiniMax-Remover weights are CC BY-NC. Noted for release, not used to filter R&D (rule of 1 Dec 2026).

### Recommendation

- **Fork branch first.** Build W1 to W7 as our own `supervise` package in the gardien repo, with the fork's manifest changes in this checkout on `feat/supervisor-study` (this branch). Prove it on the Congo film (v0.1.9 or later).
- **Upstream later, and only as a focused PR.** After the Congo proof, offer a generic core (shot store, approval record, assemble refusal, post-encode loudness) as a small PR with tests, under AGPL with no CLA (CONTRIBUTING.md). Before that, open an issue or comment on PRs 978 and 981 to ask the maintainers where supervision belongs. Upstream has no decision on shot-level supervision that we could find.
- **Do not switch the Congo production to OpenMontage now.** Our 4 Dec note (EDITING.md section 3) already recommends a parallel cut. This study keeps that advice: parallel, not a switch.

## 8a. Human in the loop (HITL)

Added 5 Dec 2026 after Mihai's question whether OpenMontage has the HITL concept. Checked at
`2e003e6` (main) and upstream `OpenMontageInc/OpenMontage` (GitHub search and PR 824 read on
5 Dec 2026). **fact** = seen in a file or on GitHub. **unverified** = not run.

### 8a.1 What exists

- **Who can set `human_approved`.** `write_checkpoint()` in `lib/checkpoint.py` takes
  `human_approved: bool = False` (line ~453). It raises `GATE VIOLATION` (lines ~501-513) when a
  gated stage is written `completed` without it. Any caller of the function can pass `True`. The
  code does not check who is calling or who approved. **fact**
- **Proposal approval.** A completed proposal also needs `proposal_packet.approval.status` of
  `approved` or `approved_with_changes` (lines ~146-156). That is a field inside the JSON artifact,
  written by the agent. Schema: `schemas/artifacts/proposal_packet.schema.json` (line ~319). No
  identity, no timestamp of a human action. **fact**
- **Predecessor check.** `_enforce_stage_prerequisites()` (lines ~311-365) reads the same
  `human_approved` flags of earlier stages. Same trust level. **fact**
- **The pause.** The pause is the agent's turn ending. `skills/meta/checkpoint-protocol.md`
  Step 5 and `AGENT_GUIDE.md` (lines ~597, ~625-626) tell the agent to write `awaiting_human`,
  present a summary, end the turn, and re-write with `human_approved=True` after the user's reply.
  No process waits, and no channel from a human resumes the pipeline. **fact**
- **Backlot board.** Every route in `backlot/server.py` (lines ~179-297) is GET. There is no POST,
  PUT, PATCH or DELETE, so nobody approves in the board. The board shows `human_approved` and
  flags a gate skipped when a gated stage completed without `awaiting_human` (`backlot/state.py`
  lines ~150-215; `backlot/ui/board.js` line ~127). **fact**
- **Notifications.** No Slack, Telegram, WhatsApp, SMTP, webhook, Discord or email code found in
  `lib`, `backlot`, `scripts` or `tools` (grep). The Backlot SSE stream serves the board only.
  **fact**
- **Timeouts.** No approval timeout or expiry found. `tools/cost_tracker.py` pauses on budget
  only; its `approve_tool()` is an in-code call, not a human channel. **fact**
- **Approval records.** No approvals file and no approver field. The `approval_policy` category in
  `schemas/artifacts/decision_log.schema.json` is for a user's pre-authorization, written by the
  agent. **fact**
- **Machine-set approvals in the repo.** `scripts/backlot_simulate_run.py` and
  `scripts/backlot_screenshot_stage.py` write `human_approved=True` for simulated and screenshot
  runs, and several tests do the same. The flag is set by code paths, not by a person. **fact**
- **Upstream.** PR 824 (`feat(checkpoint): opt-in autonomous policy with automated approval
  records`, from the fork `klarc-dev/openmontage`) proposed an `autonomous` policy that completes a
  gated stage with an `automated_approval` record (reviewer, verdict `pass`, evidence paths). It
  is **closed and not merged** (`merged: false`, closed 19 Oct 2026). It is the opposite of what we
  need: a machine approval. Issue 414 (predecessor gate, closed as completed) is the
  `_enforce_stage_prerequisites` work. Issue 729 (closed) shows the proposal contract conflict:
  the schema requires `render_runtime` before the user approves. PR 252 (closed) gated
  `math_animate` `scene_code` execution after issue 219. **fact** (states from GitHub; merge status
  of the other PRs not checked)

### 8a.2 What is missing

1. Approver identity: no record of which human approved, through which channel, when.
2. A channel a human uses to act, outside the agent session.
3. A pause that survives the agent session: no waiting process, no external trigger to resume.
4. Notification to the human when a gate opens, with the review sheets attached or linked.
5. Timeouts and reminders, and a rule that a gate never closes by itself.
6. An audit trail bound to file hashes: approve, reject, retake, and resume, each with time.
7. A refusal in code when an approval is missing, stale (file hash changed) or unverified. Today
   the code refuses only a missing flag, and the flag is trivially set.

### 8a.3 Requirements for our HITL

R1. **Only a verified human approves.** An approval is a record with: approver (a named person and
the account or key that signed it), time, decision (`APPROVED`, `RETAKE`, `REJECTED`), scope
(stage or shot id, version, `file_sha256`), the evidence (sheet hashes), and a signature or a
hash-chained line. Records are append-only.

R2. **The agent cannot write an approval.** The approve command runs in Mihai's terminal and is
not in any agent's tool list. The signing key is not readable by the agent process. An agent
with shell access on the same machine can run any command, so the key must sit outside the
agent's reach (Mihai's keychain or an ssh key used only by Mihai).

R3. **A comment is not an approval, unless the agent cannot post it.** The `user-gitlab` MCP in
our Claude sessions carries Mihai's own token, so an agent there can post a comment that reads as
Mihai's. A GitLab comment, a Kitsu click, or a WhatsApp message counts only when it comes from an
action the agent's credentials cannot perform (a browser action by Mihai, a second account, or a
signed record). This rules out a plain comment as the approval record.

R4. **Pause and resume outside the turn.** On `awaiting_human` the pipeline writes the checkpoint
and exits. A watcher (poll or webhook) looks for a valid approval record for the current
`file_sha256` and re-invokes the coordinator. The agent never resumes itself.

R5. **Notification.** When a gate opens, Mihai gets one message with the review sheets (contact
sheets, shot list, hashes) as paths or links, through the channel he reads. Messages go only to
Mihai's own account.

R6. **Timeouts.** A reminder at 24 hours and a second channel at 48 hours. No automatic approval
at any time. An approval whose hash no longer matches the file is void.

R7. **Pre-authorization only as a human-signed policy.** Mihai may pre-approve a rule (for
example, "flags clean and sheets reviewed: send to the cut"). It is stored as a signed policy
record. The code applies it only where that record exists. Machines may write flags, never
approvals (the wrong way is PR 824).

R8. **Audit trail.** Every request, notification, approval, rejection, retake and resume is an
append-only line with time and hash, committed in the film folder.

R9. **Refusal in code.** `supervise assemble` and the build step refuse unless every shot or stage
has a valid approval for the current hash. This is the same refusal as in section 5.3.

### 8a.4 The same problem in anansi-mcp: `confirm=true`

The anansi MCP server has a write gate of the same shape. `docs/TOOLS.md` (lines ~18 and ~23)
says writes run with `confirm=false` as a preview, and "Pass `confirm=true` only after a person
said yes to that preview." The server cannot check the person. The `confirm` argument is a plain
flag the agent sets. The `human_approved=True` flag in checkpoint.py is the same weakness. Source:
`/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/mcp/anansi-mcp-server/docs/TOOLS.md`.

Shared solution: the write takes an approval token that is bound to the exact preview (a hash of
the host, character, build and the check-mode result), and the token is created by a human action
the agent cannot perform (R2, R3). The same watcher and the same approval record serve both. For
AWX writes, the approval record is checked before the job is launched, and the record is written
to the AWX job extra vars and the audit.

### 8a.5 Options, in Mihai's order: (a) own or local, (b) open source, (c) commercial

(a) Own and local
- Signed approval records. A `supervise approve` CLI, run in Mihai's terminal, appends a line
  to `approvals.jsonl` and signs it with `ssh-keygen -Y sign` using a key that stays on the Mac.
  Verify with `ssh-keygen -Y verify`. Cost: none. Needs: macOS `ssh-keygen`, `uv`, Python 3.11+.
  Cannot: notify by itself. Switch away: plain JSONL plus signature files.
- Watcher and notifier: a script under launchd on the Mac (or an Ansible-managed job on the
  cluster) that reads the approval file and sends a macOS notification
  (`osascript -e 'display notification ...'`). Cost: none. Needs: the Mac awake. Cannot: reach
  Mihai away from the Mac. Switch away: a plain script.
- Review surface: the Backlot board shows the gate and links to the sheets; it stays read-only.
  Approval is never a board route, because any agent with shell or curl can call a POST route.

(b) Open source, self-hosted
- Kitsu (CGWire, self-hosted): the "Waiting For Approval" status with Mihai's own user account as
  the approver. Cost: a server and a database. Needs: a pinned version deployed with Ansible.
  Cannot: enforce file hashes by itself (we add the hash check). Switch away: the approval export
  through its API is **unverified**.
- GitLab merge request approvals: a separate account approves a merge request that holds the
  approval file, and the pipeline waits on the approval. Cost: depends on the GitLab tier (**not
  verified** in this study). Needs: a second account. Cannot: approve non-code artifacts without
  a commit. Switch away: the approval file is plain text in git.
- LangGraph `interrupt` (MIT): the graph pauses at an interrupt node, state is saved by a
  checkpointer, and a process resumes it later. Cost: none. Needs: Python and a checkpointer
  (SQLite or Postgres). Cannot: know who resumed it unless we add identity (R1). API names
  **unverified** against the current docs; read them before use. Switch away: the graph is plain
  Python.
- Temporal signals (MIT, server self-hosted): the workflow waits for a named signal such as
  `approve`, and durable timers give the timeouts. Cost: a Temporal server and database. Needs:
  a worker host. Cannot: be simpler than a studio needs. Switch away: activities are plain Python.

(c) Commercial, several vendors (prices and terms were not re-read in this section; read the
vendor page before use)
- Frame.io (Adobe): review and approval links per version, with reviewer identity. Prices from
  the earlier round of this study (Pro 15 USD, Team 25 USD per member per month; unverified).
  Data: client material leaves the Mac; read the privacy terms first.
- Autodesk Flow Production Tracking (ShotGrid): approval statuses in a tracker. No public price
  (per the earlier round).
- Frontier model providers are not approvers. They may draft flags and summaries only. Anthropic
  is one option among these, not the default.

### 8a.6 Team proposal (who reads, who writes, which model, where it runs)

- Coordinator: any agent or script that runs the pipeline (any model). Writes checkpoints,
  `awaiting_human`, and flags. It cannot write an approval.
- Approver: Mihai, through the CLI (or Kitsu, if chosen). He is the only writer of approval
  records.
- Watcher and notifier: a script, no model. Runs on the Mac, or on the cluster host if Kitsu or
  Temporal is chosen. The host is a parameter, not hardcoded.
- Nothing in the approval path needs Claude. A runbook is needed next to the result, so a person or
  another model can repeat the steps.

Build only after Mihai's go.

## 8b. PR 824 and adoption plan (5 Dec 2026)

Checked on GitHub, `OpenMontageInc/OpenMontage` (PR, issue and file reads on 5 Dec 2026), and in a trial worktree at `/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage-wt-pr824` (branch `feat/adopt-pr824-approvals`). The local clone is shallow (2 commits reachable), so upstream history was read through GitHub, not git. **fact** = seen in a file or on GitHub. **unverified** = not run or not read. **inferred** = reasoning from facts.

### 8b.1 What PR 824 did

- Title "feat(checkpoint): opt-in autonomous policy with automated approval records". One commit `ba7604d` by Joachim Brindeau, from the fork `klarc-dev/openmontage`, against upstream `c806645`. 10 files, +235 / -8. **fact**
- New `checkpoint_policy: "autonomous"`. A gated stage completes on an `automated_approval` record: reviewer (free text), timestamp, verdict `pass`, at least one evidence path. `human_approved` stays `False`. One predicate `_is_approved()` serves both the write gate and the predecessor check. Refused outside the autonomous policy, with a verdict other than `pass`, or without evidence. **fact**
- `final_review.visual_spotcheck` gains `full_size_evidence[]` (the runtime pre-fills sampled frames as `inspected_full_size: false`) and `blocking_composition_defects[]`. `skills/meta/reviewer.md` gets full-size and composition checks for atelier work. `decision_log` gets category `approval_policy`. Seven new tests. **fact**

### 8b.2 Why it was closed

- Closed by its author, `joachimBrindeau`, on 19 Oct 2026 at 14:57 UTC, 1 h 39 min after opening. Not merged. The branch was deleted the same day. **fact** (GitHub `closed_at`; PR page read)
- No closing comment and no maintainer review. The requested reviewer `calesthio` never reviewed. The only review is an automated Codex review with three unresolved threads: (P1) the `autonomous` setting has no runtime consumer, and the manifest schema and the checkpoint protocol do not know it; (P2) Backlot shows "GATE SKIPPED" for automated approvals; (P2) malformed timestamps such as `""` pass, because `format: date-time` is not checked. **fact**
- The reason for closing is not stated. That the author closed it after the bot findings is an inference. **inferred**

### 8b.3 Related upstream work (searched 5 Dec 2026)

- Issue 414, predecessor gate (closed as completed, 29 Aug). The check is on main in `lib/checkpoint.py` (`_enforce_stage_prerequisites` requires `human_approved` on earlier gated stages). The PRs that carried it, 418 and 453, are closed unmerged. Which upstream commit brought the code in is **unverified** (shallow clone).
- Issue 591 (`approval_policy` missing from the decision_log enum) is still open on GitHub. The enum and `tests/lib/test_decision_log_approval_policy.py` are on main. PR 760 ("allow approval_policy in decision_log categories") is merged per GitHub search. **fact**
- PR 395, "Add explicit checkpoint approval profiles" (closed unmerged 9 Nov). The profile is fixed at `init_project()` and recorded in `project.json`; `write_checkpoint` refuses a profile that differs from it; unknown stage names fail closed; `post_approval_rerun` re-runs paid stages after approval. **It was never approved.** GitHub, read on 5 Dec 2026: `calesthio` requested changes on 21 Jul (CHANGES_REQUESTED, three contract gaps). A later review on 23 Jul says the gaps are closed, but that review is in state DISMISSED, not APPROVED. No approval is recorded. The closing reason is not stated. The sync doc (`docs/UPSTREAM-SYNC-2026-12-05.md`, section 4.1) says the fork's CI run waited for maintainer approval; not re-checked today. This is the closest upstream design to our gates, because the project chooses the policy, not the caller. The design is read from the thread comments; its file list was too large to read in this round. **fact** / **unverified** for the diff
- PR 769, "require approval before proposal completion": merged 8 Nov 2026, merged by `calesthio` (checked on GitHub, 5 Dec 2026). The diff was read in full in the 5 Dec sync (`docs/UPSTREAM-SYNC-2026-12-05.md`, section 4.1, on branch `docs/upstream-sync-2026-12-05`). **fact**
- Issue 723 (open): `CostTracker` is never instantiated, so `budget.mode: cap` in `config.yaml` does nothing. Same pattern as the unwired 824 policy. **fact**
- Open PRs that touch review (titles and descriptions only): 73 visual timing QA (explicitly human-in-the-loop, no automatic approvals); 241 web UI with an approve-stage endpoint; 492 Backlot project and stage review endpoints. PRs 978 (`cut_check`) and 981 (continuity checks) describe no change to checkpoint or approval code. **fact** for titles, **unverified** for diffs
- No upstream issue or PR for approver identity, signed approvals, notifications or timeouts. Searches: "approval", "human-in-the-loop", "checkpoint", "sign-off", "audit trail". Some results were too large to read inline; their titles were read from the saved output. **fact**
- **PR 241 and the CLA (checked 5 Dec 2026).** The CLA Assistant Lite bot (a GitHub Actions bot) commented on PR 241 on 19 Jul 2026. It asks the PR author to sign the CLA by posting one fixed sentence. Its link points to `CLA.md` in the `calesthio/OpenMontage` repository. `CLA.md` is not on `OpenMontageInc/OpenMontage` `main` (checked: `origin/main` is at `ba0f204` and has no `CLA.md`). `CONTRIBUTING.md` on that `main` says: "We do not require a Contributor License Agreement (CLA), Developer Certificate of Origin sign-off, or any separate contribution contract." So the bot and `CONTRIBUTING.md` disagree, and the question is open. Rule for us: nobody signs a CLA in Mihai's name, and we ask Mihai before any upstream contribution that involves it. The state of PR 241 itself was not re-read today. **fact** for the bot comment and the file check; **unverified** whether anything was resolved after 19 Jul.

### 8b.4 PR 824 against our needs

| Need (section 8a.3 or PRODUCTION-SUPERVISION.md section 3.2) | PR 824 | Verdict |
|---|---|---|
| R1 only a verified human approves | no human in the design; `reviewer` is any string | missing |
| R2 the agent cannot write an approval | the agent writes the record itself (probe A2) | wrong |
| R7 machines write flags, never approvals | `automated_approval` completes a gate: this is the case R7 forbids | wrong |
| R8 append-only audit | record stored inside the checkpoint JSON; old versions go to `history/` | partial |
| R9 refusal when missing, stale or unverified | refuses a missing record and a non-pass verdict; no timestamp check, no evidence check, no file hash | partial |
| G1, G2, G3, G5 (Mihai signs each gate) | a gate can pass on a machine verdict | wrong |
| G4 final QC (QC operator writes, Mihai signs) | machine checks feed the QC sheet | useful as evidence input only |
| R4 to R6 pause, notify, timeout | none | missing |

Probe on the trial tree, scratch projects only. Script: `/Volumes/2TBPlanckSSD/tmp/claude-code/claude-501/-Volumes-2TBPlanckSSD-tech-workspace-ansible-shared-roles-anansi-candidates-role-unreal/aae01ecc-4fa5-44a9-81f0-414ca957f97b/scratchpad/probe/probe_pr824.py`. **fact**

- A1: `checkpoint_policy="autonomous"` with no record: refused (GATE VIOLATION).
- A2: same call with a record written by the caller (`reviewer: "anyone"`): accepted, `human_approved=False`, `policy=autonomous`. The caller picked the policy and supplied the record, in one call.
- A3: empty timestamp `""`: accepted.
- A4: evidence path `/nonexistent/file.json`: accepted.
- A5: evidence path not tied to the artifact content: accepted, no hash.
- B: `human_approved=True` with no identity: accepted (already true on main).

Keep from 824:
1. The separation: a machine result never sits in the field that means "human approved". Name it `machine_checks` and keep it out of the gate predicate.
2. One predicate used at write time and at predecessor time, so the two cannot disagree. The pattern is right; the predicate must read only approval records.
3. A strict record schema (`additionalProperties: false`, required fields, evidence list).
4. `full_size_evidence[]` with `inspected_full_size`, and un-inspected frames pre-filled as extraction only. This matches reviewer.md item 5: extraction is not acceptance. Use it for the G1 zoom record.
5. `blocking_composition_defects[]` with a fixed enum and open/resolved status. Use it in the G1 and G4 records.
6. The test file as a pattern (refusal without record, evidence required, refusal outside policy, refusal on failing verdict, schema accepts runtime evidence).

Wrong for us:
- A caller-chosen policy and a caller-supplied record (A1, A2).
- Any gate can pass on a machine verdict.
- No identity, no timestamp check, no evidence check, no hash binding (A3 to A5).
- The P1 finding: the setting is not wired into the manifest or protocol, so it does nothing for config-driven runs. The P2 Backlot finding: an approved automated gate shows as skipped.

Missing for us: everything in 8a.2 items 1 to 7 and requirements R1 to R9 (signed record, file hash binding, approve command outside agent reach, watcher, notification, timeouts, runbook).

### 8b.5 Trial result

- Worktree `/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage-wt-pr824`, branch `feat/adopt-pr824-approvals` from `2e003e6`. The PR commit was cherry-picked and auto-merged in four files (`docs/ARCHITECTURE.md`, `lib/checkpoint.py`, `schemas/checkpoints/checkpoint.schema.json`, `tools/video/video_compose.py`). No conflicts. Commit `7278977`: original author and message kept, no co-author line. Local only, nothing pushed. **fact**
- Upstream main is now `ba0f204`, one commit ahead of `2e003e6`. The trial stays on `2e003e6` as asked, not rebased. **fact**
- Dependencies: the repo has no `pyproject.toml` and no lockfile; `requirements.txt` uses `>=` ranges. Built a Python 3.12 venv with uv and `uv pip install -r requirements-dev.txt`. The resolved list (53 packages) is in the scratchpad at `/Volumes/2TBPlanckSSD/tmp/claude-code/claude-501/-Volumes-2TBPlanckSSD-tech-workspace-ansible-shared-roles-anansi-candidates-role-unreal/aae01ecc-4fa5-44a9-81f0-414ca957f97b/scratchpad/pr824-freeze.txt`. No pins in the repo: a gap to fix before we rely on it. **fact**
- Tests: the PR's own `tests/lib/test_checkpoint_autonomous.py`, 7 passed. `tests/lib`, `tests/contracts`, `tests/backlot`: 1663 passed, 10 skipped. Full `tests/`: 2913 passed, 20 skipped, 8 failed. All 8 are in `tests/tools/test_showcase_card_security.py`. This Mac's ffmpeg reports "Filter not found" (no `drawtext`), and the Windows fonts (`segoeui.ttf`, `segoeuib.ttf`) are missing. The PR does not touch that code. The full suite was not run on `2e003e6` for comparison, so "pre-existing" is **inferred**. npx and node were not used.

### 8b.6 Adoption plan (proposal, not built)

Team (rule 7, no Claude in the approval path): the coordinator is any model or script that runs the pipeline and writes checkpoints and flags only; the approver is Mihai, through a CLI in his terminal, signing with a key outside agent reach (R2); the watcher and notifier is a plain script on the Mac, with the cluster host as a parameter. Build only on Mihai's go.

Take from PR 824, adapted: the separate `machine_checks` field; one predicate `gate_satisfied(stage, file_sha256)` at write time, at predecessor time and at build (R9); the strict record schema with timestamp parsed as RFC 3339; `full_size_evidence[]` and `blocking_composition_defects[]` in `final_review` for the G1 and G4 records; the test file as the base.

Take from PR 395: the approval profile fixed at `init_project()` in `project.json`, and writes that name another profile refused. The caller cannot choose the gate policy.

Change:
- `checkpoint_policy="autonomous"` is not a gate bypass. Unattended runs stop at `awaiting_human`. No automatic approval at any time (R6). A pre-authorisation, if Mihai asks for one later, is a signed policy record (R7).
- Approval record `approvals.jsonl`: append-only, one JSON line per event, hash-chained with `prev_sha256`. Fields: `approval_id`, `project`, `stage` (or shot id), `version`, `file_sha256`, `evidence_sha256[]`, `decision` (`APPROVED`, `RETAKE`, `REJECTED`), `approver` (named person), `channel`, `signature`, `timestamp`. `channel` is `cli` for a signed terminal approval. Kitsu, GitLab or WhatsApp are requests or notifications only, unless the action is one the agent credentials cannot perform (R3). `signature` is `ssh-keygen -Y sign`, checked with `ssh-keygen -Y verify` against Mihai's allowed signers.
- Machine results in `flags.jsonl`: tool, version, verdict, evidence hashes, timestamp. The gate predicate never reads it.
- Backlot `gate_skipped` and the "approved" label read the approval record, not `human_approved`.
- `human_approved=True` in code: deprecate. Remove it from `scripts/backlot_simulate_run.py`, `scripts/backlot_screenshot_stage.py` and the tests, and mark simulated runs as their own mode.

Tests to add: a machine flag cannot satisfy a gate; a caller cannot choose the approval policy; a record for a different `file_sha256` is void; a missing or unsigned record refuses; the timestamp must parse; evidence files must exist and match their hashes; the agent process has no path to the approve command or the signing key.

Rollout order: (1) schema and `flags.jsonl` writer, no gate change; (2) predicate and refusal at write and at build, behind a project flag, default off for existing projects; (3) `approve` CLI with signature check, plus a runbook next to the result; (4) watcher and macOS notification; (5) reminders at 24 h and 48 h (R6).

Anansi-mcp `confirm=true` (`docs/TOOLS.md`, lines ~18 and ~23) has the same weakness as A2: the agent sets the flag. The fix is the same: a write takes an approval token bound to the preview hash, created by the human-only approve step.

### 8b.7 Offer back upstream (not done; Mihai decides)

- `CONTRIBUTING.md` (read from `ba0f204`): no CLA, no DCO sign-off (the CLA bot on PR 241 disagrees, see the PR 241 note in section 8b.3); contributions under AGPL-3.0; "keep pull requests focused and include tests when behavior changes". No process for reviving a closed PR. **fact**
- Do not revive 824 or comment on it as it stands: its design is what we reject (A1, A2).
- Candidate upstream PRs, small and independent: (a) the `full_size_evidence` and `blocking_composition_defects` schema plus the `reviewer.md` text, which do not touch approval; (b) the Backlot label fix (P2), only after the machine case is removed; (c) a housekeeping comment on issue 591 (enum already on main) and on issue 723.
- A comment on PR 824 with probes A1 to A5 is a reasonable step. It is outward-facing: Mihai decides. No draft is posted here.
- Licence: upstream contributions are AGPL-3.0. Check with Mihai whether a contribution goes in his name or the company's before any PR.

### 8b.8 Commits and open items

- Trial: branch `feat/adopt-pr824-approvals`, commit `7278977`, local only.
- This section: branch `feat/supervisor-study`, local commit (hash in the commit log).
- Open: rebase the trial onto `ba0f204`; read the diffs of PRs 395 and 769; `git fetch --unshallow` to trace merges; confirm the closing reason of PR 395.

## 9. Corrections to our own documents (found in this study)

1. `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/PRODUCTION-SUPERVISION.md`, section 4.5 and the table in section 7 ("Wrong voice" row): the text says the mix script refuses any voice id other than the approved one. `mix_cc.py` does not check the id, and `voice_cc.py` does not either (both read `voice_id` from `voice.json` and use it without a check; grep on 5 Dec 2026). The only id check is in `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-connected/videos/2026-12-12-connected-congo/scripts/voice_pace_cc.py`, lines 137-139 (SHA-256 of the id, first 12 hex, against the approved value). Correct the text, or add the W6 check.
2. `shots.json` in `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-connected/videos/2026-12-12-connected-congo/shots.json` has a `status` field with values `ready` (16) and `city` (9). This is source readiness, not approval. It must not be read as an approval state.
3. The approval state of the Congo shots is not stored anywhere machine-readable. `qa/gate-summary.txt` records PASS and FAIL for still gates (k10, k11, k12, k16b and others), not for shots of the film.
4. `AI-VIDEO-PROPS-QA.md` section 5 says `prop_count.py` lives on branch `feat/mobile-money-preprod`. The file exists in the working tree of `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi/brand/scripts/prop_count.py`. The branch was not checked in this round.

## 10. Open items

- Frontier vision API prices and data terms, read from vendor pages (section 6c).
- Test `cut_check` (PR 978, commit c56186a in its PR head) on one Congo cut before relying on it.
- Confirm whether PR 53 ("Wire CostTracker") was merged; issue 723 says nothing constructs `CostTracker` in this checkout.
- Decide with Mihai whether the film's AI disclosure line is part of G5 (EDITING.md section 4 and PRODUCTION-SUPERVISION.md section 4.6 conflict).
