# Compare movement traces

Use `tools/compare_movement_samples.py` when both traces come from the same stimulus and contain equivalent sampled stages. Before assigning an `alignment_id`, establish the initial state, geometry, input schedule and time origin.

Each input is a JSON object with an `alignment_id`, a `coordinates` object, and `samples`. Supply the coordinate conversion independently of the trace values. The three `world_axes` rows map input coordinates into comparison axes. `units_to_cm` is a positive scale. `translation_cm` applies to positions after their axes and units are converted. The tool calculates displacement from the converted before and after positions, so translation cancels.

```json
{
  "alignment_id": "authored-wall-control-01",
  "coordinates": {
    "world_axes": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "units_to_cm": 1,
    "translation_cm": [0, 0, 0]
  },
  "samples": [
    {
      "sample": 1,
      "stage": "component_sweep",
      "query": 0,
      "sample_time_s": 0.016666667,
      "before": [0, 0, 50],
      "after": [4, 0, 50]
    }
  ]
}
```

Use `component_sweep` for the resolved component move and `actor_commit` for the selected actor’s position publication. Use `query` to separate multiple invocations of a stage within a sample. Use elapsed seconds from each trace’s aligned start. Equivalent traces have identical `(sample, stage, query)` keys. Each row compares pre-position, post-position, accepted displacement and sample time. The output lists discrepancies and returns 1 when any supplied tolerance is exceeded, or 2 for malformed or misaligned data.

```powershell
python tools/compare_movement_samples.py reference.json candidate.json --position-tolerance-cm 0.01 --time-tolerance-s 0.000001
```

Pick tolerances based on the units and precision of the two captures. These example tolerances were used for a synthetic control. The comparator evaluates positions, accepted displacements and time. Other telemetry fields need a separate check.

## Compare two Windows suite runs

From the testbed directory, set the paths to the run directories printed by the runner.

```powershell
$first = "Saved/ValidationRun-FIRST"
$second = "Saved/ValidationRun-SECOND"
python tools/adapt_unreal_directional_plane.py "$first/Saved/MovementValidation/directional_plane_telemetry.csv" --scenario forward --alignment-id directional-forward-v1 --authored-z-cm 50 | Set-Content -Encoding UTF8 first.json
python tools/adapt_unreal_directional_plane.py "$second/Saved/MovementValidation/directional_plane_telemetry.csv" --scenario forward --alignment-id directional-forward-v1 --authored-z-cm 50 | Set-Content -Encoding UTF8 second.json
python tools/compare_movement_samples.py first.json second.json --position-tolerance-cm 0 --time-tolerance-s 0
```

The adapter requires the authored Z because the fixture publishes XY only. It sums the printed nine-decimal time steps and labels both stages by the nominal step endpoint. It also preserves the sweep request and blocking flag for other audits. Use the same scenario in both files. The `audit_unreal_directional_plane.py` tool checks a single run against the authored trajectories and crossing steps.
