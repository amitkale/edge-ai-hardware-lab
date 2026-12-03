# Revalidation against 25 November 2026

All 12 cases passed: verified model payload, matched build/runtime/workload, five positive timing samples, effective capacity, explicit device selection, 29/29 layer offload, one scheduler partition and zero rejected operation kinds.

|Device|Capacity|Historical tok/s|Rerun tok/s|Change|
|---|---:|---:|---:|---:|
|CPU|256|8.019|7.892|-1.58%|
|GPU|256|9.940|9.593|-3.49%|
|NPU|256|6.432|6.349|-1.29%|
|CPU|512|8.009|7.898|-1.38%|
|GPU|512|10.143|10.378|+2.31%|
|NPU|512|6.016|5.921|-1.56%|
|CPU|768|8.033|7.858|-2.18%|
|GPU|768|10.006|10.239|+2.32%|
|NPU|768|5.510|5.419|-1.65%|
|CPU|1024|8.011|7.943|-0.85%|
|GPU|1024|10.175|10.762|+5.77%|
|NPU|1024|2.818|2.714|-3.69%|

## Outcome

The main conclusion is revalidated: only the NPU path shows a large allocated-context-capacity penalty. From 256 to 1024, NPU throughput fell 57.25% (previously 56.18%); CPU remained effectively flat at +0.64% (previously -0.11%). NPU's largest step decline remains between 768 and 1024, falling 49.91%. iGPU was fastest at every tested capacity.

The earlier description of small iGPU variation did not reproduce as closely: iGPU increased 12.19% from 256 to 1024, compared with 2.37% previously. The sequential run does not distinguish capacity effects from clock, thermal, scheduling or other time-order effects. Do not present this increase as an established benefit of larger context capacity. A varied-order, multi-process iGPU repeat would be a separate follow-up.

CPU means were 0.85–2.18% lower than historical means; NPU means were 1.29–3.69% lower. These support the qualitative result, without establishing statistical equivalence.

The comparison reproduces the original sequential device/capacity order. Five within-process repetitions do not establish between-process uncertainty. Numerical agreement is descriptive; no equivalence tolerance was specified in advance. Internal arithmetic may differ across devices; no energy or model-quality measurements were made.

The source commit, OpenVINO/NumPy versions and reported NPU package versions match the historical environment. The executable and implementation-library hashes differ from the historical binaries because this is a fresh build; byte-identical binary reproduction has not been established. All three devices in this rerun used the same new build.

See [matched grid and capacity sensitivity](summary.md), [raw evidence](raw/), and [redaction manifest](redaction-manifest.json). Identity/path substitutions preserve timings, versions, workload and placement evidence. Raw originals remain in ignored local artifacts.
