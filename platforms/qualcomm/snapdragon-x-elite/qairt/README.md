# Separate QAIRT / Genie optimized path

QAIRT (Qualcomm AI Runtime / AI Engine Direct) includes QNN and the Genie generative API. GenieX's qairt plugin uses chipset-specific compiled model bundles on Hexagon. The selected v0.12.0 release notes identify QAIRT 2.51; inventory must record actual loaded versions.

A compatible **text-only Qwen2.5 7B Instruct W4A16** bundle for this exact Windows X Elite image was not confirmed. Qwen2.5-VL is a different model. Do not substitute it or assume architecture support establishes graph/context compatibility. The manifest intentionally leaves artifact revision/hash/size unknown.

Before an independent future experiment, confirm target SC8380XP/V73, runtime compatibility, graph context capacities, chunked prefill, KV-cache precision, tokenizer, fixed-shape graph variants, licensing and any access entitlement. Pin each compiled shard/hash and compilation configuration, retain calibration provenance, then validate actual NPU operators and CPU fallback using available runtime profiling. SDK source model conversion is not a 60-minute compatibility-session activity.

W4A16 weight/activation representation, graph compilation, fixed context and execution differ from GGUF Q4_0/Q4_K_M. Report it as another complete inference stack, not a controlled hardware-only comparison. No proprietary SDK binaries or compiled graphs are redistributed here. See [dependencies](../setup/dependencies.md) for official references.
