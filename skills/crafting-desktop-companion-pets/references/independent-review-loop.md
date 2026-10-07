# Independent review and causal optimization loop

Read for canonical/master acceptance, complete-action acceptance, or repeated
visual optimization. This user's full pet visual-production policy is builder
self-review followed by **three distinct independent reviewers**. Use a strict
minimum **greater than 8.5/10 for every applicable criterion**, unless the user
explicitly selects a different policy. Record the selected policy in the existing
brief/state; preserve any stricter confirmed rule. This is not a three-person
requirement for every tool diagnostic, exploratory source candidate, code-only
change or skill-evaluation campaign. Their scoped results cannot replace final
canonical or complete-action acceptance.

Below, “three/all three/third” describes the default, not an override of an
explicit user policy. All quorum and scheduling decisions use the recorded
`requiredIndependentReviewers`; scores use the recorded strict threshold.

## Establish real independence

Use three distinct read-only reviewer executions, separate from the builder.
Each receives the same frozen subject/comparison packet, contracts, evidence
roles, rubric, actual-size views and applicable playback/runtime evidence.
Do not give them the builder's score, another reviewer's opinion, a desired
answer or instructions to endorse the candidate. Prior confirmed design choices
and prior factual evidence remain legitimate inputs. Retain opinions before
reconciliation; request-based reviews do not authorize messaging other user-owned
chats or altering agent configuration.

First-review context must not inherit current-subject builder/peer opinions
from the conversation, even when opinion files are not opened. Use an isolated
context (for example `fork_turns="none"` when the host supports it), providing
only the frozen packet and necessary confirmed facts. Exclude score/opinion
text from that packet too. Record actual agent and review-execution IDs and
context isolation. A contaminated first review does not count as a blind
independent vote; obtain a fresh review. Continued reviewers may retain their
own earlier findings for causal re-review, not peers' conclusions. If older
records lack isolation evidence, verify what was provided or supplement only
the missing fresh reviews; preserve the art and historical verdicts.

All three review the **entire applicable scope** themselves. Different emphasis
(identity, structure, motion) can be useful, but dividing the scope among three
people is not three complete reviews. Sharing immutable input logs is permitted;
borrowing another agent's claimed visual observation is not. A reviewer may
continue across rounds, but one execution writing three differently named
opinions is still only one reviewer.

Three independent agents are not automatically three different model families.
Record requested/configured and host-exposed actual model/effort separately;
leave unavailable actual metadata unknown. Inherit current global routes and
do not force specific model names, maximal effort, provider, login or billing
changes. If the user specifically requires three distinct model routes, that is
an additional condition: use only supported authorized routes, record the actual
diversity achieved, and report a route shortfall instead of claiming diversity.

Respect the live concurrent-child cap and one writer. Schedule reviewers in
batches when necessary, including a distinct third reviewer after an earlier
review finishes. Concurrency is not reviewer count. If a third independent
execution cannot actually be obtained, the quorum remains incomplete; continue
safe unrelated preparation, not an invented vote or a silent two-reviewer pass.

An execution that cannot receive the required readable frames/playback evidence
has an observation gap, not a negative aesthetic finding or a passing vote.
Follow [scoped observation recovery](motion-observation.md#recover-observation-gaps-without-stopping-the-whole-run).
Preserve its partial observations, repair evidence access or use a supported
independent execution with actual access; do not shop away a reviewer's real
defect. Each final reviewer still needs complete current scope. Adequate immutable
material can be shared, but a primary's or peer's viewing claim cannot fill a
reviewer's gap. Continue independently ready work while the quorum is incomplete.

## Freeze the round and review the right subject

Use [review-round.json](../templates/review-round.json) as an auxiliary index of
the three actual standalone verdicts, not a new competing production state.
Bind the round to the subject hash, canonical/contract hashes, comparison packet
and source/mapped-frame order, true durations, selected package fingerprint when
applicable, evidence hashes and rubric. Check bindings before and after review.
Do not edit the subject during collection. Missing/truncated/unreadable visual
inputs or changed bytes mean incomplete evidence, not a clean pass.

Each `independentVerdicts` entry indexes a real opinion file. Record reviewer
and execution IDs, configured/requested and observed routing separately, current
verdict bytes, coverage/score matrix and motion evidence. For example (unfilled,
not a vote or pass):

```json
{
  "reviewerId": null,
  "agentId": null,
  "reviewExecutionId": null,
  "contextIsolation": "unverified",
  "requestedModelAndEffort": null,
  "configuredModelAndEffort": null,
  "observedModelAndEffort": null,
  "verdictPath": null,
  "verdictSha256": null,
  "subjectSha256": null,
  "coveredSubjectIds": [],
  "coverageAndScoreMatrixPath": null,
  "coverageAndScoreMatrixSha256": null,
  "motionObservationPath": null,
  "motionObservationSha256": null,
  "decision": "needs-review"
}
```

Keep unused motion fields null for a genuinely static scope. Do not infer
`observedModelAndEffort` from the requested model or a role name.

- **Master:** all three examine identity/source likeness, age/style/proportions,
  connected anatomy and costume, alpha and actual desktop readability. Review
  relevant depth/stress evidence when the selected design needs it. Retain hidden
  joints/load as inference; source-specific styling outranks another pet's template.
- **Single key pose/frame:** can earn only its scoped static/source decision.
  Record adjacent-frame defects separately; a beautiful frame may still break
  the action. Internal exploration can use a scoped builder/independent check,
  without labeling it final master/action acceptance.
- **Each complete action:** all three inspect every selected source/mapped frame
  in order, at actual size before enlargement, with per-frame findings/scores or
  an explicit all-frame criterion matrix. Also review the complete action at its
  true cadence: development, peak/hold, release, recovery, entry/exit and repeated
  loop seams, with direction, body/world anchors, gaze/hand/prop/effect ownership,
  hair/garment response and support/flight semantics. Every applicable per-frame
  criterion and every whole-motion criterion must satisfy the selected threshold.
  One peak pose or three static verdicts do not pass an animation. Mirrored or
  left/right actions need coverage of the actual delivered orientations/behavior.

Apply [Motion Observation](motion-observation.md)'s evidence boundary separately
to each reviewer. Complete timed-sequence review is an accepted whole-action
method for a fully inspectable bounded action; direct continuous video input is
not universally required. Isolated static coverage or point captures do not
alone pass motion, and the combined method is not relabeled as direct continuous
viewing. Package/runtime/behavior checks
remain separate gates; installation and publication remain separate authority.

## Reconcile, repair, re-review

1. Builder self-review passes first. Preserve its evidence, but do not count it
   as an independent vote. Then collect the three blind-to-peer opinions.
2. A subject passes only if all three current verdicts pass, all required scope
   is covered, every applicable score is strictly above the selected minimum,
   and there is no unresolved blocker. Use the minimum score, not a mean or
   majority vote. Exactly 8.5 fails a `>8.5` policy. A credible defect cannot be
   erased by two favorable opinions or omitted as an inconvenient criterion.
   `N/A` needs a target-specific reason; unknown necessary evidence is a blocker.
3. Reconcile disagreements using visible, time-bound evidence. Record each
   finding, locator, causal layer and disposition. Do not adopt mutually
   incompatible suggestions, shop for favorable reviewers or pressure a
   dissenting reviewer to raise a score. If a finding is factually unsupported,
   retain its resolution and obtain the affected reviewer's evidence-based new
   verdict before claiming consensus; the primary cannot override their vote.
4. Repair the earliest affected layer with the minimum causal change; preserve
   valid identity, good frames and unrelated actions. A frame/alpha repair may
   still require adjacent/whole-motion review. A changed master invalidates
   dependent identity/structure claims, not automatically every unrelated check.
5. After changed subject bytes, freeze a new packet/round. All three must review
   the new affected subject and downstream claims; old-hash votes do not transfer.
   Same-hash reviews may be reused only when their complete scope, rubric and
   evidence still apply and they contain no unresolved blocker. Store superseded
   rounds and failed candidates; do not relabel them as passes.
6. Continue already-authorized repairs without routine user confirmation.
   Respect task budgets and generation retry limits. After the same root cause
   recurs twice, change causal strategy as [Repair and Convergence](repair-and-convergence.md)
   requires, not merely prompt wording. Stop a dependent claim for real missing
   evidence, unavailable reviewer/model route or extra authority; do not lower
   scores, regenerate indefinitely, or ask the user to replace internal QA.

## Check recorded quorum before promotion

Run [check_review_quorum.py](../scripts/check_review_quorum.py) before selecting a
master/action or advancing a summary under a multi-review policy:

```text
python scripts/check_review_quorum.py --round <round.json> --root <evidence-root>
```

It reads only, exits 1 for incomplete/invalid evidence, and exits 0 for complete
eligible **records**, never an aesthetic pass. Keep its JSON output with the
round. The primary still verifies that reviews actually occurred, independence,
full selected scope, observations and the visual result. Old pair helpers remain
compatible lower-level contracts; their green result cannot bypass this check
and primary acceptance. Existing legacy rounds need evidence supplementation,
not relabeling or automatic art regeneration.

Production consumers enforce this distinction. `prepare_generation_jobs.py`
requires `--review-round` and `--evidence-root` before creating a selected identity
root; `--required-independent-reviewers` defaults to 3 and may reflect an explicit
user override. The generation consumer also accepts `--strict-minimum-score`,
`--score-scale-maximum`, `--distinct-model-routes-required` and
`--review-policy-authority-source`; preserve the explicitly selected policy,
including stricter thresholds, rather than downgrade a valid round to defaults.
Nondefault count/threshold/scale requires its recorded user authority. The round
must bind the current canonical and exact identity
contract. `make_run_summary.py` reads `reviewRounds` path/hash entries from the
draft, checks each required subject and current delivery/action coverage against
the held file inventory, and uses `reviewPolicy` (default count 3, strict 8.5/10).
Nondefault policy needs recorded user authority; model diversity is a separate
selected flag. Include round/verdict/observation evidence in the existing inventory
and local-state classifications. Never copy an old eligibility flag into the draft.
`reviewRounds` selects the current round for each subject/scope, optionally with
its retained history. A new round records `supersedesRoundId`; the summary uses
only the unique unsuperseded round, including when that round fails. Multiple
unlinked current rounds, duplicate IDs, cyclic or cross-subject supersession
block promotion instead of choosing a favorable opinion. Keep archived rounds
in the ordinary evidence inventory without selecting them as current votes.
Missing/stale quorum preserves `pairEvidenceStatus`/`scopedPairEvidenceStatus`,
but cannot grant final visual status or advance production/runtime/install/release
maturity. The pure maturity evaluator also fails closed without a caller-verified
quorum; a JSON boolean cannot supply it.

For executable schemaVersion 2, populate `bindings` with unique `id`, `path`,
`sha256` objects: `subject`, `comparison-packet`, `contract`, and every applicable
canonical, source/mapped-frame manifest, duration map or selected delivery input.
Paths resolve inside the explicit evidence root (symlink escapes are rejected).
The primary derives scope from the selected contract, not available favorable
votes. `rubricAndCoverageRequirements` lists each required `subjectId`,
`criterionId`, `allowNA`; include every frame and whole-motion criterion for an
action. A justified N/A is allowed only where the frozen rubric permits it.
Set `gateAndScope` to `master`, `complete-action`, or `scoped-static`; complete
actions require `motionRequired: true`. Bind a changed policy/rubric/input to a
new round, even when the image bytes remain unchanged.

Each indexed verdict is an auxiliary evidence object, not a replacement for the
legacy standalone visual-verdict contract. Retain/link the original opinion in
its evidence. Record `agentId`, `reviewExecutionId`, `reviewerType` (`builder` or
`independent`), `decision`, `blockers` and `contextSha256` calculated by the
helper's `context_digest(round_record)`. The complete `coverageAndScores` array
has one row per requirement: its IDs, `applicable`, `score` (null for N/A), N/A
`reason` if needed, and nonempty `evidence` path/hash objects locating the actual
observations. Every independent verdict records `contextIsolation: "isolated"`
and an `isolationEvidence` path/hash to the retained dispatch/context record.

For explicitly required model diversity, add `modelRoute` with `model`, `basis`
(`host-dispatch` or `host-observed`) and `evidence` path/hash. Accepted host
dispatch routes establish configured routing, not unexposed actual model
metadata; keep actual model unknown when necessary. Self-written route names or
role labels do not prove different models. The checker verifies recorded route
uniqueness/bindings, not the authenticity of provenance.

When motion is required, each verdict links its own `motionObservation` path/hash.
Supplement the existing observation template with `contextSha256`,
`trueCadenceReview`, and nonempty `evidence` path/hash objects. Whole-action
eligibility requires `status: "reviewed"`, matching `observerId`, the current
context, an observed interval and no missing evidence, using either documented
method: `direct-continuous-video-observation` or `complete-timed-sequence-review`.
For the latter, `trueCadenceReview` means the combined original-duration judgment,
not a claim to continuous video perception. Record true values only after actual
review for `allSelectedFramesReviewed`, `frameOrderAndDurationsVerified`,
`phaseTransitionsAndLoopSeamsReviewed` and `wholeActionTimingReviewed`; list every
frozen `frame:` subject in `reviewedFrameSubjectIds`. Bind the current
`frameAndDurationMapPath`/`frameAndDurationMapSha256` among the round's inputs,
retain nonempty `playbackEvidence` path/hash references to inspected actual
playback and an empty `missingCriticalPlaybackEvidence` only after its gaps are
resolved. These fields describe evidence, not a manufactured review.

Static, decoded or point-capture evidence alone remains insufficient. Missing
direct video input is not a blocker when the complete combined method works;
if decisive evidence remains missing, retain the affected scoped passes and
block only that dependent claim. Neither method grants runtime/behavior acceptance.

`findingsAndDispositions` retains unresolved findings; those block eligibility.
Resolved entries require `status: "resolved"` or `"unsupported-with-evidence"`
and resolution `evidence` path/hash, plus the affected reviewer's new opinion.
Index flags such as `decision: "pass"` never override failed detailed evidence.
Summary/state link the complete selected quorum and checker output, not one pair.
