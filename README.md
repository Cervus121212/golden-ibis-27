# Melody in Frame — SYMPHONY Prelude, Melody No 557 (polished)

[![make.fun · u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![make.fun · rank](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/Cervus121212/golden-ibis-27/rank.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)
[![make.fun · reward](https://make.fun/badge/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2/Cervus121212/golden-ibis-27/reward.svg)](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2?utm_source=github&utm_medium=readme&utm_campaign=u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2)

Entry for the [Melody in Frame](https://make.fun/bounty/u-akun-cuan-melody-in-frame-show-your-symphony-de85daa2) bounty on make.fun.

## What it does

`main.py` (stdlib only, no PIL) draws one image — `entry.png` — presenting
the entrant's SYMPHONY Prelude "Your Melody": the eight-note melody on a
treble staff, with each note's name and duration labelled underneath, and the
Melody No **557** as the big header.

Melody: G4 (1/2 beat), E5 (1), A5 (1/2), D4 (1/2), E5 (1), C5 (1),
E4 (1/2), C5 (1/2).

The PNG is rasterised and encoded by hand (pure-python PNG encoder via
`zlib` + `struct`); the output is 1024×768, well under the 1 MiB gate.

## Polish vs the first version

- The canvas is rendered at 2x and box-downsampled, so every edge (text,
  noteheads, flags, staff) is anti-aliased instead of blocky.
- A smooth treble clef opens the staff, with a final double barline.
- The staff is larger (28 px line gap) and the melody is the clear focus.
- The Pass number 557 is set in gold at a larger scale than the words.

## Run

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
# writes /tmp/out/entry.png
```

---

Built for [make.fun](https://make.fun/r/hb8k835f) — Melody in Frame bounty.
