# World streaming handoff for Jason

Trace how the original program loads, publishes, and retires resident world cells. Start with the transition from cell 360 to its neighbor 361. The shared mode0 trace traverses this portal against an already resident fixture. The first task is to establish the original residency transition.

## Prepare local inputs

Use a local copy of the US SCUS-97133 disc in 2048-byte-sector ISO format. Run the following from this branch with Python 3, using a fresh output directory outside this checkout.

```text
python prepare_streaming_inputs.py "/path/to/your.iso" "/path/to/new/streaming-inputs"
```

The helper checks SHA-256 for the PS2 executable and the complete byte slices for cells 360 and 361 before it writes them. The slices come from PACK_EE.PAK, bigfiles/slot_00000.big. They contain the local cell data for inspection. The original streaming implementation can also reference neighboring cells and texture groups in the larger archive. Keep the ISO available locally for those follow-up reads.

## First checkpoint

- Open the extracted SCUS_971.33 as a little-endian MIPS ELF in Ghidra. Start with the resident lookup at 0x00206688 and trace the writers of the resident table and its entry array. The existing fixture used cell 360 at 0xB20100 and cell 361 at 0xB20000. Treat those addresses as fixture observations.
- Read the raw cell records to identify the 360-to-361 portal and the reciprocal link. Record the loader request, transfer completion, and publication as distinct events. Show one control where the entry is absent or pending.
- Post the first result on a separate branch with exact instruction addresses, input hashes, an observed before/after state, and any still-assumed memory or device replies. Use WORK_STATUS.md for the shared checkpoint. The renderer trace remains a separate workstream.

The checkout and manifest carry authored tooling and verification metadata. Keep extracted game files and binary traces in your local research folder.
