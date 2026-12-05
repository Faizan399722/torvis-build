"""BUILD 38 — ARM RE-CUT (OPTION B) + IDLE ARMS STAY ATTACHED.

Faizan (2026-12-04) reported two things.

1. ARM RE-CUT, OPTION B (both arms). During wave, the black part
under the arm (shirt) moved WITH the arm (left arm); on the right
arm the black shirt part under the arm separated from the shirt.
Root cause (diagnosed 2026-12-02): BOTH arm parts contained a
black TRIANGLE of shirt/shoulder above the white hand — the
shirt's diagonal shoulder edge — which swung with the arm.
Faizan picked option B: each arm keeps ONLY the white hand plus
a black strip exactly hand-width above it (a narrow sleeve).
Everything else black in the arm part (the diagonal shoulder
triangle) is REMOVED from the arm part and mirrored back into
the body part, so the shirt stays complete in the body.

The re-cut (pixel coordinates in the 576x736 part images):
* ArmL band (white-hand width): x 112-159 (48 px).
* ArmR band (white-hand width): x 416-455 (40 px).
* Strip rows: y 448-479 (32 rows, fully black in the band).
* Hand rows: y >= 480 (kept whole — white hand + black outline).
* Removed from each arm and added to the body at the same
  coordinates: every other black pixel (the diagonal triangle
  above the strip and the triangle parts outside the band).
* Rest-pose composite is pixel-identical to before the re-cut
  (verified: 0 differing pixels).

2. IDLE ARMS STAY ATTACHED. When the character stood in one
place he kept moving slightly and his arms separated from his
body — but he is ONE whole body, not separate parts. Root cause:
the idle sway rotated ONLY bodyG (lean) and scaled ONLY bodyG
(breathing), while the arms are separate groups that did not
follow — so the body's shoulders moved away from the arms and
a gap opened at the shoulders (up to ~15 image px on the lean).
Fix (in dextor-cat.src.html, idle block only):
* The dance lean is on charG now (the whole character), not
  bodyG — the arms, legs and body all lean together, no gap.
  Lean angle, groove rate, head tilt and tail swing unchanged.
* The breathing scale is applied to the arms too (same factor
  as the body), so the whole character breathes as one body.
* resetPose resets the arm scales to 1.
The dance/sway itself is unchanged (video-verified); only the
arms stop detaching.

Pure-logic module: no imports with side effects, no windows.
The constants below are the re-cut geometry, so tests can
import them instead of hard-coding pixel coordinates.
"""

BUILD38_MARKER = ("BUILD 38 — ARM RE-CUT OPTION B (narrow sleeve) + "
                  "IDLE ARMS STAY ATTACHED (whole-character sway)")

# Part-image size (all six parts are full-size planes).
PART_W = 576
PART_H = 736

# Option B re-cut geometry (pixel coordinates in the 576x736
# part images). The band is the white hand's width; the strip is
# the rows where the band is fully black; the hand is kept whole.
# ArmL: white hand x 112-159 (48 px). ArmR: white hand x 416-455
# (40 px). Strip rows y 448-479 (32 rows) for both arms.
# Hand rows y >= 480 (white hand + black outline) are kept whole.
ARML_BAND = (112, 160)   # x range [112, 160), width 48
ARMR_BAND = (416, 456)   # x range [416, 456), width 40
STRIP_Y0 = 448
STRIP_Y1 = 480           # strip rows [448, 480)
HAND_Y0 = 480            # hand rows y >= 480 kept whole

# Idle-attachment tolerances. The dance lean moves the whole
# character (charG), so the lean contributes no gap; the only
# residual is the breathing scale (body scales around the hips
# while the arm pivots sit at the wrists), ~0.006 scene units
# (~2 image px, sub-pixel on screen). The test tolerance of
# 0.01 scene units (~3 image px) passes the fixed code and fails
# the old code (which opened a gap up to ~0.049 units, ~15 px).
IDLE_GAP_TOLERANCE = 0.01
# The old (broken) idle opened a gap of this size on the lean.
IDLE_GAP_OLD_MAX = 0.04
