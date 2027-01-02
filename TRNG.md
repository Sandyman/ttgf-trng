# TRNG interface

The current design selects and samples individual rings, their XOR or the
deterministic LFSR control source, outputs raw bytes on `uo[7:0]`, and toggles
`uio[0]` for each byte, regardless of the selected view. View 0 shows the raw
byte; view 1 shows a frequency count with its valid indicator on `uio[1]`.
Views 2 and 3 currently show zero. After switching to view 0 or changing source
or sample rate, let the settings settle, note the current `uio[0]` level and
wait for the next toggle. Ring-enable changes do not yet discard a partial byte.
The table also includes planned features on `uio[2:4]`.

## Pinout

| Pin        | Direction | Name        | Description                                        |
| ---------- | --------- | ----------- | -------------------------------------------------- |
| `ui[2:0]`  | Input     | `SRC_SEL`   | Source select                                      |
| `ui[4:3]`  | Input     | `VIEW_SEL`  | What appears on `uo`                               |
| `ui[6:5]`  | Input     | `RATE_SEL`  | Sample rate                                        |
| `ui[7]`    | Input     | `RING_EN`   | 1 = rings run, 0 = stopped                         |
| `uo[7:0]`  | Output    | `DATA[7:0]` | Data byte for the selected view                    |
| `uio[0]`   | Output    | `SVALID`    | Flips on each new byte                             |
| `uio[1]`   | Output    | `FVALID`    | Frequency count is valid.                          |
| `uio[2]`   | Output    | `STUCK`     | 32 identical bits in a row                         |
| `uio[3]`   | Output    | `BIAS`      | Fewer than 96 or more than 160 ones in 256 samples |
| `uio[4]`   | Output    | `RING_TAP`  | Divided-down ring signal                           |
| `uio[7:5]` | Output    | Unused      | Tied to 0                                          |
| `clk`      | Input     | `CLK`       | System clock                                       |
| `rst_n`    | Input     | `RST_N`     | Active-low reset                                   |

## Source select

| `SRC_SEL` | Source                |
| --------- | --------------------- |
| 0         | 5-stage ring          |
| 1         | 9-stage ring          |
| 2         | 17-stage ring         |
| 3         | 33-stage ring         |
| 4         | XOR of all four rings |
| 5         | Control source (LFSR) |
| 6         | 0                     |
| 7         | 1                     |

## View select

| `VIEW_SEL` | View                              |
| ---------- | --------------------------------- |
| 0          | Raw samples                       |
| 1          | Frequency count                   |
| 2          | Bias count (ones per 256 samples) |
| 3          | Health status                     |

## Sample rate

| `RATE_SEL` | Sample every |
| ---------- | ----------------------- |
| 0          | 16 clocks               |
| 1          | 256 clocks              |
| 2          | 4,096 clocks            |
| 3          | 65,536 clocks           |

The bit layout of the planned health status byte is still undecided.

