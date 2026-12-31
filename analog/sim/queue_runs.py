# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Runs a list of simulation commands, a few at a time, without overloading this PC.

    .venv/bin/python analog/sim/queue_runs.py LIST        # one command per line; # = comment

The PC has crashed under heavy simulation load (2026-12-27). So at most LIMIT simulations at a time,
counting those of other jobs, and BUSY_LIMIT while the graphics card draws more than GPU_W (someone
plays): then the newest of our own are paused. Commands are read again before every start, so the
list may grow or be reordered. A finished command is noted in LIST.done and skipped on a restart."""
import os
import shlex
import subprocess
import sys
import time

LIMIT, BUSY_LIMIT, GPU_W = 4, 2, 100
SMI = "/usr/lib/wsl/lib/nvidia-smi"


def gpu_busy():
    try:
        out = subprocess.run([SMI, "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=20).stdout
        return float(out.split()[0]) > GPU_W
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return False


def containers():
    """[(name, paused)] of every running simulation, newest first."""
    out = subprocess.run(["docker", "ps", "--filter", "name=ttgf-spice-", "--format",
                          "{{.Names}} {{.Status}}"], capture_output=True, text=True).stdout
    return [(ln.split()[0], "Paused" in ln) for ln in out.splitlines()]


def main(path):
    done_path, jobs, busy_since = path + ".done", {}, 0
    env = {**os.environ, "SIM_THREADS": "1", "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"}
    while True:
        if gpu_busy():
            busy_since = time.time()
        limit = BUSY_LIMIT if time.time() - busy_since < 300 else LIMIT
        for cmd, (p, t0) in list(jobs.items()):
            if p.poll() is not None:
                del jobs[cmd]
                with open(done_path, "a") as f:
                    f.write(f"{p.returncode}\t{(time.time() - t0) / 60:.0f} min\t"
                            f"{time.strftime('%F %H:%M')}\t{cmd}\n")
                    f.flush()
                    os.fsync(f.fileno())
        cs = containers()
        ours = [c for c in cs if any(c[0].startswith(f"ttgf-spice-{p.pid}-") for p, _ in jobs.values())]
        active = sum(not paused for _, paused in cs)
        if active > limit and (run := [n for n, paused in ours if not paused]):
            subprocess.run(["docker", "pause", run[0]], capture_output=True)
        elif active < limit and (held := [n for n, paused in ours if paused]):
            subprocess.run(["docker", "unpause", held[-1]], capture_output=True)
        else:
            with open(path) as f:
                todo = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
            done = {ln.rstrip("\n").split("\t")[3] for ln in open(done_path)} \
                if os.path.exists(done_path) else set()
            todo = [c for c in todo if c not in done and c not in jobs]
            starting = len(jobs) - len(ours)               # started, simulation not yet there
            if todo and active + starting < limit:
                log = open(path + ".log", "a")
                jobs[todo[0]] = (subprocess.Popen(shlex.split(todo[0]), stdout=log, stderr=log,
                                                  env=env, preexec_fn=lambda: os.nice(10)), time.time())
            elif not todo and not jobs:
                return
        time.sleep(15)


if __name__ == "__main__":
    main(sys.argv[1])
