# TTS speed test kit

`tts_bench.py` times complete one-shot synthesis runs of any audiocpp_cli-style TTS command on identical texts.
Interleaved randomized order, warm-up round dropped, median/best/p90 + real-time factor, audio-length sanity check,
CPU/governor/temperature/throttle log. Standard-library Python only. See the docstring for the command line.

## How to read it
- RTF 0.0039 = 1 s of speech takes 3.9 ms to make. Lower = faster. Speedup = other engine's median / this engine's median.
- Includes process start + model load (what a one-shot command costs). Kept-loaded server numbers are lower and are NOT in this test.
- Run on an idle machine, performance governor. Send back the JSON: it records the machine and binary hashes.
- This tests SPEED only. Listen to the WAVs (they are written to a temp folder) before judging quality.

## Result (Raspberry Pi 400, Cortex-A72 x4 @1800 MHz, 9 timed runs per cell, never throttled)
Stock audio.cpp `audiocpp_cli` vs `hn-fast` (same heart-nano model, same texts): 1 thread 2.79-4.24x faster, 4 threads 2.23-4.22x
(long text: 704 -> 167 ms for 42.6 s of speech). Audio lengths agree within 5%. Full data: results-pi400-2026-11-25.json.
Not tested: other hardware, other TTS models, audio quality by ear.

## Quick start
```
python3 tts_bench.py --model <sanoTTS-heart-nano-GGUF dir> \
  --espeak-lib <libespeak-ng.so> --espeak-data <espeak-ng-data> \
  --engine stock=<path/to/audiocpp_cli> --engine other=<path/to/other_cli>
```
`hn-fast` in the Pi 400 result is the NEON-optimized heart-nano build from https://github.com/tarelerulz/hn-fast (needs a small patch to audio.cpp, see that README).
Please open an issue with your JSON if your numbers differ.

License: MIT.
