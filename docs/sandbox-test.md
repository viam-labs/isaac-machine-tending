# Sandbox test

Fresh Claude sessions, each given only this repository (cloned through the maintainer's GitHub login while the repo
was private) and CLAUDE.md, stood the cell up on new machines in the Viam sim sandbox and ran the checks below.
Test 2 is the record for the setup steps as published; test 1 found the problems that test 2 confirms fixed. (The
tests ran against an earlier private history of this repository, replaced by a single commit before publication.)

| Item | Test 2 (current steps) | Test 1 |
|---|---|---|
| Date (UTC) | 2026-12-29 00:52-01:21 | 2026-12-29 00:04-00:28 |
| Repository revision | same assets and `machine.json` as this commit; since then CLAUDE.md wording refined from its notes and two `module/cell.py` changes (see "Not covered") | an earlier revision |
| Module | `viam-labs:isaac-sim` 0.0.8 | same |
| Machine | `machine-tending-clean-2` (d2d9b846-32cc-42c3-af94-c09799473dad) | `machine-tending-clean` (aa2b0a6d-9546-4d19-b607-bd44da7745ee) |
| Inline modules | `simulation-assets:machine-tending-cell-65c57a`, `simulation-assets:plant-traffic-0ba2ab` | `...-cell-de0c67`, `...-traffic-da3e94` |
| Scene File | `5abeed3c-7781-4841-997c-21dacf8f9837/machine-tending-scene` 0.0.4, the public copy (nothing uploaded) | same |
| Boot | first boot playing after about 1 min 13 s (inferred from the loop counter), `booted` confirmed by about 1 min 41 s to 2 min 1 s (polled); `StreamTerminatedError` on 4 of 25 components (crane-trolley, crane-hoist, cup-l1, view-crane) with `booted: true`; stopped and started: second boot clean, playing after about 1 min 6 s | about 75 s to playing (inferred from the loop counter); no `StreamTerminatedError` |
| Real time | `sim-world` status RTF 1.00087, loop 33.3 ms, 30 Hz render; sim/wall 0.980 over the whole run | RTF 1.0008 |

Scene File SHA-256: 727392e6dd627ecbc1de69513adedfa69df8b7ced09768650cdde79df43bbe22, organization simulation-assets
(`5abeed3c-7781-4841-997c-21dacf8f9837`). A rebuild with `scripts/build_assets.sh` from this repository gives the
same scene, but its SHA-256 can differ between build environments: a few USD files can write some numbers in a
different format while every value stays the same.

## Checks (test 2)

| Check | Result |
|---|---|
| `cell` status | fresh at start; at 2 shots `holding: belt full`, 7 queued per lane |
| `oee` first | availability 1, booked 0 |
| nest part moved to the floor, `score` | booked `lost` at [-1000, 2000, 0] |
| next nest part held on the labeler pad | listed under `unbooked` at [440, 0, 800]; `label` returned ok with that part |
| `test_fill_tray` L 40, `score`, `oee` | totals packed 40 (lost 1); one tray `tray_full_L_00`, bad 0, in pallet slot 0; oee booked 41, packed 40, quality 0.9756 |
| `mould_change` | `busy` and `holding: mould change` on every poll; mould m1 -> m2 in 5.5-6.5 min |
| `traffic` status twice, 6.5 min apart | legs 90/16/13/15 -> 195/36/28/32, no errors |
| pool parts `spkL_50`..`spkL_59` | all z about 0 m, none below -0.05 |
| cameras | every read worked first time (`view-parts` shows the nests best) |

Development measurement: RTF 0.976 over 300 s with the shot cycle running and one view camera read at 2 Hz.

## Test 1 findings, fixed before test 2

- `set_machine_config` turns the inline modules' reload off, so they did not start until a source was saved with the
  machine id: CLAUDE.md now saves the sources with the machine id after the simulation starts (test 2: `cell`
  serving 11 s after the save).
- `holding` read "belt full" during a mould change; `oee` forgot packed parts after a tray swap; `build_config.py -o`
  wrote into the repo root: fixed (test 2 checks 5 and 6).
- The `view-crane` read in test 1 was inconclusive; test 2 used the status replies for the mould change.

## Cross-org load

A machine in a second organization loaded the public File: its logs show the URDF imports from
`.../5abeed3c-...-machine-tending-scene-0_0_4/` and a `view-iso` frame shows the scene (2026-12-28 23:46 UTC). The same
check with the File still private failed with `package config validation error; skipping`.

## Not covered

- The clean tests booked `packed` and `lost` only. `packed_bad`, `scrapped_ok` and `scrapped_wrong` were booked on the
  development machine (parts moved into each bin and pocket by `set_prop_pose`), not in a clean test. A tray swap with
  a `packed_bad` part (non-zero `bad`) has not been run.
- Two small `cell` changes after test 2 (a mould change that starts during a shot keeps its down time; a failed mould
  change releases the press hold) were checked by reading and by a logic test with stubbed calls. The published
  `module/cell.py` was saved as an inline module and ran for 25 minutes on the development machine with an external
  client working the cell (13 parts booked: 12 `packed`, 1 `scrapped_ok` into the QC-hold tote; seated origins 0-23 mm
  above the reference height); no mould change was run there.

- The build-and-upload route was run on a separate build machine from a clean tree (54 s), not by the test sessions.
