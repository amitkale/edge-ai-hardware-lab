# Radeon matched Q4_0 results

Qwen2.5 7B Instruct, identical two-shard GGUF to the matched Intel/Snapdragon series. Decode-only 128 tokens, five timed samples per fresh capacity process. Mean and sample SD are computed from per-repetition nanoseconds.

|Capacity|Mean tok/s|Sample SD|Median|Min|Max|
|---:|---:|---:|---:|---:|---:|
|256|138.321|0.239|138.242|138.004|138.575|
|512|138.345|0.109|138.354|138.186|138.493|
|768|138.165|0.131|138.175|137.983|138.312|
|1024|138.078|0.167|138.085|137.895|138.278|

Throughput changes by -0.18% from capacity 256 to 1024. This changes allocated capacity while the actual history remains a short decode sequence; it does not measure a filled 1024-token context.

## Placement and controls

The default placement diagnostic found CPU GET_ROWS on token_embd.weight. The timed series instead explicitly assigns that tensor to Radeon. Separate diagnostics at each capacity use the full 128-token decode shape with one repetition and scheduler debug enabled. All observed splits use Vulkan1; embedding nodes are on that device. Timed logs confirm the embedding override, 29/29 layer offload, one reserved split and the requested effective capacity. CPU scheduling and memory transfers remain.

The [placement review](placement-review.json) retains diagnostic hashes and representative scheduler evidence. Original full diagnostics and telemetry remain under the local artifact directory. [Reviewed results](reviewed.json) include all raw timing samples, hashes and effective controls. Each capacity directory retains unchanged timed stdout/stderr; diagnostic and sweep kernel deltas are empty.

The source revision and two context patches match Intel. KV is cleared before each measured repetition in the reviewed source; this build does not emit per-repetition empty-history instrumentation. The same Linux test_gen implementation starts with a seed token, then random vocabulary IDs. Cross-platform arithmetic and Windows random token sequences can differ.

## Environment and limits

Reused Release Vulkan build; OpenVINO disabled. Kernel 7.0.0-44-generic; active RADV and Mesa packages 26.2.4 (see [Vulkan summary](vulkan-summary.txt), [packages](packages.txt), [driver hash](driver.json), [build options](build-options.txt) and [loader libraries](linked-libraries.txt)). Radeon reports 20,464 MiB VRAM and 16 GT/s x16. Runtime power management is disabled by the existing amdgpu.runpm=0 boot setting.

The timed sweep took 23.33 seconds including process startup, loads and warmups. Across approximately 200 ms device-wide samples: GPU busy 0–99%, VRAM 26.7–4476.4 MiB, edge temperature 41–54°C, junction 46–64°C, memory 57–75°C, rolling-average power 14–293 W. See [telemetry ranges](telemetry-summary.json). These snapshots can miss peaks and include startup/warmup; they are not energy or phase-specific measurements. All processes returned zero and no new GPU/PCIe faults were observed. No sustained-load, TTFT, quality, energy or hardware-only speed claim is established.

Within-process sample SD does not measure between-session uncertainty. Diagnostics precede timed runs, filesystem caches are not cold, capacities run in fixed order, and clocks/power policy were not experimentally controlled.

[Platform setup and reproduction](../../../README.md) · [Three-platform comparison](../../../../../../comparisons/results/matched-q4_0-amd-2026-12-05/comparison.md)
