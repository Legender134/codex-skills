# Humanoid Proportion Design

Use for humanoid creation or proportion repair, including flying humanoids.
For animals, objects and abstract pets, use their own morphology contract.
This reference supplies design decisions; the canonical identity gate still
owns selection, evidence authority and visual acceptance.

## Choose the design route

A desktop pet is an interactive character at a chosen display size. Small
on-screen size does not require a large head. Retain the selected source/design
proportions unless the brief calls for adaptation. Reuse the user's existing
style choice; ask only when an unresolved choice would change the requested
design. Render quality, body proportions and v2/v3/v4 format are separate.
Q art can be high quality, and a modeled look does not require a 3D runtime.

| Route | Proportion standard | Failures to correct |
|---|---|---|
| Q / chibi | Design the head, face, neck, torso, limbs, hands/feet and costume as one simplified character. Choose torso-to-leg balance for the intended personality; retain recognizable face/hair/costume cues and readable action shapes. | Enlarging an otherwise unchanged head; detailed adult face on an incoherent miniature body; hair swallowing the torso; hands, feet or gestures disappearing at the intended size. Intentional short limbs or a large head are not failures by themselves. |
| High-quality modeled style / source proportions | Preserve the target's age, build and head–neck–shoulder–ribcage–pelvis–limb relationships, with coherent volume across views and poses. For an adult source, retain its adult body design; for a child, stocky or exaggerated source, retain that design instead. | Automatically making every character slender or adult; enlarging the head to solve a scale problem; pinched shoulders, disconnected torso/pelvis, implausible limb connections, or a long skirt used to conceal unresolved legs. |

Head counts are sketch references, not acceptance bands. Common Q studies use
roughly 2–4 heads; adult figure studies often compare about 7.5-head natural
and 8-head idealized constructions. Use such studies only when compatible with
the brief, label them `PROPOSED`, and derive the selected target from its own
evidence/design. Do not convert these ranges into universal defaults, forced
thresholds, or automatic visual passes. Do not average the two routes into an
unrequested large-head adult hybrid. A preference for one character's candidate
does not select proportions for other characters or reject the whole Q route.

## Natural adult modeled-style construction

When the brief selects a natural, slightly idealized adult build without an
already selected construction, comparing 7.5- and 8-head sketches is a useful
starting exercise. Treat them as proposed designs, not measured source values,
defaults for every adult, or acceptance limits. A selected child, stocky,
exaggerated or source-specific build retains its own relationships. If the user
authorizes revising a selected source's proportions, record that adaptation and
the changed relationships instead of claiming exact source preservation.

Translate the adult direction into whole-body drawing instructions:

- Give the skull and face sufficient visual weight against the shoulders; keep
  the selected adult features rather than adding Q eyes or a childlike head.
- Connect the head through a supported neck into shoulders with depth. A tiny
  skull, elongated thin neck and pinched shoulders must not substitute for grace.
- Establish ribcage and pelvis volumes before refining the waist. Preserve the
  selected build, without inflating chest/hips or squeezing the torso into a tube.
- In a neutral adult sketch, crotch-to-sole near half the crown-to-sole height
  can help place the legs. This is a rough construction aid, not a measured
  anatomy rule; account for pose, footwear and the selected source. Locate hip,
  knee and ankle joints, and retain coherent arm segments and hand/foot scale.
- Keep clothing around that construction. A high waistband is not the pelvis;
  a long skirt is not evidence of long legs. Preserve the costume and do not
  lengthen its silhouette merely to make the character look more sophisticated.

For a small-head or over-elongated adult complaint, first locate the cause in
the source/candidate comparison: skull size, neck, shoulders/torso, garment mass
or hidden structure. Revise only the supported affected relationships together;
do not automatically enlarge the head or shorten unseen legs. A brief that
deliberately selects a different adult construction remains valid.

## Make the body relationships explicit

Use [Design and Repair Examples](design-and-repair-examples.md) when a verbal
proportion choice is not yet an executable drawing instruction. Its construction
diagram explains landmarks, not a required body template or approved character.

In the existing brief/identity contract, record the route, its authority,
reference IDs and permitted stylization. Describe the relationships that must
survive generation: head versus shoulders, neck connection, torso versus legs,
ribcage/waist/pelvis flow, limb thickness and length, hand/foot size, and hair and
garment volume around the body. Use only meaningful target-specific measures.
Keep requested values separate from observed values and uncertainty.

### Fill the executable construction contract

At canonical selection, set `morphology: "humanoid"`, or set
`bodyPlan: "humanoid"` for a flying/mechanical/custom humanoid. Leave a new draft's
morphology undecided until identified; do not keep `project-defined-custom`
merely to bypass the humanoid requirements. Nonhumanoid animals/objects use
their own body design and do not need these human fields.

Fill `proportionDesign` in the [identity contract](../templates/identity-contract.json).
The selection gate requires the chosen route, evidence with the `proportion`
role, four drawing relationships, and an uncertainty list. Qualitative drawing
instructions are valid; a numerical head count is optional. An example Q
construction for a compact swordswoman is:

```json
{
  "route": "q-chibi",
  "basisReferenceIds": ["selected-construction-brief"],
  "relationships": {
    "headNeckShoulders": "Keep the selected large simplified skull on a visible short neck and supported shoulders; measure hair separately.",
    "torsoPelvis": "Keep the selected short torso connected to the pelvis, with enough separate legs for the gesture.",
    "limbsHandsFeet": "Retain short useful limbs; show the gripping hand outside the sleeve and keep the two boot shapes distinct.",
    "hairGarmentMass": "Keep both front braids and main robe panels; simplify tertiary patterns without letting hair or sleeves swallow the torso."
  },
  "uncertainties": ["The garment hides knees; their exact neutral positions remain inferred."]
}
```

This example's compact design is not another character's preset. For
`modeled-source`, replace all four relationships using that target's age/build
and observed construction: skull and shoulder span with a supported neck;
ribcage–waist–pelvis flow; limb lengths/thickness and hand/foot scale; and hair
and clothing around that body. A stocky or child source retains those
relationships rather than acquiring an adult slender template. Bind the actual
approved design/source IDs, not the example ID above.

The guard detects missing instructions and wrong evidence roles; it cannot
judge whether plausible-sounding instructions describe good anatomy. Keep the
builder and independent visual reviews. For an older selected run, preserve
art and decisions, fill the contract from its existing selected evidence, and
obtain only the missing/stale reviews before requesting new downstream work.

For a head-count diagnostic, define one head as scalp crown to chin, excluding
hair, hats and ornaments. Compare crown-to-sole stature in a suitable neutral
view; record footwear offsets, camera/view and pose. Measure hair mass separately
because it can make the figure look top-heavy even when the anatomical head is
small. Alpha bounds and skirt hems are not anatomical stature or leg length.
An occluded crown, pelvis, knee or foot, or a strongly foreshortened pose, makes
the corresponding measurement uncertain; do not fabricate precise ratios.

Use a simple clothed construction sketch, mannequin/blockout, or sufficiently
clear source views to explain the underlying body. Long garments may cover the
legs, but hip, knee and foot locations must still explain stance and bending.
Distinguish observed anatomy from proposed reconstruction. This is a structural
aid, not a request for a new costume or an uncovered character.

A generated clothed blockout records a proposed reconstruction. Align its
head, shoulders, pelvis and stance with the dressed candidate before using it
to explain structure; an unrelated plausible mannequin proves nothing about
the candidate or source. Retain inferred landmarks as inferred, and obtain
pose-specific evidence for claims the neutral construction cannot resolve.
Missing leg evidence need not invalidate an independently supported head/neck
repair, but it keeps the hidden-leg claim unverified.

Before batch animation, check a neutral view, a side/three-quarter view that
resolves depth, and a representative action pose that stresses the proportions
(such as bending, reaching or the character's own locomotion). Reuse adequate
existing evidence or key poses; do not regenerate a full turnaround by habit.
Check stable body volume, plausible joint connections and readable gestures,
not equal projected pixel lengths in different poses.

## Separate proportions from desktop presentation

Record source/export resolution, character frame geometry, composed-frame
geometry when layers differ, intended display scale, and observed DPI if tested.
Do not equate a character layer with the complete runtime window or a browser
video's pixels with a product's default pet size. Use the target runtime and
manifest as authority; no historical canvas dimension applies to every pet.

Review the intended display size first, then diagnose with the source image.
When scale is uncertain, compare the same candidate at supported display sizes
without altering anatomy. For a runtime-scaling simulation, derive all sizes
from the same exported base frame; a fresh high-resolution render at each size
answers a different question. Label static simulations and actual runtime
captures separately. Enlarging a low-resolution frame cannot restore lost detail.

| Observed problem | First causal repair |
|---|---|
| Source looks coherent, whole character is too small on the desktop | Inspect excessive transparent margins, body occupancy, framing and supported display scale. Preserve aspect ratio and intentional movement/effect space. |
| Source is clear but exported or enlarged frame is soft | Check export resolution, resampling and available pixel detail; improve the authorized asset pipeline, not the head size. |
| Size is sufficient but face or gesture merges with nearby detail | Simplify tertiary texture, separate major shapes/value groups, or revise the key pose while retaining identity cues. |
| The canonical candidate itself has incorrect head/body, shoulder/torso or limb relationships at source size | Redesign its structure using target evidence, then recheck affected poses and claims. Never stretch the bitmap to manufacture a ratio. |
| A derived action pose drifts from an otherwise valid canonical structure | Preserve the canonical identity; redraw the affected semantic key pose or locally repair the affected frame, according to the defect. Recheck neighboring poses and dependent motion before interpolation or expansion. Reopen the canonical only if evidence locates the defect there. |
| An effect makes the character shrink | Preserve character occupancy and repair effect composition/layers within the selected format. |

If readability still needs a proportion change, treat it as a design revision
and use the existing authority/selection rules. Never silently switch an adult
source to Q, change package format, or enlarge an installation as a readability
fix outside the authorized scope.

## Compare, select and retain the result

When the proportion direction is unresolved, make a small, purposeful comparison
before detailed polishing. Hold identity, costume, pose/view, rendering style,
background and displayed body height as consistent as the experiment permits.
Vary the body relationships being tested, and record generation drift that
prevents a clean comparison. Show both equal-height structural views and the
intended desktop-size views, preserving aspect ratio. Do not require a fixed
candidate count or recreate an already selected design to fill a board.

For a source-relative repair, compare the unchanged source and new candidate
at equal visible stature, with aspect ratio and a comparable pose/view retained.
Label hair/ornaments, opaque-background margins and foreshortening that prevent
an anatomical comparison. Describe observed changes in head/face, neck,
shoulders, torso, limbs and garment mass separately. A more elongated silhouette
is not automatically an improvement. Keep static coordination, source/design
agreement, pose-to-pose structure and actual-runtime readability as separate
claims; a pass for one does not establish the others.

The builder and independent reviewer judge the selected route's whole-body
coherence, recognition and desktop readability using the existing identity gate.
An exploratory comparison can answer a proportion preference without passing
full identity, animation or runtime checks; label its scope explicitly. Do not
present a known anatomical defect as a stylistic choice for the user to fix.
Record selection against the exact image/hash, describe why the body works,
and retain unresolved questions. A requested head count is not a measurement;
a preferred silhouette is not approval of face, costume or animation.

## Research basis and limits

- [Clip Studio: Chibi characters](https://www.clipstudio.net/how-to-draw/archives/155423) describes the common 2–4-head range and how torso/leg balance changes the impression. These are illustration heuristics, not a desktop-pet pass rule.
- [VRoid: SD character adjustment](https://vroid.pixiv.help/hc/en-us/articles/360014785994-Adjust-the-parameters-to-easily-create-a-SD-character) treats head size and limb length together when adapting a model.
- [Proko: Idealistic figures](https://www.proko.com/course-lesson/human-proportions-idealistic-figures) distinguishes natural and idealized figure conventions; neither governs every age, build or stylization.
- [Riot: Character art](https://www.riotgames.com/en/artedu/character-art) connects proportion, likeness, credible form and small-model readability, and recommends quick proportion prototypes.

The repair and review guidance above applies these ideas to DesktopCompanion;
it is not a claim that research establishes one ideal desktop-pet head count.
