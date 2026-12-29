# OpenROAD environment setup

Status (2026-12-29): `gcd` completed from RTL to GDS on the x86-64 Linux laptop.
The Mac notes below are kept for reference; no run ever completed there.

## Linux laptop (works, 2026-12-29)

Lenovo IdeaPad, Ryzen 7 4800U (8 cores, 16 threads), 16 GB of RAM, Ubuntu 26.04,
Docker. The ORFS image is `linux/amd64`, so it runs without emulation.

```bash
git clone https://github.com/HaiderIII/Physical-Design.git
cd Physical-Design/orfs-sky130
docker info                # must work without sudo
df -h .                    # 40 GiB free is comfortable, the script stops below 12
free -h                    # the container may use up to 12 GB
docker pull --platform linux/amd64 openroad/orfs:26Q4-847-g6db8d4d4e
scripts/run_orfs.sh gcd
```

`scripts/run_orfs.sh gcd` completed at the first attempt, without any change to the
script: 55 s of flow, 5 s of DRC, 478 MiB peak memory. Only `gcd` has been run.
Results are in `docs/state.md`.

| Item | Version or value |
|------|------------------|
| Ubuntu | 26.04.1, amd64 |
| Docker | 29.1.3, Ubuntu package `docker.io` (not `docker-ce`) |
| git / gh / curl | 2.53.0 / 2.46.0 / 8.18.0 |
| Python | 3.14.4 |
| RAM / swap | 14 GiB visible / 11 GiB |
| ORFS image, OpenROAD, Yosys, KLayout | see the table in "Installation method" |

Notes:
- Docker was already installed, so the official Docker apt repository was not tested.
- `docker` works without sudo because the user is in the `docker` group. That group
  is equivalent to root access.
- The Docker service may show as stopped: its socket starts it on first use.
- The image has no `klayout` command. The DRC uses the KLayout Python module.
- The script does not check the DRC result. Read
  `runs/reports/sky130hd/<design>/base/6_drc_count.rpt`.
- `metadata.json` is not created by the script. Use the ORFS `metadata-generate`
  target; `metadata` also runs a rule check.

### Test bench

See "Test bench" in `docs/state.md`. Pydantic goes in `.venv/`, inside the project: nothing is
installed on the system. `runs/` must be on a disk with 12 GiB free, `/tmp` may be too small.

### Looking at the chip

```bash
scripts/view_gui.sh gcd final               # or floorplan, place, cts, route
scripts/view_gui.sh --gates gcd             # cells, pins and names only
scripts/view_gui.sh --web gcd               # viewer in the browser
scripts/view_gui.sh --gates gcd final clk2p5   # another variant
```

`--web` prints an address with an access token. Do not share it: the viewer gives
access to a Tcl shell. The server only listens on this machine. Ctrl+C stops it.

This opens the OpenROAD GUI from the ORFS image, with timing loaded. Nothing is
installed on the host and `runs/` is mounted read-only. Opened on 2026-12-29 with
`gcd final`, on the Ubuntu Wayland session (through Xwayland).

To see the transistors, use KLayout on the GDS. It was installed on 2026-12-29 at the
owner's request, for viewing only: the flow and the DRC still use the image.

```bash
flatpak install --user flathub de.klayout.KLayout      # 0.30.14, no sudo
mkdir -p runs/klayout
docker run --rm --network none openroad/orfs:26Q4-847-g6db8d4d4e \
    cat /OpenROAD-flow-scripts/flow/platforms/sky130hd/sky130hd.lyp \
    > runs/klayout/sky130hd.lyp                        # sky130 layer names and colours
flatpak run de.klayout.KLayout -ne -l "$PWD/runs/klayout/sky130hd.lyp" \
    "$PWD/runs/results/sky130hd/gcd/base/6_final.gds"  # -ne: read-only
```

## Resuming on the Mac (paused 2026-12-24)

1. Free some disk space: 40 to 50 GiB is a comfortable target (estimate).
2. Log in to the Mac and save open work, then start Docker Desktop. See the
   `WindowServer` problem below.
3. In Docker Desktop, Settings > Resources, set the memory to 12 GB.
4. Pull the image again if it was removed (command below).
5. Run `scripts/run_orfs.sh gcd`. The script has never completed a run, so
   check its output carefully.
6. Then `riscv32i`, a layout image, `scripts/check_env.sh` and the commit.

## Installation method

Prebuilt x86 ORFS image, run by Docker Desktop with Rosetta emulation.

| Item | Value |
|------|-------|
| Image | `openroad/orfs:26Q4-847-g6db8d4d4e` |
| Digest | `sha256:5bfb25c1947395a0dacfe85c369f2c044258e2238dde584c264cb591ee89c8e1` |
| Size on disk | 4.2 GB |
| OpenROAD | 26Q4-4490-g51b519df38 |
| Yosys | 0.68 |
| KLayout | 0.30.14, Python module only (used for GDS and DRC) |
| x86 emulation | Rosetta (`/run/rosetta/rosetta`, CPU vendor `VirtualApple`) |
| Docker VM, as found | 10 CPUs, 14.6 GiB of memory |

```bash
docker pull --platform linux/amd64 openroad/orfs:26Q4-847-g6db8d4d4e
scripts/run_orfs.sh gcd
```

`scripts/run_orfs.sh` pins the digest, caps the container at 12 GB, refuses to
start or stops the run below 12 GiB of free disk, and allows one run at a time.
It completed `gcd` on the Linux laptop on 2026-12-29, never on the Mac.

## Follow the flow and compare runs

```bash
scripts/flow_page.py --watch --open   # then start a run in another terminal
scripts/flow_page.py --open           # one snapshot, no refresh
```

It writes `runs/suivi.html`, a local page with the seven stages, the time and
metrics of each one, charts, a table of all runs and the chip images. Click a
stage for its details. Nothing is sent to the network and `runs/` is only read,
except for that one file. A run is `Valide` only if it passes the rule in
`docs/plan.md`; a missing metric makes it `Échec`, never 0.

Checked on 2026-12-29: two finished runs, a live run, a run killed during
placement, an outdated stage file, and an empty folder.

## Problems

### Docker Desktop killed when the macOS session closed (2026-12-24)

- Symptom: `docker info` failed about 80 seconds after Docker Desktop started.
- Cause: the main thread of `WindowServer` was busy for 40 seconds, so the
  macOS watchdog killed it. macOS then closed the graphical sessions, and
  Docker Desktop with them.
- Not established: whether starting Docker Desktop triggered the hang. It began
  about 40 seconds after the launch, on a Mac that had been up for 20 days.
- Fix: log in to the Mac again, then start Docker Desktop.

### KLayout application not available from Homebrew

The `klayout` cask has been disabled since 2026-10-12 because it does not pass
the macOS Gatekeeper check. The flow itself does not need the application.

## Host (checked 2026-12-24)

| Item | Found |
|------|-------|
| Chip | Apple M4, arm64, 10 cores (4 performance + 6 efficiency) |
| RAM | 16 GB |
| macOS | 27.2.1 |
| Free disk space | 28 GiB of 228 GiB |
| Command Line Tools | 27.2, Apple clang 21.0.0 |
| Homebrew | 7.0.19 |
| git | 2.54.0 |
| python3 | 3.14.2 |
| make | GNU Make 3.81 |
| Docker Desktop | 4.55.0 (client 29.1.3), not running |
| Yosys | 0.60 (Homebrew) |
| OpenROAD, KLayout, ORFS checkout | not found |

## Findings

- `openroad/orfs`: the 1000 most recent image tags are all `linux/amd64`. No
  arm64 image was found.
- OpenROAD release binaries are Linux x86_64 only.
- The OpenROAD build docs cover macOS (Bazel, `bazelisk` from Homebrew). The
  ORFS local install docs list only Ubuntu 24.04 and 26.04 as supported.
- The ORFS docs ask for Yosys 0.68 or newer, so Homebrew Yosys 0.60 is too old
  for a native flow.

## Sources

- <https://hub.docker.com/r/openroad/orfs/tags>
- <https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/master/docs/user>
- <https://github.com/The-OpenROAD-Project/OpenROAD/blob/master/docs/user/Build.md>

## Rebuild and check the PDF notebook
Needs the runs `base` and `clk2p5`, Docker, `latexmk`, `pdftotext` and `mutool`.

```bash
scripts/cahier_mesures.py                              # figures' data, from runs and PDK
(cd docs/cahier-pdf && latexmk -pdf cahier.tex)
scripts/check_cahier.py --self-test                    # about 10 s
```

`check_cahier.py` reads the reports again with its own parser. It recomputes slack, fmax,
utilization and power, compares the figures with LEF and GDS, and matches every number of
the PDF with a source. A number that no rule reads is an error: add a rule in `claims()`.
`--self-test` changes each number in turn and expects an error every time.
Exit codes: 0 correct, 1 error found, 2 a source is missing.
