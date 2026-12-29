# CLAUDE.md

Guidance for a Claude session that stands this cell up in the Viam sim sandbox. Read README.md for the task.

## The task, short

An injection-moulding press makes mirrored left/right speaker covers, 8 per shot. Its part take-out sets them on a
caged belt that carries them to a nest per lane. Each part is taken from its nest, inspected (missing B-side clips,
flash on the outline), labelled B-side down at the labeler (`label` command), and packed on edge into its lane's
40-pocket tray; flash parts go to the regrind bin, clip defects to the QC-hold tote. The `cell` service books every
part (`score`) and runs the press, belt, tray and pallet swaps and the OEE screen on its own.

## Stand it up (Viam MCP tools)

You need: a Viam organization and location, the Viam MCP server, `python3`, and for the build route `uv`.

1. **Machine.** Create a machine in your org (`create_machine`). Note its machine id and its main part's name
   (`<machine name>-main`; pass it as `part_name` where a tool defaults to `main`).
2. **Scene File** `machine-tending-scene`, version `0.0.4`. Use the public copy in the simulation-assets
   organization (org id `5abeed3c-7781-4841-997c-21dacf8f9837`; pass it as `--file-org` in step 4). Or build it and
   upload it to your own organization under the same name and version:
   ```sh
   scripts/build_assets.sh                    # about 1 min on 8 cores; writes dist/machine-tending-scene.tar.gz
   ```
   Upload it as an archive package (`begin_package_upload`, PUT the file to the returned URL with the returned
   headers, `finalize_package_upload`), then pass your org id as `--file-org`. Never upload to an org you do not
   own, and never re-upload a version that is already published: a changed archive gets a new version.
3. **Inline modules.** Create two Python inline modules on the machine with `create_machine_inline_module`
   (api `rdk:service:generic`): one named `machine-tending-cell`, one named `plant-traffic`. Each call returns a
   module id (`namespace:name-xxxxxx`). From each generated template (`read_inline_module_code`) save its `class`
   line and its `MODEL:` line, without the line-number prefixes, as `template_cell.py` and `template_traffic.py`
   (those two lines are enough), and note the template's integer `version` (not `module_version`): it is the
   `base_version` for step 6.
4. **Config.** Generate the machine config with your ids and set it on the machine (`set_machine_config`, or
   paste it into the builder's JSON view; the builder is the cheaper route, the config is about 90 KB with 439 props
   on `sim-world`). It replaces everything the inline-module step added. `set_machine_config` takes the
   revision from `read_machine_config` and the whole config inline; read it back afterwards and compare:
   ```sh
   python3 scripts/build_config.py --cell-module <cell module id> --traffic-module <traffic module id> \
       --file-org <org id holding the File> -o my-machine.json      # -o is relative to your current directory
   ```
5. **Start** the simulation (`start_simulation`) and wait until `sim-world` answers (`run_docommand` on
   `sim-world` with `{"command": "status"}` shows `booted: true`); about 1-2 minutes, more on a first boot, which
   downloads the module and the File. Then check `read_machine_logs` for `StreamTerminatedError`: a known start-up
   fault of the module; `booted` still reads true but some components (for example the crane or a cup) fail to
   build. After every boot search `read_machine_logs` for `StreamTerminatedError` (and resource build errors other
   than `cell` and `traffic` before step 6); if there are any, stop and start the simulation again. `cell` and `traffic` do not start
   yet (logs: "model ... not registered"): `set_machine_config` turned their modules' reload setting off.
6. **Module sources, with the machine running.** Fill the repo's sources with the templates' class name and MODEL
   line and save each with `update_inline_module_code`, passing the template's version as base_version and the
   machine id. Saving with the machine id deploys the source to the running machine and turns the module's reload
   back on; `cell` and `traffic` start within a minute.
   ```sh
   python3 scripts/inline_source.py module/cell.py template_cell.py > cell_src.py
   python3 scripts/inline_source.py module/traffic.py template_traffic.py > traffic_src.py
   ```
   If the config is set again later, repeat this with a real change to each source (an edit that leaves the source
   the same is refused).
7. The first image from a camera can fail with "no frame available yet": read it again a few seconds later.

To confirm the public File: `viam packages export --org-id 5abeed3c-7781-4841-997c-21dacf8f9837 --name
machine-tending-scene --version 0.0.4 --type archive` downloads it (SHA-256 in docs/sandbox-test.md).

## Check it works

- `run_docommand` on `cell` with `{"command": "status"}`: within a few minutes `shots` counts up and the nests hold
  parts; after about 2 shots `holding` reads `belt full` with 7 queued per lane.
- Camera `view-press` shows the take-out, `view-parts` the nests and parts at the belt end, `view-iso` the cell,
  `view-crane` the crane bay.
- `{"command": "test_fill_tray", "lane": "L", "count": 40}` then `score` after a few seconds: `totals` shows 40
  `packed`, `trays_done` lists the tray, and the full tray stands in the pallet bin.
- `{"command": "mould_change"}`: the crane swaps the moulds in about 6 minutes; `status` shows `busy` and
  `holding: mould change` meanwhile and `mould` changes from `m1` to `m2`; `view-crane` shows the crane.
- `traffic`: `{"command": "status"}` shows the legs counting up.

## Rules for working in this repo

- Generated files: `machine.json` comes from `scripts/build_config.py`; run `--check` after changes.
- Assets come only from `assets/` and `scripts/fetch_sources.py`. Do not add third-party meshes or textures unless
  their licence allows redistribution; record them in NOTICE.md.
- The sim bills while it runs: stop it (`stop_simulation`) when you are done.
- Each `set_prop_pose` costs about 5.5 ms of sim loop; keep per-frame prop moves out of new behaviour.
