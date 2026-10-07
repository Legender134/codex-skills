# Original motion and animation observation

Read for original-footage research, action validation, animation review or a
claimed missing viewing tool. This complements, not replaces, [Visual QA](visual-qa.md).
Use the shared-resource lookup before downloads or repeated tool setup.

## Discover capabilities, not a yes/no video label

Check the current host's tools and their documentation: permitted logged-in
browser control, native application capture, local media decoding (FFmpeg/ffprobe
or Pillow for animated images), and any actual video-display/input capability.
Record which worked, which failed, and what the model actually received. A local
decoder and a human-visible player do not automatically feed continuous video
to the reviewing agent. A failed browser wrapper is not proof that all browser
or media routes are absent. Try a documented alternate tab-selection/control
method, re-observe state, and continue safe independent work when one dependency
is blocked. Do not bypass authentication, DRM, browser-control restrictions or
download remote media to work around display restrictions.

After a UI timeout/interruption, the action outcome is unknown, not necessarily
failed. Inspect fresh title/URL/player state before repeating it. Keep calls
bounded and avoid grouping several slow UI operations into one timeout window.
Follow the current browser/native skill; session bindings, tab IDs and selectors
from an earlier chat are hints, not live evidence.

Verify the receiving side too: use a permitted image-view/capture route on an
existing relevant frame and check that the reviewer actually receives readable
pixels, not only a saved filename, a human-visible player or a tool's success
message. Record the capability's scope for this host/session; do not infer video
input from an animated preview displayed in chat. Recheck after a real capability
change, not repeatedly on unchanged failures.

## Confirm what happened in the original

For each action, declare one basis: **observed source action**, **source pose or
partial motion**, **compatible historical motion**, or **authorized designed
extension**. Preserve this distinction through contracts and review. An approved
extension does not require finding a nonexistent exact original action, but it
must pass its own identity, acting and animation gates.

For observed motion, retain source identity (episode/version/cut), exact local
hash or public locator, scene interval and **observed** clock/PTS. Requested seek
time and filename label are collection metadata, not verified timestamps. Check
episode/title/duration on resume and after auto-next; pause/seek through supported
UI and verify the settled picture/time. If a label disagrees with the clock,
retain the original file and record an erratum; do not fabricate exact PTS.

Track the target character across cuts using face/hair/costume and spatial
context. Establish prop/effect caster ownership; another purple-clad person or a
nearby effect cannot supply this target's signature move. Camera cuts/view changes
do not alone prove a head turn, travel direction or bodily action.

Inspect the available onset, development, peak/hold, release and recovery; mark
missing phases, hidden joints and inferred load/trajectory. Use a bounded clip or
dense time-bound sequence around the action, not only sparse 5/10-second stills.
Sampling interval follows motion speed, occlusion changes and cuts; densify fast
events before making phase-order claims. Do not invent frames across a cut.
Identity stills remain reusable even when the complete motion claim is blocked.

For permitted local video, use ffprobe to observe codec, dimensions, rational
frame rate, duration and available timestamps; a title saying “120FPS” is not
metadata. Decode selected intervals with the verified local tool and retain the
command, exit code, source hash, frame/PTS map and gaps. Distinguish decoded PTS
from a browser's rounded player clock; neither supplies unseen source phases.

## Prepare and observe the pet animation

Keep the selected action contract, source/mapped frame hashes, true durations,
loop count, direction, body/world anchors, canvas and actual desktop size together.
Use the existing timed-preview renderer; do not create a new nominal frame rate
or stretch a hold to conceal a discontinuity.

[prepare_animation_observation.py](../scripts/prepare_animation_observation.py)
exports every decoded frame of a local animated WebP/GIF/PNG and its actual stored
duration into a new directory, including repeated decoded positions. It retains
a nominal repeated-loop timeline and hashes. It is a preparation/coverage aid,
not a motion reviewer or proof of wall-clock presentation. GIF is diagnostic
only when its quantization/disposal changes the selected source. For a generated
pack, reconcile decoded count/order/durations with the selected source manifest;
encoder frame merging or disposal can otherwise hide positions. Source-frame
review remains required even if the preview merged identical frames.
An APNG's optional non-animated default/cover image is retained separately,
excluded from the timed sequence. Exports are bounded to 250M aggregate decoded
pixels; use an appropriately sized evidence preview for larger material and
retain its relation to the full source. A failed export keeps partial artifacts
without granting valid evidence; use a new output directory after repair.

Select an already available Pillow-enabled Python (catalog/toolchain/project
environment); PATH's `python` may be a different interpreter. `--help` requires
only the standard library. A missing Pillow/decoder capability is a scoped
dependency failure: use another verified installed environment or supported
decoder, not an automatic pip install or a claim that animation cannot be checked.

```text
python scripts/prepare_animation_observation.py --preview <absolute-preview.webp> --output <new-evidence-directory> --loops 2
```

Review every applicable source/mapped frame at actual size, then detail. Inspect
adjacent phases, entry/exit and repeated loop seams. Play at selected durations
in a supported preview or isolated real application and inspect body/cloth/hair,
gaze, hand/prop ownership, readability and support/flight semantics as a sequence.
Do not replace missing acting with position shifts or interpolation. Alpha defects
and semantic defects may coexist; a background repair does not resolve both.

## Complete review does not require continuous video input

For a bounded discrete-frame action that reviewers can inspect completely,
**complete timed-sequence review** is a valid whole-action method. Prefer it
when direct video input is unavailable; do not block production solely because
the agent receives images rather than a continuous video stream. A few dozen
frames are a practical example, not a new frame-count quota or universal cap.

Combine all of the following, with each reviewer making their own judgment:

- Inspect every selected source/mapped frame in order at intended desktop size,
  and inspect critical adjacent transitions, entry/exit, recovery and applicable
  repeated-loop seams. Repeated images still occupy their selected time slots.
- Verify the current frame/duration map against the selected source and preview;
  reason about the whole action's development, speed, holds and return at those
  durations, not just whether each still is attractive.
- Inspect actual playback evidence (time-bound captures/recorded sequence and
  available timing/event logs) to check the presented order, phase progression,
  readability and visible discontinuities. Stored durations or a running player
  alone do not supply this check. Use representative real-time playback and
  densify or repeat around fast/ambiguous transitions; slowed/frame-step views
  can diagnose a defect but do not replace its original-duration evaluation.
- Resolve missing critical phases or unreadable frames before passing. Keep
  unknown continuous-frame delivery, FPS/no-drop guarantees, OS-DPI and long-use
  behavior out of this method's claims; their relevant runtime checks remain
  separate. A user specifically requiring direct continuous observation, or a
  task whose decisive dynamic evidence remains unavailable, needs that evidence
  for that particular claim, not a universal blocker on all short actions.

Record `mode: "complete-timed-sequence-review"`. This can support a complete
action visual verdict without being relabeled as direct continuous viewing.
Neither screenshots alone, an unreviewed export nor presentation logs alone
qualify. Existing reviews may contribute their valid frame/timing evidence;
supplement missing observations and obtain current scoped verdicts, never
automatically turn historical failures or partial reviews into passes.

For machine-readable records, the selected map has `frames` rows with positive
`durationMs` and unique `subjectId` values (`frame:...`). The existing exporter's
ordered integer `index` rows also work, mapped to `frame:000`, `frame:001`, etc.
The map's complete selected set must match the frozen review frame subjects;
omitting a frame from both the rubric and opinions does not count as coverage.

Each `playbackEvidence` reference points to a small observation record:

```json
{
  "recordType": "actual-playback-observation",
  "timeBasis": "monotonic-ms",
  "frameAndDurationMapSha256": "<current selected map hash>",
  "observations": [
    {"captureTimeMs": 0, "frameSubjectId": "frame:000", "evidence": [{"path": "<capture or event log>", "sha256": "<hash>"}]},
    {"captureTimeMs": 120, "frameSubjectId": "frame:001", "evidence": [{"path": "<capture or event log>", "sha256": "<hash>"}]}
  ]
}
```

Use at least two ordered actual capture/event times, with current frame IDs and
hash-bound evidence. This is a minimal record shape, not a sampling quota or
proof that two observations suffice for a particular action. Reviewers judge
critical coverage and combine it with all-frame/timing inspection. Reuse adequate
existing captures, recordings and event logs; normalize their observed monotonic
clock and frame IDs without inventing observations or forcing fresh recording.
These checks reject a plain static file masquerading as playback, but cannot
authenticate physical playback or award aesthetic quality from metadata.

## Label observation modes and limits

Use [motion-observation.json](../templates/motion-observation.json) as an auxiliary
record referenced by the existing verdict; it does not modify the gate schema or
grant a pass. Preserve these distinctions in each builder/independent verdict:

| Mode | Supports | Does not establish alone |
| --- | --- | --- |
| Source still/partial sequence | identity, observed pose/phases | complete original action or unseen phases |
| All-frame static inspection | coverage, anatomy, alpha, mapped seams | actual cadence, drops, interruption or soak |
| Time-bound decoded sequence | observed order and stored timing; reviewed development | actual wall-clock display/FPS |
| Actual playback point captures | specific presented phases, timestamps, visible jumps | uninterrupted full-motion viewing/no drops between captures |
| Complete timed-sequence review (all frames + verified durations + actual playback inspection) | complete bounded action's acting, transitions and timing review | direct continuous video perception, unobserved delivery/FPS, OS-DPI or soak |
| Direct continuous video observation, if genuinely supported | reviewed continuous interval at declared scale/cadence | unobserved intervals, OS-DPI, bounds, behavior or frame-time guarantees |
| Presentation logs/frame timing, if genuinely available | measured dispatch/presentation events | visual correctness or model perception of every event |

Record nominal timeline separately from monotonic capture time, actual displayed
action/frame/event IDs when available, loop count, gaps, repeats and dropped or
unreadable captures. A planned screenshot schedule is not observed coverage.
Do not call point captures “continuous viewing” even if densely sampled. Seeked
pauses cannot establish uninterrupted pacing. A series with missing/unreadable
images is partial until the missing required frame evidence is supplied.

Native QA must separately cover the selected behavior: display scale/DPI, bounds,
direction/world travel, manual/scheduled paths, interruption/recovery and long use.
An isolated preview window does not prove installation or scheduler behavior.
Reviewers need their own evidence access; shared logs can be a common immutable
input, but another reviewer's observation cannot be relabeled as their own.
Follow the pet-production policy in [Independent Review Loop](independent-review-loop.md),
preserving a user's explicit count and threshold. That policy is not a quota for
tool diagnostics or skill-evaluation campaigns. The primary/builder is not an
independent reviewer.

## Recover observation gaps without stopping the whole run

Distinguish **reviewed defect**, **missing observation evidence**, and **missing
authority**. A missing viewing route is not evidence that an image is bad; do not
assign a failing aesthetic score or redraw valid art merely to repair a tool gap.
Record `needs-review` for the missing visual verdict, and partial/unverified for
the affected technical/runtime claim using the existing record shapes. Do not
turn unknown evidence into N/A, pass, or a waived final gate.

| Actual gap | Next permitted work | Still withheld |
| --- | --- | --- |
| No direct video input, but readable all-frame/timing and actual playback inputs | Use complete timed-sequence review; each reviewer inspects inputs themselves | Claims of direct continuous perception or unmeasured runtime |
| Frames readable; actual playback capture/observation unavailable | Complete scoped static checks, repair visible defects, prepare current timed preview and evidence packet; try a documented authorized capture/player route or reviewer with actual access | Whole-action motion pass and dependent pilot/batch promotion |
| Current frames cannot reach a reviewer as readable images | Reuse verified local tools/cache, repair decoding/view delivery, prepare deterministic exports/contracts or another independently ready action | That reviewer's visual vote; primary/tests cannot supply it |
| Original footage lacks a required action phase | Continue supported identity/pose research and evidence acquisition; use an already authorized designed-extension basis only where it really applies | Claim that the unobserved original action was confirmed |

Keep one scoped gap entry in the existing state: affected subject/hash and claim,
missing evidence, attempted route and observed result, reusable valid evidence,
next executable recovery, and ready work that does not depend on it. Use the
existing state index; mirror required unverified claims in the run summary as
described in [Visual QA](visual-qa.md), not a competing source of truth.
Metadata, exported files and synthetic tests
remain preparation, not votes. New evidence changes the relevant comparison
packet/round; keep art and unaffected claims, then obtain current reviews rather
than rewriting old votes. No gate or quorum is bypassed by this recovery path.

When a route fails, try a documented compatible alternative already available
within authority; reuse adequate existing captures/logs where their bytes and
coverage remain valid. If alternatives cannot supply the missing evidence,
queue that scoped claim and continue authorized work with satisfied prerequisites:
visible local repairs, independent actions, source research, technical previews,
format diagnostics or evidence assembly. With an unselected master, limit work
to identity repair/research/contracts/preparation, not downstream action
production. Likewise a missing risk-pilot motion pass does not permit dependent
batch expansion. Diagnostic assembly stays labeled unaccepted; it is not final
package acceptance or permission to install.

Do not keep retrying an unchanged unavailable tool, invent a video capability,
ask the user to replace internal QA, or acquire paid services/new access outside
authority. Resume the pending claim when evidence or capability actually changes.
End the current work turn only when all remaining work is dependent on an
irreducible evidence/authority gap, a real task budget is reached, or the task is
complete. Report the exact missing item and preserved recovery state; do not
claim completion or create an automation merely because a review is pending.
