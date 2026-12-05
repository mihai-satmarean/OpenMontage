# OpenMontage as production supervisor: feasibility and opportunity study

Date: 5 Dec 2026. Branch: `feat/supervisor-study`. Base: `main` at 2e003e6. Upstream `origin/main` was fetched read-only and is at ba0f204, one commit ahead (`fix(video_compose): isolate props for concurrent Remotion renders (#1000)`), which does not touch supervision. Nothing was pushed.

Question from Mihai: can OpenMontage act as the production supervisor for our AI films (shot status, approval gates, QC gates, refusing assembly until shots are approved), and what would we have to add?

Paths below are relative to this checkout unless they start with `/`. Our own files are given as full absolute paths in section 9.

## 1. Verdict

- **Feasible.** OpenMontage already has the skeleton: stage checkpoints with a code-enforced human-approval rule, a reviewer protocol, a decision log, and composition and audio tools. It has no shot-level state, no approval bound to a file hash, no prop or dissolve gate, and no loudness check after the AAC encode.
- **Build the supervisor as a thin layer we own** (a shot store, approval records, gate scripts, and a build step that refuses to assemble). Call it from OpenMontage's stages where it helps, but do not rely on the agent to honour it: the refusal must live in the build script.
- **Effort:** about 14.5 developer-days for the core (work items W1 to W10 in section 7), plus about 4 days optional for Kitsu and OpenRV hooks.
- **Upstream:** the repo accepts focused, tested contributions with no CLA (CONTRIBUTING.md). Two open upstream PRs overlap this area (978, 981). Recommendation in section 8: build on our fork branch, prove it on the Congo film, then offer a small generic module upstream.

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
| Voice id is the approved one; mix refuses others | `mix_cc.py` reads pre-made `prod/audio/vo/*.mp3` with no id check (verified in this study). The id check exists only in `voice_cc.py` at generation time. OpenMontage has no voice-id lock. | Missing in both. Our doc `PRODUCTION-SUPERVISION.md` section 4.5 says the mix refuses other ids. That is not true of `mix_cc.py` and must be corrected (section 9). |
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

## 9. Corrections to our own documents (found in this study)

1. `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/PRODUCTION-SUPERVISION.md`, section 4.5 and the table in section 7 ("Wrong voice" row): the text says the mix script refuses any voice id other than the approved one. `mix_cc.py` does not check the id. The id check is in `voice_cc.py` at generation time only. Correct the text, or add the W6 check.
2. `shots.json` in `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-connected/videos/2026-12-12-connected-congo/shots.json` has a `status` field with values `ready` (16) and `city` (9). This is source readiness, not approval. It must not be read as an approval state.
3. The approval state of the Congo shots is not stored anywhere machine-readable. `qa/gate-summary.txt` records PASS and FAIL for still gates (k10, k11, k12, k16b and others), not for shots of the film.
4. `AI-VIDEO-PROPS-QA.md` section 5 says `prop_count.py` lives on branch `feat/mobile-money-preprod`. The file exists in the working tree of `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi/brand/scripts/prop_count.py`. The branch was not checked in this round.

## 10. Open items

- Frontier vision API prices and data terms, read from vendor pages (section 6c).
- Test `cut_check` (PR 978, commit c56186a in its PR head) on one Congo cut before relying on it.
- Confirm whether PR 53 ("Wire CostTracker") was merged; issue 723 says nothing constructs `CostTracker` in this checkout.
- Decide with Mihai whether the film's AI disclosure line is part of G5 (EDITING.md section 4 and PRODUCTION-SUPERVISION.md section 4.6 conflict).
