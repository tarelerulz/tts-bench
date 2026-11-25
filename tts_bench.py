#!/usr/bin/env python3
"""tts_bench.py - fair, repeatable speed test for command-line TTS engines (audiocpp_cli style command line).

What it measures: wall time of ONE complete synthesis process (start -> model load -> speech -> WAV written),
for each engine, on the same fixed texts, same threads, runs interleaved (A B A B ...) so heat / background
noise hits every engine equally. First round is thrown away. Reports median, best, 90th percentile, and
real-time factor (time / audio length; below 1.0 = faster than speaking). Also checks the audio is real
(length within 5% between engines) and logs CPU model, governor, clock, temperature and throttling.

Usage:
  python3 tts_bench.py --model PATH_TO_GGUF_DIR --espeak-lib libespeak-ng.so --espeak-data espeak-ng-data \
      --engine stock=/path/to/audiocpp_cli --engine fast=/path/to/hn-fast [--threads 1,4] [--runs 11]
Needs only Python 3 (standard library). Close other programs first; use the performance governor.
"""
import argparse, hashlib, json, os, platform, random, statistics as st, subprocess, sys, tempfile, time, wave

TEXTS = {
 "short (1 clause)": "Good morning, the meeting has moved to three o'clock.",
 "sentence": "The quick brown fox jumps over the lazy dog, and then it runs across the wide green field before evening comes.",
 "paragraph": ("Thank you for your message. I looked at the proposal last night and I think the plan is sound, "
   "but the schedule is tight. If we can move the review to Thursday, the team will have time to finish the tests. "
   "Please let me know whether that works for you."),
 "long (email)": ("Hello everyone. I wanted to give you a short update on where the project stands. The first version "
   "is working on the small board, and the speech starts within a fraction of a second after the text arrives. "
   "We measured it on ordinary hardware with no graphics card, using only the four processor cores. "
   "The next step is to compare it with other voices on the same machine, so that anyone can repeat the test. "
   "If the numbers look different on your machine, please send them back with the output of this script. "
   "Finally, remember that quality matters as much as speed, so we should listen to the audio before we decide. "
   "Thanks again for your help, and have a good weekend."),
}

def sh(c):
    try: return subprocess.run(c, shell=True, capture_output=True, text=True, timeout=5).stdout.strip()
    except Exception: return ""

def machine():
    m = {"model": sh("cat /proc/device-tree/model | tr -d '\\0'") or platform.processor(),
         "cpu": sh("lscpu | grep -m1 'Model name' | cut -d: -f2").strip(),
         "cores": os.cpu_count(), "kernel": platform.release(),
         "governor": sh("cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
         "mhz_now": sh("cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"),
         "ram_kb": sh("grep MemTotal /proc/meminfo | awk '{print $2}'"),
         "load": os.getloadavg()}
    return m

def temp(): 
    t = sh("cat /sys/class/thermal/thermal_zone0/temp"); return int(t) / 1000 if t.isdigit() else None
def throttled(): return sh("vcgencmd get_throttled 2>/dev/null")

def wav_ms(p):
    with wave.open(p) as w: return w.getnframes() / w.getframerate() * 1000

def main():
    a = argparse.ArgumentParser()
    a.add_argument("--model", required=True); a.add_argument("--espeak-lib", required=True); a.add_argument("--espeak-data", required=True)
    a.add_argument("--engine", action="append", required=True, help="name=/path/to/cli (repeat)")
    a.add_argument("--threads", default="1,4"); a.add_argument("--runs", type=int, default=11)
    a.add_argument("--extra", action="append", default=[], help="extra CLI args, e.g. --extra '--backend cpu'")
    a.add_argument("--out", default="tts_bench_results.json"); a.add_argument("--seed", type=int, default=1)
    o = a.parse_args()
    engines = dict(e.split("=", 1) for e in o.engine)
    random.seed(o.seed); tmp = tempfile.mkdtemp(prefix="ttsbench-")
    info = {"machine": machine(), "temp_start_C": temp(), "throttled_start": throttled(),
            "engines": {k: {"path": v, "sha256": hashlib.sha256(open(v, 'rb').read()).hexdigest()[:16]} for k, v in engines.items()}}
    print(json.dumps(info["machine"]), flush=True)
    if info["machine"]["load"][0] > 0.5: print("WARNING: load average %.2f - close other programs for a fair test" % info["machine"]["load"][0])
    def cmd(path, text, out, th):
        c = [path, "--task", "tts", "--family", "sanotts", "--model", o.model, "--backend", "cpu", "--threads", str(th),
             "--session-option", "sanotts.espeak_library_path=" + o.espeak_lib, "--session-option", "sanotts.espeak_data_path=" + o.espeak_data,
             "--text", text, "--out", out]
        for e in o.extra: c += e.split()
        return c
    results = {}
    for th in [int(x) for x in o.threads.split(",")]:
        for tname, text in TEXTS.items():
            t = {k: [] for k in engines}; aud = {}
            for r in range(o.runs + 1):
                order = list(engines); random.shuffle(order)
                for k in order:
                    out = os.path.join(tmp, f"{k}.wav")
                    t0 = time.perf_counter()
                    p = subprocess.run(cmd(engines[k], text, out, th), capture_output=True)
                    dt = (time.perf_counter() - t0) * 1000
                    if p.returncode != 0: sys.exit(f"{k} failed: {p.stderr.decode()[-300:]}")
                    if r > 0: t[k].append(dt)          # round 0 = warm-up, discarded
                    aud[k] = wav_ms(out)
            ref = list(aud.values())[0]
            same = all(abs(v - ref) / ref < 0.05 for v in aud.values())
            row = {}
            for k in engines:
                s = sorted(t[k]); row[k] = {"median_ms": round(st.median(s)), "best_ms": round(s[0]), "p90_ms": round(s[int(0.9 * (len(s) - 1))]),
                                           "audio_ms": round(aud[k]), "rtf": round(st.median(s) / aud[k], 4), "all_ms": [round(x) for x in t[k]]}
            results[f"{th} thread(s) | {tname}"] = {"engines": row, "audio_length_agrees_5pct": same}
            names = list(engines)
            line = "  ".join(f"{k} {row[k]['median_ms']:>5} ms (RTF {row[k]['rtf']})" for k in names)
            sp = (" -> %s is %.2fx" % (names[-1], row[names[0]]["median_ms"] / row[names[-1]]["median_ms"])) if len(names) > 1 else ""
            print(f"{th}t {tname:18} audio {ref/1000:5.1f} s  {line}{sp}{'' if same else '  !! AUDIO LENGTH DIFFERS'}", flush=True)
    info.update(results=results, temp_end_C=temp(), throttled_end=throttled())
    print("temp %s -> %s C, throttled flags %s -> %s (0x0 = never throttled)" % (info["temp_start_C"], info["temp_end_C"], info["throttled_start"], info["throttled_end"]))
    json.dump(info, open(o.out, "w"), indent=1); print("saved", o.out)
main()
