# Result contract (version 1)

Machine-readable JSON Schema: [result.schema.json](../common/reporting/result.schema.json).

The common Snapdragon/optional matched Intel runner emits `schema_version`, `platform`, start UTC, a configuration identity hash, full config, executable SHA-256, model SHA-256 and incremental `cases`. Historical Intel files retain their native schema and are imported explicitly by the comparison tool.

Each case contains requested `device`, `capacity`, `effective_capacity` when known, exact argv, status (`ok`, `failed`, `timeout`), process wall seconds, return code, raw native benchmark object and timing-derived throughput samples. `statistics` holds count, mean, median, sample_stdev, minimum and maximum in tokens/s. Missing quantities are JSON null and rendered N/A. `metrics` reserves loading/compilation seconds, prefill tokens/s, TTFT seconds, peak-memory bytes, utilization and power watts. They are not inferred from total wall time. `placement` records evidence file, layer counts, a separate verified flag and nullable CPU fallback. An `ok` timing case is not necessarily verified accelerator placement.

Each case runs in a fresh process. Resume rejects any config, executable or model identity change. Failed attempts remain in order; retries require an explicit flag. The comparison script uses the latest successful case and emits comparability flags, not a hardware-only verdict. Export formats are JSON, CSV and Markdown. CSV includes means and sample SD; raw samples remain in source JSON. All units must be stated.

Review logs and inventory before promoting them from ignored Qualcomm results into source control. Do not publish credentials, usernames, computer names, serial numbers, MAC addresses or session endpoints.
