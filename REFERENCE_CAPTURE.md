# Review two PS2 reference captures

Run the same short walk-to-wall sequence twice from the same starting checkpoint. Capture 6–12 consecutive frames around first contact. Retain the original trace, including its raw frame IDs, and record the executable SHA-256, emulator version, timing settings, patches and checkpoint identity. Both runs should use the same pad sequence. Keep disc files, save states, memory dumps and local configuration files in the local workspace.

If debugger observations are available, record the pad reply and effective delta, each collision query entry and return, and the component and actor XYZ commits. Identify queries by frame, caller and ordinal. Keep component/cache cell publication separate from position and hit results. If only a visible contact is available, record the location and input sequence and mark the debugger fields unavailable.

## Normalize the review copies

Use the same source coordinate units for both runs. Preserve the raw captures separately. The example is synthetic and shows one frame. Use consecutive relative step numbers starting at zero and leave unavailable fields absent or null.

~~~json
{
  "metadata": {
    "executable_sha256": "0000000000000000000000000000000000000000000000000000000000000000",
    "emulator": "Example emulator and version",
    "settings": {"timing": "example"},
    "starting_state": "example checkpoint fingerprint"
  },
  "frames": [
    {
      "step": 0,
      "pad_hex": "7f80",
      "dt_s": 0.01667,
      "component_after": [1.0, 2.0, 3.0],
      "actor_after": [1.0, 2.0, 3.0]
    }
  ]
}
~~~

From the repository, run with Python 3.10 or later.

~~~text
python check_capture_repeatability.py attempt-a.json attempt-b.json
~~~

The command exits 0 when all expected observations are present and match, 1 for differences or missing observations, and 2 for invalid input. Check "inputs_match" and "first_input_difference" before interpreting position differences. Use the time and position tolerance options only when recording precision justifies them. Position tolerance uses the shared source units.

Once the repeated inputs and positions agree, compare the original query entry and return records. A passing report establishes repeatability of the recorded fields. Comparison with the bounded interpreter or Unreal also requires matched starting state, geometry, movement inputs and sample stages.

For a GitHub handoff, share the capture setup, the observed frame range, the repeatability result and any missing fields in the issue or pull request. Link any locally retained evidence by a description Jason and Josh can use to identify it.

## Keep the two positions separate

Calculate actor and component displacement from their own before and after positions. Record a plane crossing and a cell publication as separate observations. In an archived bounded interpreter control, the moving query matched the component displacement on all four frames. The actor crossed the plane while the component stayed on its side and retained its cell. Each frame also contained a separate stationary query with a smaller candidate list. Use this as a guide for labeling the independent capture. The archived control used an authored starting state.
