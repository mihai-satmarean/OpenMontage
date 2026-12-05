# Upstream sync, 5 Dec 2026

Upstream: GitHub `OpenMontageInc/OpenMontage`, `main` at `ba0f204`.
Our base before the sync: `2e003e6`. Checked by Mihai's request.
Written by a Claude Code session (5 Dec 2026). Nothing pushed; no PR or comment posted upstream.

## Short summary

- **Sync done.** Local `main` moved from `2e003e6` to `ba0f204`. Fast-forward only; `main` had no local commits. The checkout was clean before the move. The clone is now full history (it was shallow).
- **Commits gained: 1.** `ba0f204` fixes a race in `tools/video/video_compose.py` when two Remotion renders run at the same time (PR #1000). It changes no dependencies.
- **Nothing in the approval, gate, or QC area landed upstream.** PR 395 (approval profiles) and PR 824 (autonomous policy) were closed without merge. PR 769 and PR 760 were merged on 8 and 12 Nov and are already in our base.
- **Five open PRs** bring new QC and continuity work: 978 (`cut_check`), 981 (continuity and prompt preflight), 73 (visual timing review), 241 (web UI), 492 (Backlot review endpoints).
- **Our two feature branches rebase cleanly** onto the new `main`. This was tested in a throwaway worktree; no tests were run on the rebased trees.

## 1. Sync status

| Item | Value |
|---|---|
| Checkout | `OpenMontage` (clone of GitHub `OpenMontageInc/OpenMontage`); GitLab fork remote: none |
| Working tree before sync | clean |
| `main` before / after | `2e003e6` / `ba0f204` (fast-forward) |
| Local-only commits on `main` | none (`origin/main..main` empty) |
| Commits between `2e003e6` and `ba0f204` | 1 |
| Clone depth | was shallow (2 commits); now full (726 commits on `origin/main`) |
| Feature branches | not rebased (as asked). Test rebases were run in a throwaway worktree, then removed |
| Push | none |

## 2. What is new: `2e003e6..ba0f204`

One commit, PR #1000, by Chen Jinhao.

| Commit | Title | Files | Lines | Area |
|---|---|---|---|---|
| `ba0f204` | fix(video_compose): isolate props for concurrent Remotion renders (#1000) | `tools/video/video_compose.py`, `tests/tools/test_remotion_staging_lifecycle.py` | +54 / -17 | compose (Remotion) |

What changed in behaviour:

- The Remotion props file used to have one fixed name (`.remotion_props.json`) in the output folder. Two renders in the same folder overwrote each other's props. The file now gets a unique name (`.remotion-props-*.json`) and is removed in a `finally` block.
- Breaking? Only for code that reads the old fixed name. A search of `origin/main` finds no other reference to `remotion_props`. Our own repo does not read it either.

Area check against our use:

| Area | New upstream in this sync | Useful for us |
|---|---|---|
| Pipelines | none | no |
| Tools | `video_compose` race fix | adopt (no action; matters only if we render concurrently) |
| Providers | none | no |
| Checkpoint, approval, review | none | no (see section 4) |
| Backlot UI | none | no |
| Audio | none | no |
| Compose, Remotion, HyperFrames | the race fix above | yes, as above |
| Tests | 1 file changed (Remotion staging lifecycle) | no action |
| Docs | none | no |
| Licensing | none | no. Upstream is AGPL-3.0 (`LICENSE`) |
| Dependencies | none. No `npx`, no `latest` tags, no caret ranges added | no |

Breaking changes: none in the public API. The props file name change is internal.

Merged PRs since `2e003e6`: #1000 only (the commit above).

## 3. Top five upstream changes for us (already in base or still open)

| # | Change | State | Why for us |
|---|---|---|---|
| 1 | PR 978 `cut_check`: measured QC of a finished cut (background jumps, clicks, black, freeze, shot sync, LUFS and true peak) | open, unreviewed | Matches our every-frame QC and post-encode loudness checks. Reports only, no new dependencies. Adopt after a test on our 16:9 and 9:16 renders |
| 2 | PR 981 continuity checks: `scripts/prompt_preflight.py` (0 cost, reads prompts before paid takes) and `scripts/raccord_sheet.py` (per-cut review sheets) | open, unreviewed | Matches our shot status, location map, prop count and zoom sheets. Adapt: the preflight hard-codes one provider's limits (9 images, 3 audio files, 15 s) and needs our own table for H3, Wan, LongCat and FlashTalk |
| 3 | PR 769 proposal approval before completion | merged 8 Nov, in our base | Same principle as our gates: a pending state cannot complete a gate |
| 4 | PR 760 `approval_policy` in decision log | merged 12 Oct, in our base | Makes the protocol's own pre-authorisation entry valid. Issue 591 (still open) can be closed as done |
| 5 | PR 761 (amix no longer scales tracks by 1/N) and PR 319 (loudnorm target as a parameter) | merged, in our base | Both touch the ffmpeg mix and loudness path we use. Check that our mix uses them |

## 4. PR verdicts

Overlap column uses our methods: shot status, gates, every-frame zoom sheets, prop count, dissolve check, 9:16 safe box, voice-id lock, post-encode loudness, signed human approvals.

Verdict words: ADOPT (take as is after a test), ADAPT (take the idea or part of the code), IGNORE (no use for us now), IN BASE (already in `main`).

### 4.1 PRs requested in the task

| PR | Title | Author | State (5 Dec) | What it does | Why closed or stuck | Overlap with our methods | Verdict and reason |
|---|---|---|---|---|---|---|---|
| 395 | Add explicit checkpoint approval profiles | jmgb (fork) | closed, not merged, 9 Nov | Approval profile fixed at `init_project()`, stored in `project.json`; a per-call profile is refused; unknown stage names fail closed; after approval, paid stages re-run | No closing comment. Review by calesthio on 21 Jul was CHANGES_REQUESTED (three contract gaps). A later review on 23 Jul (state DISMISSED) says the gaps were fixed. The fork's required CI check waited for maintainer approval to run; the author pinged on 23 Jul and 31 Jul. No formal approval was recorded | Signed approvals, gates (the profile sets which stages need a human) | ADAPT: take the rule that the gate policy is set once and cannot be overridden per call, and the fail-closed check on stage names. The diff is not reviewable as is: 15 commits, 178 files, base diverged (39,807 lines deleted), GitHub says `mergeable: dirty` |
| 769 | fix(checkpoint): require approval before proposal completion | Ha1baraA11 | merged 8 Nov | Proposal checkpoint cannot be completed while its approval is pending; `render_runtime` required only after approval (`schemas/artifacts/proposal_packet.schema.json`) | n/a | Gates: a pending approval cannot complete a gate | IN BASE. Diff read in full (5 files, +194 / -7) |
| 978 | feat(analysis): add cut_check, measured QC of a finished cut | guillergs-ai | open, 23 Nov, no review yet (review requested from calesthio) | `tools/analysis/cut_check.py` (about 450 lines, standard library plus ffmpeg and ffprobe, no network, no caching). Timestamped findings: background level jump at a cut, clicks, silence, black, freeze, per-shot sound drift against a source clip, integrated LUFS and true peak against a target. Reports only | Not closed. Not reviewed by a maintainer. `mergeable_state: blocked` | Every-frame QC (black and freeze across the whole timeline, not sampled frames), post-encode loudness (`target_lufs` argument, true peak default -1 dBTP), dissolve check (partial: a soft cross-dissolve may not register as a cut, the PR says so), shot sync against source audio | ADOPT after our own test. Our tests on 16:9 and 9:16 renders are needed first: the defaults were tuned on 1080x1920, 24 fps. Pass `target_lufs: -16` for our delivery. Do not wire it into `video_compose` before we decide the shape |
| 981 | feat(cinematic): continuity checks for multi-take generated fiction | kinesra75 | open, 24 Nov, no review yet | Two skills (`skills/creative/shot-continuity.md`, `skills/creative/fiction-shot-direction.md`), `scripts/prompt_preflight.py` (193 lines, ffprobe only, no network; ERROR blocks a take, WARN must be answered), `scripts/raccord_sheet.py` (per-cut review sheets with ffmpeg `scdet`), wiring in cinematic pipeline directors | Not closed. Not reviewed. `mergeable_state: blocked` | Shot status, location map and eyelines, prop count (plate scale checks), FINAL FRAME hand-off, every-frame zoom sheets (raccord sheet), voice-id lock (not covered) | ADAPT. Take both scripts as plain Python (they do not need Claude to run). Replace the hard-coded provider limits with our own table. The skill files are prompts for Claude-driven agents; keep them as reference text, not as the only copy of a procedure |
| 73 | feat(analysis): add visual timing QA | RayJiang4S (fork) | open; last update 29 May 2026 | `tools/analysis/visual_timing_qa.py` (2630 lines), cue-based review: contact sheets, a review HTML page with pass, adjust, wrong-expectation decisions, `annotate` writes `review_notes.json` and action items. Written as human-in-the-loop: no automatic approvals | Stale for six months. `mergeable: false`, `dirty`, 9 commits, 3422 lines added. Not reviewed. Only the tests and skill document were read in full; the 2630-line module was not read in full | Every-frame zoom sheets and cue review; signed human decisions (its annotate file is a reviewer record, not a signature) | IGNORE for now. Size and age. Keep the idea of a reviewer page that writes decisions to a file, for our QC sheet |
| 492 | feat(backlot): add project creation and review flow | vpkAgent-RPA (fork) | open since 11 Aug, dirty | Backlot project creation and stage review endpoints; launcher `.bat` scripts for Windows; `tmp_flowforge_fullcheck.py` (322 lines) | Not closed, not reviewed, `mergeable: dirty`. One commit | Review and approval endpoints (weak overlap with signed approvals) | IGNORE. A scratch script (`tmp_flowforge_fullcheck.py`) is committed at the repo root. We should not take that in |
| 824 | feat(checkpoint): opt-in autonomous policy with automated approval records | joachimBrindeau (klarc-dev fork) | closed, not merged, 19 Oct (opened 19 Oct, closed 1 h 39 min later) | `checkpoint_policy: autonomous`: a gated stage completes on an `automated_approval` record (reviewer, timestamp, verdict `pass`, evidence paths), stored apart from `human_approved` | No closing comment, no maintainer review. Three automated Codex findings were not resolved: the setting is not wired into the manifest or the protocol (P1); Backlot shows an automatically approved gate as skipped (P2); timestamps are not validated (P2). The closing reason is not stated; linking it to the findings is an inference | Signed human approvals: conflicts. A machine verdict completes a gate, which our rule R7 forbids | IGNORE the gate part. ADAPT only the separation of machine results from the human approval field, as already planned in our study doc, section 8b. Do not merge our trial branch `feat/adopt-pr824-approvals` into `main` |
| 241 | feat(web-platform): full-stack AI video production UI (FastAPI and Next.js 16) | sxm1129 (fork) | open; last update 21 Jul | FastAPI server, Next.js web app, job store with approval gates, Brand Kit, SSE progress, stage approve endpoint | Not closed. 168 commits, 416 files, +49,737 lines, `mergeable: dirty`. A CLA bot asked the author to sign a CLA on 19 Jul; the linked `CLA.md` is not on `main`, and `CONTRIBUTING.md` says no CLA is needed | Approval gates in a web UI (our approval is a signed CLI step, outside agent reach) | IGNORE. Too large to review in this sync. The npm dependencies were not audited. Ask Mihai before any contribution that involves the CLA question |

### 4.2 Other PRs and issues found by search (checkpoint, approval, review, QC, loudness, reframe, safe area)

| Number | Kind | Title (short) | State | Why it matters | Verdict |
|---|---|---|---|---|---|
| 760 | PR | approval_policy in decision_log categories | merged 12 Oct | Schema fix, in base | IN BASE |
| 591 | issue | decision_log rejects `approval_policy` | open (fixed by 760) | Housekeeping: close as done | comment candidate |
| 414, 415, 416 | issues | write_checkpoint predecessor checks and path semantics | closed | Gate logic exists on main | IN BASE (per our study doc, section 8b.3; not re-verified) |
| 723 | issue | CostTracker never instantiated; budget cap does nothing | open | Same pattern as the unwired 824 policy; check our budget settings | watch |
| 222 | issue | semantic audio-visual alignment gate for narrated renders | open, no PR | Gap for our voice and lip-sync checks | watch |
| 987 | PR | harden installers and update vulnerable dependencies | open | Dependency pins matter for our independence rule | watch |
| 319 | PR | loudnorm LUFS target as a parameter | closed, in base | Lets us set -16 | IN BASE |
| 761 | PR | amix no longer scales tracks by 1/N | closed, in base | Fixes quiet mixes in our ffmpeg mix | IN BASE |
| 710 | PR | preserve portrait display ratio when encoding profiles | closed, in base | 9:16 encode | IN BASE |
| 707 | PR | reframe honours explicit dimensions at the same aspect ratio | closed, in base | 9:16 and 16:9 reframe | IN BASE |
| 918 | PR | bound apad in audio mux to stop an ffmpeg deadlock | open | Our ffmpeg mix could hit it. Small fix | ADOPT when merged |
| 938 | PR | resolve and stage edit_decisions audio music for Remotion | open | Music in our edits | watch |
| 696 | PR | transcriber on newer PyAV; full mix ducking and loudness | open | Loudness and ducking | watch |
| 726 | PR | frame-aware scene defaults for vertical output | open, not in main | 9:16 safe layout | watch |
| 741 | PR | keep chart scenes clear of the caption band | open, not in main | 9:16 safe box | watch |
| 861 | PR | vertical-friendly Remotion titles | open, not in main | 9:16 titles | watch |
| 878 | PR | configurable caption layout and tail padding for vertical shorts | closed, not in main (reason not read) | 9:16 captions | watch |
| 950 | issue | [P1][Production QA] attach final-render visual and narration review evidence | closed (acailic, 14 Nov) | Same goal as our signed QC sheet; no PR linked | not read in full |

Not in upstream `main` (checked by searching the merge messages in `origin/main`): 395, 824, 73, 241, 492, 978, 981, 726, 741, 861, 878, 918, 938, 696. Their open or closed state comes from the GitHub search and PR reads.

## 5. Rebase test of our branches

Both branches were tested with `git rebase origin/main` in a detached throwaway worktree. The worktree was removed afterwards. Branch refs were not changed.

| Branch | Commits | Files touched | Result |
|---|---|---|---|
| `feat/supervisor-study` | 3 (docs only) | `docs/SUPERVISOR-STUDY.md` | rebased cleanly |
| `feat/adopt-pr824-approvals` | 2 | 11 files, including `tools/video/video_compose.py` (same file as #1000) | rebased cleanly, no conflict. Tests were not run on the rebased tree |

## 6. Corrections to our own study document

These were found while reading the PRs. The study document is on branch `feat/supervisor-study`; it was not edited here.

1. Section 8b.3 says the maintainer "approved" PR 395 on 21 Jul. The review on 21 Jul was CHANGES_REQUESTED. The later review (23 Jul) is in DISMISSED state. No approval is recorded.
2. Section 8b.3 says PR 769's diff was "not read". It is now read (section 4.1).
3. Section 8b.3 says upstream has no CLA. Upstream `CONTRIBUTING.md` agrees, but the CLA bot on PR 241 asked for one. The `CLA.md` it links is not on `main`. This needs a decision before any contribution goes upstream.

## 7. Runbook (repeat without Claude)

Run from the checkout folder. Needs `git` and a network connection to GitHub. No secrets are needed.

```sh
git status --short                       # must be empty before changing branches
git fetch --unshallow origin             # once, if the clone is shallow
git fetch origin main
git log --oneline main..origin/main      # commits to gain
git log --oneline origin/main..main      # must be empty before a fast-forward
git merge-base --is-ancestor main origin/main && git branch -f main origin/main
git log --oneline 2e003e6..origin/main   # what is new since the last sync
git diff --stat 2e003e6..origin/main
```

Rebase test for a feature branch (use a path next to the checkout, never `/tmp`):

```sh
git worktree add --detach <checkout>-rebase-test <branch>
git -C <checkout>-rebase-test rebase origin/main    # look for "Successfully rebased"
git worktree remove --force <checkout>-rebase-test
git worktree prune
```

Checks: the commit list above; `git grep` on `origin/main` for the feature names in section 4 to see whether they are in main; GitHub PR reads for state and review threads.

## 8. Open items

- Decide: test `cut_check` (PR 978) on our renders, at -16 LUFS, 16:9 and 9:16. Owner: Mihai's go.
- Decide: take the two continuity scripts from PR 981, with our own provider limits. Owner: Mihai's go.
- Decide on the CLA question on PR 241 before any upstream contribution.
- Check whether our mix uses the amix and loudnorm fixes (PR 761, PR 319).
- Close issue 591 upstream as done (PR 760 merged): a comment only, outward-facing, Mihai's go.
- Watch PR 918 (ffmpeg audio mux deadlock) and the vertical-layout PRs (726, 741, 861, 878).
