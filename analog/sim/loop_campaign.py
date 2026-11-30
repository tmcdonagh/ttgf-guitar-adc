# SPDX-FileCopyrightText: © 2026 Thomas McDonagh
# SPDX-License-Identifier: Apache-2.0
"""Task 8 long-run campaign (ruling R23): the slow loop runs, ONE simulation at a time.

    nohup .venv/bin/python analog/sim/loop_campaign.py [--wait-pid PID] &

Each item is a test_loop run function; its bits land in the loop_tb disk cache
(.cache/loop/), so a crash or restart just resumes (cached items are skipped). After every
item analog/results/loop.txt / loop_psd.png are rewritten (PENDING for what is missing).
Log: .cache/loop/campaign.log (append). PID: .cache/loop/campaign.pid. The last line is
"CAMPAIGN DONE" when the queue is empty. --wait-pid: wait for another process (e.g. a run
started by hand on the same deck) to exit first, then use its cached result.

Order (R23): typical 1024 -> ss/125 -> ff/-40 -> the other 27 C corners -> ss/-40 -> ff/125 ->
clkgen + its ideal twin (128, noise off) -> CM +- -> idle -> recovery.
ETA per item: bits x the measured cost (0.47 s/bit ideal, 1.81 s/bit clkgen, reltol 1e-4).
"""
import argparse
import os
import sys
import time
import traceback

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-pid", type=int, default=0)
    args = ap.parse_args()
    os.makedirs(L.CACHE_DIR, exist_ok=True)
    open(PID, "w").write(f"{os.getpid()}\n")
    q = queue()
    todo = [it for it in q if not is_cached(*it[1:4])]
    eta = sum(it[5] * S_PER_BIT[it[6]] for it in todo) / 3600
    log(f"START pid {os.getpid()}: {len(q)} items, {len(todo)} to run, ~{eta:.1f} h serial")
    if args.wait_pid:
        log(f"waiting for pid {args.wait_pid}")
        while os.path.exists(f"/proc/{args.wait_pid}"):
            time.sleep(60)
        log(f"pid {args.wait_pid} gone")
    for name, fn, a, k, n_out, bits, clocks in q:
        if is_cached(fn, a, k):
            log(f"SKIP {name} (cached)")
            continue
        log(f"RUN  {name}: {bits} bits, ETA {bits * S_PER_BIT[clocks] / 3600:.1f} h")
        t0 = time.time()
        try:
            r = fn(*a, **k)
            extra = f", SNDR {L.sndr(r['bits'], n_out):.2f} dB" if n_out else ""
            log(f"DONE {name}: {(time.time() - t0) / 3600:.2f} h{extra}")
        except Exception:
            log(f"FAIL {name}: {traceback.format_exc()}")
        try:
            T.write_results()
        except Exception:
            log(f"FAIL write_results: {traceback.format_exc()}")
    log("CAMPAIGN DONE")


if __name__ == "__main__":
    main()
