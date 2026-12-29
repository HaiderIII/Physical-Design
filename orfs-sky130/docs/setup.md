# OpenROAD environment setup

Status (2026-12-29): the project moves to an x86-64 Linux laptop. No design has
been run on any machine yet. The Mac notes below are kept for reference.

## Linux laptop (current target)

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

The script was adapted for Linux on 2026-12-29 but has not been tested there.
After `gcd`, run `riscv32i`.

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
It has not completed a run yet.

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
