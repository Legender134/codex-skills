# Repair and Convergence

Read this after a failed gate or repeated candidate failure. It owns causal
repair selection and convergence; [Generation Job Graph](generation-job-graph.md)
owns state transitions and descendant traversal.

## Diagnose the failing layer

First establish whether there is a reviewed defect or only missing review
evidence. An unavailable decoder/capture/reviewer route calls for the scoped
[observation recovery path](motion-observation.md#recover-observation-gaps-without-stopping-the-whole-run),
not cosmetic regeneration. Preserve existing art until visible evidence identifies
an art defect. Real defects and observation gaps can coexist; repair the visible
cause while retaining the missing claim as pending.

For concrete proportion, scale and reference-role diagnoses, see
[Design and Repair Examples](design-and-repair-examples.md). Historical symptoms
can suggest a hypothesis; verify it on the current artifact before repairing.

| Failure class | Minimum causal repair |
|---|---|
| Identity, era, costume, ability, caster, or palette | replace target evidence or rebuild the canonical identity |
| Visual semantics, locomotion, silhouette, or major pose | redraw semantic key poses or the complete action |
| Local hand, face, contact, prop, or effect transition | targeted frame repair and adjacent-frame review |
| Continuity in a structurally stable interval | limited intermediate frame work |
| Source geometry, alpha/chroma, extraction, crop, order, registration, or anchor | deterministic pipeline repair |
| Format, menu, timing, mapping, weight, distance, cooldown, interruption, or recovery | format adapter, manifest, or runtime behavior repair |
| Behavior or authority | repair the missing scheduler/runtime evidence or stop for authority |

Record visible evidence, root condition, exactly one changed variable, preserved
passing properties, before/after result, and next strategy. Preserve the
last-valid artifact hash so a local repair does not cause unrelated rework.

Before redrawing a size/position jump, compare the same original frames and
exports at the intended size. Separate transparent margins, uniform scale,
registration and display/DPI projection from residual anatomical or material
changes. A whole-frame aspect-preserving scale/translation comparison can test
the registration hypothesis; keep it labeled diagnostic, preserve alpha and
authored hover/travel, and do not automatically adopt it as delivered motion.
Residual changes in a connected face/neck/shoulder or costume unit need a visual
repair, not stronger normalization or interpolation. Technical alpha and acting
failures may coexist; fixing one does not pass the other.

For an alpha failure, first distinguish a real alpha channel from a painted
checkerboard, opaque background or baked shadow. Use deterministic cleanup only
when foreground membership is reliable; inspect hair, veils, translucent fabric
and similar foreground/background colors on light and dark backgrounds. If
cleanup removes character detail or leaves opaque islands, return to a targeted
image edit or regenerate the affected source with genuine transparency. Do not
repeat a more aggressive color-key threshold as if it could recover lost art.

## Change strategy after recurrence

After the same failure class and root condition recur twice, do not merely vary
prompt wording. Change a causal input: reference evidence, semantic key poses,
layout/composition, generation granularity, or production route. Continue a
user-requested attempt only with that changed strategy; do not lower an
acceptance gate to finish a batch.

Count recurrence by causal root condition across candidate/job IDs, not by prompt
name. Use existing `failureHistory`/`strategyChange` evidence: expected change,
actual improvement, regressions, preserved last-valid hash and the next causal
input. Measure progress by resolved gate/edge defects, not image count or a
rounded static score. Freeze rubric observations and concrete defect locators;
scores summarize evidence and cannot overrule a visible blocker. Compare the
smallest affected scope without hiding adjacent or whole-action regressions.

## Re-run only affected claims

Repair at the layer that caused the failure, then rerun that gate and each
downstream claim invalidated by its changed artifact hash. Keep independent,
unaffected evidence. See [Visual QA](visual-qa.md) for gate evidence and
[Generation Job Graph](generation-job-graph.md) for selected-hash dependency
rules.

For a multi-reviewer round, follow [Independent Review Loop](independent-review-loop.md):
reconcile findings after independent opinions are retained, repair the earliest
causal layer, then re-review changed subjects and affected downstream claims.
Do not average away a defect or recycle stale votes after the subject changes.

## Stop dependent work when a blocker is real

Withhold the affected promotion when target identity, evidence, write scope,
format confirmation, a required visual/runtime gate or authority cannot be
established. Continue authorized work whose own prerequisites remain satisfied;
an unavailable observation route is not a whole-run stop. End the work turn with
the exact blocker only after safe ready work and scoped recovery are exhausted,
or the real task budget is reached. More candidates, test count or an unrelated
successful pilot never resolves that blocker. No provisional pass or silent
scope/threshold reduction is permitted.
