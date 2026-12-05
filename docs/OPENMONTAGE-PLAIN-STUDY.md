# OpenMontage: a plain study to come back to

Written by a Claude Code session, 5 Dec 2026.
Branch: `feat/supervisor-study`. This file: `docs/OPENMONTAGE-PLAIN-STUDY.md`.
Full, technical version: `docs/SUPERVISOR-STUDY.md` on the same branch.

How to read this file:
- Paths are relative to this checkout (`/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage`) unless they start with `/`.
- **Checked 5 Dec** means we read the file or the GitHub page ourselves on that day.
- **NOT VERIFIED** means we did not check it. Read it as a question, not as a fact.
- A "flag" is a machine note that says "look here". A flag is not a decision.
- An "approval" is a person's signed yes. Only a person can give it.

Decision of 5 Dec 2026 (Mihai): adopt what was proposed. Keep this study so that he can come back to it later.

---

## a) What OpenMontage is, in five lines

1. It is an open-source video production system. Its GitHub description says "World's first open-source, agentic video production system". The licence is AGPL-3.0 (checked 5 Dec on GitHub).
2. A film is made in stages, such as proposal, script, assets, edit, compose and publish. The stages are listed in pipeline files such as `pipeline_defs/cinematic.yaml` (read in the full study).
3. An AI coding agent runs the stages. Each stage saves its state in a JSON file called a checkpoint. A stage that needs a person is marked "waiting for a human".
4. The approval check is weak. The agent sets the flag `human_approved` itself, so nothing proves that a person said yes (read in `lib/checkpoint.py`, see the full study, section 8a.1).
5. We do not use it for the Congo film. Our films run on our own scripts (ffmpeg and Python files in the film folder). The study recommends: do not switch Congo to OpenMontage now.

## b) What we want, in everyday words

- A supervisor: a checker that looks at each shot and each cut, writes down what it finds, and asks Mihai before a film is called done.
- A machine must never count as an approval. Only Mihai's act counts.
- Example: shot 21 of Congo had a second shield in the picture (`/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/AI-VIDEO-PROPS-QA.md`). We want a warning before the cut is made, and a person's yes before the film is final.

Words used below:
- **Cut**: the edited film made from the shots.
- **Shot**: one piece of film, for example shot 21.
- **Gate**: a checkpoint that a film must pass, for example "the cut is approved".
- **Effort in days**: our estimate of the work for one developer. It is not measured.

## c) Each candidate

Every block has the same parts: what it does, a Congo example, why adopt or not, effort, risk, and the decision (yes, no or later).

### c1. PR 978, `cut_check` (open, not merged)

Link: https://github.com/OpenMontageInc/OpenMontage/pull/978

- **What it does:** it measures a finished video over its whole length. It lists the times where the background sound jumps, where clicks or silences appear, where the picture goes black or freezes, and how loud the film is. It reports only; it does not decide. (PR text, read 5 Dec.)
- **Congo example:** after the final cut, it would list each cut where the room sound changes. It would check the loudness of the delivered file against our target of -16 LUFS. It does not look at props, so it would not have found a second shield.
- **Why adopt:** we lack a loudness check on the delivered file after the AAC encode (full study, section 4). The PR says it needs only ffmpeg and no new packages (PR text, checked 5 Dec).
- **Why wait:** no maintainer has reviewed it. The PR has no review and no comment on 5 Dec, and the maintainer is requested as reviewer (checked 5 Dec on GitHub). Its defaults were tuned for 1080 x 1920 at 24 fps, so we must test it on our own renders first.
- **Test result (5 Dec 2026, measured):** PR head c56186a, fetched as local branch `pr-978-cut-check` and checked out in the worktree `/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage-wt-pr978`.
  - Its own tests: `tests/tools/test_cut_check.py`, 13 passed in 5.95 s.
  - On the Congo v0.1.9 16:9 cut (`/Volumes/avatar-rnd/gardien-connected-congo/final/connected-congo-v0.1.9-16x9.mp4`, read in place): all 25 known hard cuts are found, each at the exact frame (offset 0 frames). No extra cut and no miss. Picture pass 6.0 s, full check 8.0 s, for a 90.0 s file at 1920x1080, 24 fps, AAC stereo.
  - Findings reported: click zones at 20.34 s, 30.53 s and 44.47 to 46.95 s (25 clicks in a row), and a background jump of +25 dB at 85.54 s (frame 2053, the last cut). Measured background level 10th percentile: -50.4 dBFS before, -25.1 dBFS after. No black, freeze or silence finding. Loudness -16.0 LUFS, true peak -2.6 dBTP (no target given).
  - Not verified: whether the three click zones are audible clicks or sound that looks like clicks. Only a listen at those timestamps can say; the measured jumps alone do not decide it.
  - Gap: the report gives the number of cuts (`cuts: 25`), not their times. The times came from the tool's internal `picture_pass()` helper. An adapter needs `cut_times` in the output (a small change in the PR).
  - Not tested: the sync check (needs a shot list) and a target loudness (not given).
- **Effort:** 1 to 2 days (estimate for the adoption work, NOT VERIFIED). The run times above are the measured ones.
- **Risk:** low to medium. The code can change before any merge, so we would pin one commit. The licence is AGPL-3.0; check it at release (the 1 Dec rule: note it, do not use it as a filter).
- **Decision:** **later.** Default: test it on one Congo cut when Mihai says go.

### c2. PR 981, continuity checks for fiction (open, not merged)

Link: https://github.com/OpenMontageInc/OpenMontage/pull/981

- **What it does:** two parts. First, a check of every clip prompt before a paid take (`scripts/prompt_preflight.py`, costs nothing). Second, a review sheet per cut with the last frame of the previous take and the first and last frame of each shot (`scripts/raccord_sheet.py`).
- **Congo example:** before a paid take of shot 21, the check would read the prompt and say whether the reference frame is attached. It does not look at pixels. The sheet puts the frames next to each other, so a person can see a second shield at the cut.
- **Why adopt:** it costs nothing, it is plain Python, and it matches our shot and location rules (full study, section 4). The study says ADAPT.
- **Why wait:** its limits for video providers are fixed in the code (9 images, 3 audio files, 15 seconds). We need our own table for our models (full study, section 3, table row 2). It is not reviewed, and GitHub shows it as blocked (checked 5 Dec).
- **Effort:** 2 to 3 days (estimate, NOT VERIFIED).
- **Risk:** medium. The check reads prompts, not pictures. A green check is not a pass.
- **Decision:** **later.** Default: take the two scripts as plain Python, with our own provider table, after Mihai's go.

### c3. PR 824, autonomous policy approvals (closed, not merged, 19 Oct 2026)

Link: https://github.com/OpenMontageInc/OpenMontage/pull/824

- **What it does:** lets a stage pass when a machine writes an "automated approval" with the verdict "pass" and some evidence files. GitHub shows it closed and not merged, closed 19 Oct 2026 (checked 5 Dec).
- **Congo example:** a machine verdict "pass" on shot 21 would move the shot on without Mihai. Our own notes say no automatic check reached the target on the rear-shield defect (`AI-VIDEO-PROPS-QA.md`, section 4). So this is the exact risk.
- **Why not adopt:** a machine result must never be the approval. Our rule R7 in the full study forbids it. Only one idea is worth keeping: machine results go into their own file. Our approval spec already does this (`flags.jsonl`).
- **Effort:** 0 days for the policy, because we do not adopt it. The separate file is already in our approval spec (work item W3).
- **Risk:** high if adopted as it is.
- **Decision:** **no** for the approval part. The separate-file idea is already **yes** in our spec.

### c4. PR 395, the idea of a policy fixed at the start (closed, not merged, 9 Nov 2026)

Link: https://github.com/OpenMontageInc/OpenMontage/pull/395

- **What it does:** the approval policy is written into the project file when the project starts. A single call cannot choose a different policy. Unknown stage names are refused.
- **Status, checked 5 Dec on GitHub:** the maintainer asked for changes on 21 Jul 2026. A later review on 23 Jul says the gaps are closed, but that review is in state "dismissed", not "approved". No approval is recorded. Do not write that it was approved.
- **Congo example:** our witness and strict mode is a command option (`--strict`). With this idea, the mode would be written in the film's own file when the film starts, so one command could not switch it off. This is a question for later (see section d, item 5).
- **Why adopt the idea:** it stops a per-call bypass. **Why not the code:** GitHub shows 178 files changed and 39,807 lines deleted against the base, and the branch is "dirty" (not mergeable), so it is not reviewable as it is (checked 5 Dec).
- **Effort:** about 1 day for the idea in our own spec (estimate, NOT VERIFIED).
- **Risk:** low, for the idea only.
- **Decision:** **later.** The idea yes; the code no.

### c5. Already merged: PR 769, PR 760, PR 761 and PR 319

- **PR 769** (merged 8 Nov 2026, checked 5 Dec on GitHub): a proposal checkpoint cannot be completed while its approval is pending. Congo example: a shot cannot be marked done while its review is still open. This is already in our base. Effort: 0. **Decision: yes** (already in; no action).
- **PR 760** (merged 12 Oct 2026, checked 5 Dec): lets the decision log record a pre-authorization ("approval_policy"). We do not use pre-authorizations, so there is nothing to do. **Decision: yes** (already in; no action).
- **PR 761** (the mix no longer scales tracks by 1/N) and **PR 319** (the loudness target is a parameter). The 5 Dec sync lists both as merged (`docs/UPSTREAM-SYNC-2026-12-05.md` on branch `docs/upstream-sync-2026-12-05`). We did not re-check them on GitHub today. The part of `mix_cc.py` we read builds the mix in numpy arrays, not with the ffmpeg `amix` filter, so PR 761 may not touch our mix at all. NOT VERIFIED.
- Effort: about 0.5 day to check our mix (estimate).
- **Decision: later** (a check only, no upstream action).

### Summary table

| Item | What it is | Decision | Recommended default |
|---|---|---|---|
| PR 978 `cut_check` | Measures a finished cut (sound, black, freeze, loudness) | later | Tested 5 Dec 2026 on one Congo cut: 25 of 25 cuts at the exact frame; click findings need a listen; report gives cut count only (section c1) |
| PR 981 continuity scripts | Prompt check before paid takes, review sheets per cut | later | Take the two scripts, with our own provider table |
| PR 824 autonomous approvals | Machine "pass" completes a gate | no | Keep out. Keep only the separate-file idea (already in our spec) |
| PR 395 idea | Policy set at project start, not per call | later | Idea yes, code no. Decide when the approval code is built |
| PR 769, PR 760 | Merged: pending approval blocks completion; pre-authorization record | yes | Already in base; no action |
| PR 761, PR 319 | Merged: mix scaling; loudness target as a parameter | later | Check whether our mix uses them (NOT VERIFIED) |

## d) What to decide when you come back

One page. Each item has a recommended default. Items marked "outward" post something where others can see it, so each needs Mihai's go.

1. **Witness or strict for the picture cut.** Default: witness, as decided on 5 Dec 2026. Switch to strict only by the rule in `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/APPROVAL-SPEC.md` (section "Mode: witness").
2. **Test `cut_check` (PR 978) on one Congo cut.** Done on 5 Dec 2026 (section c1). Open: a listen at the three click timestamps, and cut times in the report.
3. **Take the two continuity scripts (PR 981).** Default: later. Only the two scripts, with our own provider table.
4. **Keep PR 824 out.** Default: yes, keep it out. A machine approval is not allowed in our process.
5. **Write the witness or strict mode into the film's own file,** so a command cannot override it (the PR 395 idea). Default: yes, when the approval code is built.
6. **The CLA question on PR 241.** Default: do nothing upstream. Nobody signs anything in Mihai's name. Ask Mihai before any upstream contribution.
7. **Outward comments.** Asking the maintainers where supervision belongs (PRs 978 and 981), or posting the PR 824 probes (full study, section 8b.7). Default: no, not now. Both are outward.
8. **Check our mix for PR 761 and PR 319.** Default: yes, a check only. No upstream action.
9. **Voice-id check in the mix.** Default: yes, a small to-do of about 0.5 day (work item W4 in the approval spec). Until it exists, the mix does not check the voice id.

## e) How to run the tests without Claude

What the tests cover: the checks of this OpenMontage checkout. They do not cover our Congo scripts.

Steps, in Terminal on the Mac:

1. Go to the checkout:
   `cd /Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage`
2. Install the test packages with uv, into a native arm64 Python (done 5 Dec 2026):
   `uv venv --python /Users/mihai/.local/share/uv/python/cpython-3.12-macos-aarch64-none/bin/python3.12 .venv`
   `uv pip install --python .venv/bin/python -r requirements-dev.txt`
   Check the architecture: `.venv/bin/python -c "import platform;print(platform.machine())"` must print `arm64`.
   The Makefile target `make install-dev` uses pip and the first Python it finds. On 5 Dec 2026 that gave a Python 3.9 shell, and an x86_64 `.venv` that could not build `cryptography`. Use the commands above instead.
3. Run the contract tests:
   `env -u VIRTUAL_ENV -u CONDA_PREFIX make test-contracts`
   The Makefile target is at line 103 (`test-contracts`), and it runs `pytest tests/contracts/`. Without step 2, the run stops with "No module named pytest" (checked 5 Dec 2026, exit code 2).
4. Read the result:
   - the last line of the output shows the count of passed and failed tests;
   - `echo $?` right after the command prints `0` when everything passed.
5. The full suite: `.venv/bin/python -m pytest tests/ -v` from the checkout. This is the command the Makefile target `make test` (line 100) runs. Measured 5 Dec 2026: see the result below.
6. Keep the log with the result, not in `/tmp`.

Needs: a native arm64 Python 3.10 or newer (CPython 3.12.11 used on 5 Dec 2026), `uv` (version 0.12.7 on this Mac, checked), ffmpeg (version 8.1 on this Mac, checked).

Known gaps (re-checked 5 Dec 2026):
- The repo has no lock file and the requirements use `>=` ranges. Two runs a month apart may install different versions. Pin before we rely on it.
- The Makefile installs `pip>=26.2.2` (a lower bound only, Makefile line 60).

Result on 5 Dec 2026 (measured, the tests ran):
- Python: `/Users/mihai/.local/share/uv/python/cpython-3.12-macos-aarch64-none/bin/python3.12`, CPython 3.12.11, `platform.machine()` = arm64. The earlier x86_64 `.venv` (Python 3.10.18 under /usr/local) was removed and recreated.
- Install: `uv pip install -r requirements-dev.txt` succeeded. Resolved versions include pytest 9.2.0, fastapi 0.165.2, pydantic 2.14.4, cryptography 51.0.1, numpy 2.5.5, pillow 13.0.0. The full list is in the scratchpad log `main-freeze.txt`. This is a record, not a pin: the repo has no lock file.
- Full suite on baseline main at ba0f204 (detached worktree `/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage-wt-baseline-ba0f204`): 2907 passed, 20 skipped, 8 failed, 179.95 s.
- Full suite on branch `feat/adopt-pr824-approvals` (worktree `/Volumes/2TBPlanckSSD/tech_workspace/clienti/skylite-tek/ai-workspace/generativeAI/OpenMontage-wt-pr824`): 2913 passed, 20 skipped, 8 failed, 143.05 s.
- The same 8 tests fail on both, so the PR does not cause them. They are environment failures: this Homebrew ffmpeg 8.1 has no `drawtext` filter, no `subtitles` filter and no `libvorbis` encoder. Six are in `tests/tools/test_showcase_card_security.py`, one in `tests/tools/test_audio_enhance_default_container.py` (libvorbis) and one in `tests/tools/test_caption_workspace_isolation.py` (subtitles). The earlier note that all 8 were in the showcase file was wrong.
- The PR 824 branch is based on 2e003e6, one commit behind main (ba0f204). Its 7 new tests in `tests/lib/test_checkpoint_autonomous.py` pass (7 passed). The rest of the +6 difference comes from the base difference, not analysed.
- Logs: `/Volumes/2TBPlanckSSD/tmp/claude-code/claude-501/-Volumes-2TBPlanckSSD-tech-workspace-ansible-shared-roles-anansi-candidates-role-unreal/aae01ecc-4fa5-44a9-81f0-414ca957f97b/scratchpad/logs/` (`baseline-ba0f204-full.log`, `pr824-full.log`, `main-install-dev.log`, `main-freeze.txt`). The scratchpad is session-scoped; copy the logs into the repo's git-ignored `logs/` folder if they must outlive the session.

## Sources

- Full study: `docs/SUPERVISOR-STUDY.md` (this branch).
- Sync of 5 Dec: `docs/UPSTREAM-SYNC-2026-12-05.md` (branch `docs/upstream-sync-2026-12-05`).
- Our method: `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/PRODUCTION-SUPERVISION.md`.
- Our approval spec: `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/APPROVAL-SPEC.md`.
- Our props rules: `/Volumes/2TBPlanckSSD/tech_workspace/shared_tech/ai_workspace/gardien-anssi-docs/process/AI-VIDEO-PROPS-QA.md`.
- GitHub, read on 5 Dec 2026: PRs 395, 241, 978, 981, 824, 769 and 760 on `OpenMontageInc/OpenMontage`.
