# Multivariate Anomaly Sidecar Integration for Time-Series Dashboards

Use this reference when a collector/dashboard must send fixed raw windows to a remote anomaly model, support both single-series and cross-series detection, and map results back onto live graphs.

## Core separation

Keep three contracts distinct:

1. **Canonical samples**: lossless collector output with sequence, timestamps, quality, and raw metrics.
2. **Analysis windows**: fixed raw observation slots used by the detector. Never feed graph-decimated or zero-filled display arrays into analysis.
3. **Annotations/results**: detector output mapped back to source series and graph time ranges.

The inference request must run asynchronously from collection. `Sink.Emit` or equivalent should only enqueue into a bounded worker path; it must never perform model HTTP inline.

## Tensor semantics: batch vs time vs channels

Use an explicit `[B,T,C]` contract:

- `B`: independent windows that may be batched for serving efficiency.
- `T`: aligned timestamps in one window (400 in the SNMP/Tesseract experiment).
- `C`: signals intentionally analyzed together.

This distinction prevents the common mistake of filling channels with unrelated interfaces merely because the model has capacity.

- **Independent interfaces** belong in separate `B` items.
- **Related signals** belong together in `C`.
- A single throughput is valid with `C=1`.
- A bidirectional interface naturally uses `C=2` (`in_bps`, `out_bps`).
- A cross-interface bundle may use channel pairs for related interfaces.

Do not require all model channels to be populated. Accept a variable active width up to the model target dimension, pad internally, and preserve an active-channel mask.

## Bundle contract

Channel membership and ordering must be stable configuration, never discovery or dashboard panel order:

```json
{
  "bundle_id": "site-a-wan",
  "channels": [
    {"index": 0, "series_id": "router-a/wan1", "metric": "in_bps"},
    {"index": 1, "series_id": "router-a/wan1", "metric": "out_bps"},
    {"index": 2, "series_id": "router-b/wan1", "metric": "in_bps"},
    {"index": 3, "series_id": "router-b/wan1", "metric": "out_bps"}
  ]
}
```

Good bundles reflect an expected relationship: both ends of a circuit, primary/backup links, LAG members, redundant routers, or upstream/downstream aggregates. Arbitrary visible panels are not a meaningful bundle.

Represent single-interface analysis through the same contract rather than a second implementation.

## Alignment and missing data

Per-series sequence windows do not automatically align across devices. Derive multichannel tensors on a common scheduled-time grid:

1. Select a common interval and cadence.
2. Map each source's nearest scheduled sample to each slot within a bounded tolerance.
3. Preserve per-channel presence/quality masks.
4. Never convert absent, timeout, reset, or reboot samples into measured zero throughput.
5. Reject or mark incomplete bundles below a configured coverage threshold.

Prefer `scheduled_at` for grid alignment; retain sampled-vs-scheduled delay as quality metadata. Start experiments with equal poll intervals across bundle members.

## Padding and score correctness

Padding is an internal model detail, not an active signal. A frequent bug is to pad `C` to a model width such as 40 and then average residuals across all 40 channels. This lets padded-channel reconstruction noise affect the result and dilutes a real anomaly.

Correct pattern:

```text
active residuals = residual[:, :active_channels, :]
channel scores   = active residuals
bundle score     = aggregate(active residuals)
```

Return both per-channel and aggregate scores. A single aggregate cannot identify the responsible interface/direction.

Useful aggregates include:

- max active-channel score;
- top-k mean (good primary severity when one signal should not be diluted);
- all-channel mean;
- count of channels over their calibrated threshold.

Calibrate thresholds separately per bundle, feature transform, model revision, and temporal slicing strategy. Raw diffusion residuals are not probabilities.

## Serving API evolution

If an existing binary endpoint fixes channel width, preserve it for compatibility and add a versioned variable-width endpoint or loosen its validated header carefully. Record:

- active channel count and channel map/version;
- model/checkpoint revision;
- window identity and generation;
- temporal strategy and stride;
- sampling parameters and deterministic seed/repeat identity;
- per-channel scores, aggregate scores, and latency.

For stochastic diffusion detectors, compare strategies using the exact same frozen input and either deterministic request seeds or repeated runs summarized by median/variance.

## Temporal strategy is orthogonal to channel composition

Do not conflate external analysis-window stride with internal model slicing. For example, both strategies may receive the same non-overlapping 400-point tensor:

- consecutive: four disjoint 100-point model windows;
- sliding: overlapping 100-point windows at a smaller stride.

Keeping the input and bundle identical makes A/B results interpretable and avoids duplicate event creation.

## Dashboard presentation

Use both persistent and spatial surfaces:

1. Renderer-independent absolute-positioned bands over the graph for event intervals.
2. Per-panel badges for current/recent anomalies.
3. A persistent event drawer/feed across series and bundles.
4. Optional transient notifications only as a supplement.

Annotations should identify bundle, series, metric/direction, channel index, channel score, aggregate score, strategy, and threshold version. Do not notify external channels without explicit opt-in.

## Recommended validation ladder

1. `C=1`: one throughput, establishing a univariate baseline.
2. `C=2`: inbound/outbound for one interface.
3. Small coherent cross-interface bundles.
4. Only then increase width.

Replay identical frozen scenarios through every mode: steady, periodic normal traffic, spikes, level shifts, resets/reboots, and missing data. Measure false positives, onset delay, event localization, repeated-run variance, per-channel attribution, cross-interface benefit, and artifacts at temporal chunk boundaries.

## Verification checklist

- [ ] Analysis consumes canonical raw samples, not render arrays.
- [ ] Model HTTP cannot block polling.
- [ ] `[B,T,C]` semantics are explicit and tested.
- [ ] Variable active channel counts work, including `C=1`.
- [ ] Padded channels are excluded from scoring and calibration.
- [ ] Channel order is stable configuration.
- [ ] Multidevice samples align on a common time grid with masks.
- [ ] Same frozen tensor reaches every A/B strategy.
- [ ] Per-channel and aggregate scores map back to source annotations.
- [ ] Graph overlays and persistent event history survive reconnect/refresh policy as designed.
