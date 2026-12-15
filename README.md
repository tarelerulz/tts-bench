# TTS speed test kit: benchmark text-to-speech engines on a Raspberry Pi

`tts_bench.py` times complete one-shot synthesis runs of any audiocpp_cli-style TTS command on identical texts.
Interleaved randomized order, warm-up round dropped, median/best/p90 + real-time factor, audio-length sanity check,
CPU/governor/temperature/throttle log. Standard-library Python only. See the docstring for the command line.

## How to read it
- RTF 0.0039 = 1 s of speech takes 3.9 ms to make. Lower = faster. Speedup = other engine's median / this engine's median.
- Includes process start + model load (what a one-shot command costs). Kept-loaded server numbers are lower and are NOT in this test.
- Run on an idle machine, performance governor. Send back the JSON: it records the machine and binary hashes.
- This tests SPEED only. Listen to the WAVs (they are written to a temp folder) before judging quality.

## Results (Raspberry Pi 400, Cortex-A72 x4 @1800 MHz, never throttled, heart-nano original model)
**Against upstream audio.cpp main as of 2026-11-25 (`94d78026`, built Release, sanotts only), 4 threads, 9 timed runs per cell.** audio.cpp has become faster since, so do not read these as the gap with today's version:

| text | audio | upstream main | hn-fast | speedup |
|---|---|---|---|---|
| short | 3.4 s | 73 ms | 39 ms | 1.87x |
| sentence | 6.9 s | 102 ms | 50 ms | 2.04x |
| paragraph | 15.5 s | 205 ms | 82 ms | 2.50x |
| long (email) | 42.6 s | 411 ms | 162 ms | 2.54x |

Data: `results-pi400-vs-upstream-main-2026-11-25.json`.

**Correction:** an earlier version of this README quoted 2.2-4.2x. That was against an older audio.cpp build (commit `ff1bcc45`, Sep 2026), which upstream has since made much faster (long text 704 -> 411 ms). Always state which baseline you compare against. The old data is kept in `results-pi400-2026-11-25.json`.

Audio lengths agree within 5%. Not tested: other hardware, other TTS models, audio quality by ear.

## Quick start
```
python3 tts_bench.py --model <sanoTTS-heart-nano-GGUF dir> \
  --espeak-lib <libespeak-ng.so> --espeak-data <espeak-ng-data> \
  --engine stock=<path/to/audiocpp_cli> --engine other=<path/to/other_cli>
```
`hn-fast` in the Pi 400 result is the NEON-optimized heart-nano build from https://github.com/tarelerulz/hn-fast (needs a small patch to audio.cpp, see that README).
Please open an issue with your JSON if your numbers differ.

License: MIT.

## Related projects

More from [tarelerulz](https://github.com/tarelerulz) (offline speech and AI on the Raspberry Pi 400):

- [hn-fast](https://github.com/tarelerulz/hn-fast): fast CPU build of the sanoTTS heart-nano voice for the Pi 4/400
- [heart-tts](https://github.com/tarelerulz/heart-tts): fast offline Read Aloud text-to-speech for the Raspberry Pi
- [pi400-ai-notes](https://github.com/tarelerulz/pi400-ai-notes): measured results for local speech, text-to-speech and LLMs on a Pi 400
