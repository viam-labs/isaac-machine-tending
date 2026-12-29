# Injection-moulding cell: speaker-cover inspection and packing

A simulated plant bay for the [`viam-labs:isaac-sim`](https://app.viam.com/module/viam-labs/isaac-sim) module. An
injection-moulding press makes dash speaker covers, mirrored left and right, eight per shot (4 L + 4 R). Its part
take-out lifts each shot off the mould and sets the parts A-side up in two lanes on a short caged belt, which carries
them to a nest at the belt end. The task is what happens to each part after that.

![The speaker-cover cell: press, caged belt, carts, labeler and pallet bin](docs/img/cell.jpg)

## The task

For each part on a lane's nest:

1. Take the part from the nest.
2. Inspect it. Two defects occur: missing assembly clips on the B-side, and flash (thin excess plastic) on the outline.
3. Label it on the B-side: hold it B-side down on the print-and-apply labeler's pad, then trigger the labeler
   (`label` command on the `cell` service).
4. Good parts go into the lane's 40-pocket tray on its roll cart (4 rows x 10 slots, 32 mm slots), standing on edge,
   long side vertical, B-side facing outboard (+y for the left lane's cart, -y for the right lane's). Flash parts go
   into the lane's regrind bin; parts with missing clips go into the lane's red QC-hold tote.
5. A tray with 40 parts moves on its own to the pallet-size bin behind the carts; when the bin holds 12 trays it
   gets a pallet label and is exchanged.

**Done**, for one tray: 40 good, labelled parts of the lane's hand seated in the lane's tray, every defective part
in its bin, no part on the floor.

![Parts on the belt, the nests and the labeler](docs/img/belt-and-nests.jpg)

![Parts at the belt end: good covers A-side up, one with flash fins on its outline (centre), one B-side up showing its assembly clips, two of them missing (back)](docs/img/parts-and-defects.jpg)

![A tray filling: parts stand on edge in the 40 pockets](docs/img/tray-filling.jpg)

## What is in the scene

- **Plant bay:** blockwork and insulated panel walls, steel portal frames, a corrugated roof deck with joists and
  skylights, linear high-bay lamps, two roll-up dock doors, zone signs and column ID plates, a baked concrete floor
  with joints, stains and tyre marks, floor paint, guard rail, bollards, racks, safety gear and bins.
- **Speaker-cover cell:** the press with its moving platen and part take-out (traverse, kick, two-stage telescopic
  vertical, tilt, 8 suction cups), the belt inside a 2 m mesh cage with a door and a mesh tunnel at the belt
  end, two nests, the labeler, two roll carts with trays, regrind bins, QC-hold totes, the pallet bin with its
  tray labeler, an OEE screen, a work instruction board, a mid-height fence with a pallet-jack gate.
- **Crane bay:** a 20 t double-girder bridge crane on its own runway, a mould rack with the second mould set.
- **Two more press lines** (glove-box door and door panel) as static layout.
- **Plant traffic:** a forklift on a loop down the main aisle, two walkers, a person with a pallet jack.

| | |
|---|---|
| ![Press and part take-out](docs/img/press-and-take-out.jpg) | ![Main aisle](docs/img/plant-aisle.jpg) |
| ![Roof, frames and wall panels](docs/img/building.jpg) | ![Crane bay](docs/img/crane-bay.jpg) |
| ![OEE screen](docs/img/oee-screen.jpg) | |

## What moves on its own

The `cell` service runs the cell without anyone working it:

- **Shot cycle** (about 45 s): cool, open the platen, take-out in, lift the 8 parts, out, close, set them down on
  the belt. The belt carries each lane's batch to the back of its queue.
- **Belt-full hold:** the next shot starts only when both lanes' queues hold 4 parts or fewer. With nobody taking
  parts, each lane ends at the nest part plus 7 queued (16 parts on the belt) and the press waits
  (`status` shows `holding: belt full`). It starts the next shot when both lanes are down to 4 queued again, so 3 parts must leave each nest.
- **Tray swap** at 40 parts, **pallet swap** at 12 trays (both scripted moves of the tray and label props), the
  **OEE screen**, and a **crane mould change** on request (`mould_change`).
- **Plant traffic** (the `traffic` service) loops all the time.

![Shot cycle from an empty belt: the take-out sets each shot down and the belt fills (6x speed)](docs/gifs/shot-cycle.gif)

![Mould change by crane (24x speed)](docs/gifs/mould-change.gif)

![Plant traffic in the main aisle (8x speed)](docs/gifs/plant-traffic.gif)

Moving machinery and traffic appear as `arm` and `gripper` components in the config because that is how the
`viam-labs:isaac-sim` module drives jointed models: the part take-out (`part-takeout`, its eight suction cups
`cup-l0` .. `cup-r3`), the crane (`crane-bridge`, `crane-trolley`, `crane-hoist`), and the forklift, walkers and
pallet jack (one timed joint move per leg costs far less sim time than moving props every frame).

## Scoring

The `cell` service watches every part that leaves a nest and books it once, when it comes to rest (two equal pose
reads, 1 s apart):

| Outcome | Rule |
|---|---|
| `packed` | good part, labelled, of the tray's hand, at rest in a pocket: origin (the part's B-side clip tips) within 25 mm of the pocket's seat across the slot and 60 mm along it, from 20 mm below to 25 mm above it; long side within 20 degrees of vertical; B-side within 30 degrees of outboard |
| `packed_bad` | at rest in a pocket but a defect, the wrong hand, unlabelled, or outside the orientation bands |
| `scrapped_ok` | flash part in a regrind bin, clip defect in a QC-hold tote |
| `scrapped_wrong` | a good part in either bin, or a defect in the wrong one |
| `lost` | at rest below 0.3 m, outside every bin, pocket and the belt |

`score` returns running totals per outcome since the last reset, the bookings still in the cell, parts at rest
where no rule applies yet (`unbooked`, with their positions) and the finished trays. `oee` returns availability (time not held for a fault or mould
change), performance (booked parts x 40 s ideal / available time) and quality (packed / booked). A tray that holds
a `packed_bad` part still swaps at 40 and counts against quality.

Labelled means the `label` command found the part over the labeler pad, B-side down (within 40 mm, from 2 mm below to 15 mm above
the pad, B-side within 20 degrees of down).

## The `cell` service

| Command | Does |
|---|---|
| `{"command": "status"}` | nests, queue lengths, parts in play, tray fill, pallet, shots, mould, `holding` |
| `{"command": "score"}` | booked outcomes |
| `{"command": "oee"}` | OEE figures |
| `{"command": "start"}` / `{"command": "stop"}` | auto shot cycle on or off |
| `{"command": "shot"}` | one shot now |
| `{"command": "label"}` | labeler trigger (one pad serves both lanes) |
| `{"command": "mould_change"}` | swap the mould set with the one in the rack (about 6 minutes) |
| `{"command": "reset"}` | world reset, fresh state |
| `{"command": "test_fill_tray", "lane": "L", "count": 40}` | test helper: seats labelled good parts in the tray, booked like any part |

Part names are `spkL_00` .. `spkL_59` and `spkR_00` .. `spkR_59`; their poses come from `sim-world`
(`get_prop_pose`). Cameras `view-*` give fixed views of the cell.

## Run it

[CLAUDE.md](CLAUDE.md) has the steps for the Viam sim sandbox: build or fetch the scene File, create the two inline
modules from `module/`, fill in `machine.json`, start the simulation.

## Assets and licences

Everything is built by the code in `assets/`: procedural geometry and URDFs, under Apache-2.0. Third-party parts:
ambientCG CC0 texture sets and the DejaVu fonts for sign faces, downloaded at pinned versions by
`scripts/fetch_sources.py` (see [NOTICE.md](NOTICE.md); the DejaVu licence text ships in the scene File as
`DEJAVU-LICENSE.txt`, copied from the pinned release). No third-party meshes or scenes are used.

## Limits

- Defect truth is readable from `machine.json` (the part variant file of each pool slot, drawn from `--seed`).
- Parts move along the belt as teleported props in steps, not on a driven belt surface.
- The two other press lines are static.
- The pallet exchange and tray swap are scripted prop moves; the pallet-jack walker is not tied to them.
- Real time: RTF 0.976 measured over 300 s with the shot cycle running and one view camera read at 2 Hz; each
  camera adds render time while it is read.

[Sandbox test notes](docs/sandbox-test.md)
