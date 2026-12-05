# Local model review record

Both models answer the same 16 short questions derived from the streaming replay and PS2 instructions, in reverse order with a fresh context each time. Response time includes Herdr polling. The separate function-review queue assigns different tasks to each GPU. Its call-target matches measure evidence extraction only. Role descriptions require further review.

| Model and GPU | Matched questions answered | Correct | Incorrect | Needs format review | Median elapsed seconds |
|---|---:|---:|---:|---:|---:|
| OmniCoder / RTX 5070 | 16 | 7 | 5 | 4 | 0.5 |
| Qwen / RX 7900 XTX | 16 | 7 | 5 | 4 | 1.5 |

## Project contributions

OmniCoder suggested a sentinel check for a missed tail copy. The replay now verifies that the four destination bytes are overwritten. It initially misread a typed pointer offset and returned an incorrect DMA split.

Qwen correctly traced a list insertion, the cleanup loop exits and the difference between request submission and DMA completion. It also incorrectly suggested that one 64-bit load/store pair could copy a full 128-bit value.

Net engineering hours saved and power consumption have not been measured.

## Adjudication of the eight format exceptions

After reading every response, Qwen gave three correct final answers after initially contradicting them (sector rounding, ring wrap and descriptor bounds), and one incorrect final answer (terminal record inclusion). Its final-answer score was 10/16. OmniCoder supplied two unlabeled numbers on four questions. Neither number was correct on three. Its answer to the delay-slot store included the correct address followed by an unexplained 2. Its unambiguous score was 7/16, or 8/16 if that address alone earns credit. Neither result establishes net engineering time saved.

## Two executable-checked function reviews

Both models returned 0 and 1 for the two fixtures at 0x2436E8. Its return delay slot loads the 32-bit field at argument +0x40. OmniCoder's answer also included explanatory text on the result line. Manual review credits both answers. At 0x249AE0 both models predicted 9 for the all-occupied fixture. The original loop increments the index in the taken branch delay slot and returns 10 after ten occupied entries. Both models correctly predicted 0 when the first entry was free. The observed low 32 bits of the guest return register were the reference in each test.
