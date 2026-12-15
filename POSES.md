# Zawi & Tawi – pose library (user-supplied art)

All cut-outs are transparent PNGs. Original sheets are kept next to them.

## Rig (talking / idle / blinking, front view)
- `assets/v2/zawi_cut.png`, `assets/v2/tawi_cut.png` – neutral standing art, rigged by `puppet2.py`
  (ears, arms, legs, tail, head leaves, blinks, happy eyes, lip-sync mouth).

## Key poses (`assets/v3/<name>_<n>.png`)
| n | pose | notes |
|---|------|-------|
| 0 | wave / talk, 3/4 facing right | mouth open |
| 1 | stride (single step) | mouth open |
| 2 | standing smile | Zawi hands clasped |
| 3 | cheer with kick | Tawi: use `tawi_3_nowink.png` (no wink in videos) |
| 4 | surprised "oh!" | hands at chest |
| 5 | shy lean forward | |
| 6 | skip / happy kick | eyes closed happy |
| 7 | singing, hand on chest, arm out | eyes closed |
| 8 | clapping / excited | |

## Walking, facing right (`assets/walk/`)
- `zawi_walk_smile_0..1`, `tawi_walk_smile_0..1` – mouth closed (walking quietly)
- `zawi_walk_talk_0..2`, `tawi_walk_talk_0..6` – mouth open (walking and talking)
- Tawi talk 0–3 are one 4-frame cycle from the same sheet.

## Rules
- No winks in videos (wink is only for the poster).
- Zawi is a girl, Tawi is a boy.

## Tembo the baby elephant (`assets/tembo/tembo_<pose>.png`)
idle (rigged: ear flaps, blinks, talking mouth – `tembo_rig.Tembo`), walk, run, jump, dance, wink (poster only),
laugh (sitting), surprised, thinking, sleep. Walk/run/dance face right: mirror them to face left.

## Twiga the giraffe (`assets/twiga/twiga_<pose>.png`)
idle (rigged: blinks, talking mouth, blue tongue – `tembo_rig.Twiga`; drawn mirrored to face left), walk (faces left),
run, jump, dance, wink (poster only), sit, surprised, thinking, sleep.

## Episodes
- Ep.1 "Meet Twiga!" – `safari.py` (script `safari_script.py`, voices `assets/voice/`)
- Ep.2 "Meet Tembo!" – `tembo_ep.py` (script `tembo_script.py`, voices `assets/voice_ep2/`, make them with `python3 voices.py tembo_script voice_ep2`)
