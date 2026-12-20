# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Task 8 long-run campaign (ruling R23): the slow loop runs, --jobs simulations at a
time (default 4) with one ngspice thread each: 4 busy threads.

    nohup .venv/bin/python analog/sim/loop_campaign.py [--jobs N] &

Each item is a test_loop run function; its bits land in the loop_tb disk cache
(.cache/loop/), so a crash or restart just resumes (cached items are skipped). After every
item analog/results/loop.txt / loop_psd.png are rewritten (PENDING for what is missing).
Log: .cache/loop/campaign.log (append). PID: .cache/loop/campaign.pid. The last line is
"CAMPAIGN DONE" when the queue is empty. Pause without losing work:
docker pause $(docker ps -qf name=ttgf-spice), and docker unpause the same way.

Order (R23): typical 1024 -> ss/125 -> ff/-40 -> the other 27 C corners -> ss/-40 -> ff/125 ->
clkgen + its ideal twin (128, noise off) -> CM +- -> idle -> recovery.
ETA per item: bits x the measured cost (0.47 s/bit ideal, 1.81 s/bit clkgen, reltol 1e-4).
"""
import argparse
import os

os.environ.setdefault("SIM_THREADS", "1")       # before spice.py is imported
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loop_tb as L  # noqa: E402
import test_loop as T  # noqa: E402

LOG = os.path.join(L.CACHE_DIR, "campaign.log")
PID = os.path.join(L.CACHE_DIR, "campaign.pid")
S_PER_BIT = {"ideal": 0.47, "clkgen": 1.81}


def queue():
    """(name, run fn, args, kwargs, n_out for SNDR or None, bits, clocks)."""
    NT, NS, NC = T.N_TYP, T.N_SHORT, T.N_CLK
    q = [("typical 27 1024", T.tone_run, (NT,), {}, NT, L.n_bits(NT), "ideal")]
    corners = [("ss", 125), ("ff", -40)] + [(c, 27) for c in ("typical", "ff", "ss", "fs", "sf")] \
        + [("ss", -40), ("ff", 125)]
    q += [(f"corner {c} {t}", T.tone_run, (NS, c, t), {}, NS, L.n_bits(NS), "ideal")
          for c, t in corners]
    q += [("clkgen 128 noise off", T.tone_run, (NC,), dict(clocks="clkgen", noise=False), NC,
           L.n_bits(NC), "clkgen"),
          ("ideal 128 noise off", T.tone_run, (NC,), dict(noise=False), NC, L.n_bits(NC),
           "ideal")]
    cm = T.S["loop.cm_offset_mv"] * 1e-3
    q += [(f"cm {v * 1e3:+.0f} mV", T.tone_run, (NS,), dict(cm_v=v), NS, L.n_bits(NS), "ideal")
          for v in (cm, -cm)]
    q += [("idle", T.idle_run, (), {}, None, L.n_bits(NS), "ideal"),
          ("rail diff", T.rail_run, ("diff",), {}, None, T.N_REC, "ideal"),
          ("rail cm", T.rail_run, ("cm",), {}, None, T.N_REC, "ideal"),
          ("overload", T.overload_run, (), {}, None, T.N_REC, "ideal")]
    return q


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    with open(LOG, "a") as f:
        f.write(line + "\n")
    print(line, flush=True)


def is_cached(fn, a, k):
    old, L.CACHE_ONLY = L.CACHE_ONLY, True
    try:
        fn(*a, **k)
        return True
    except L.Pending:
        return False
    finally:
        L.CACHE_ONLY = old


def work(name, fn, a, k, n_out, bits, clocks):
    """One item, in its own process (loop_tb.CACHE_ONLY is a module global)."""
    log(f"RUN  {name}: {bits} bits")
    t0 = time.time()
    r = fn(*a, **k)
    extra = f", SNDR {L.sndr(r['bits'], n_out):.2f} dB" if n_out else ""
    log(f"DONE {name}: {(time.time() - t0) / 3600:.2f} h{extra}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    os.makedirs(L.CACHE_DIR, exist_ok=True)
    open(PID, "w").write(f"{os.getpid()}\n")
    q = queue()
    todo = [it for it in q if not is_cached(*it[1:4])]
    eta = sum(it[5] * S_PER_BIT[it[6]] for it in todo) / 3600
    log(f"START pid {os.getpid()}: {len(q)} items, {len(todo)} to run, {eta:.1f} sim-h, "
        f"{args.jobs} at a time")
    with ProcessPoolExecutor(args.jobs) as ex:
        runs = {ex.submit(work, *it): it[0] for it in todo}
        for f in as_completed(runs):
            if f.exception():
                log(f"FAIL {runs[f]}: {''.join(traceback.format_exception(f.exception()))}")
            try:
                T.write_results()
            except Exception:
                log(f"FAIL write_results: {traceback.format_exc()}")
    log("CAMPAIGN DONE")


if __name__ == "__main__":
    main()
