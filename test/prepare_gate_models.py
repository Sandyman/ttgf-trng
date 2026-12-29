"""Prepare simulation-only GF180 cell models for the ring oscillators."""

import argparse
import re
from pathlib import Path


def prepare_models(source: str) -> str:
    if re.search(r"(?m)^[ \t]*`timescale\b", source):
        raise ValueError("Cell library already contains a timescale; review its delays")

    for cell in ("INV", "CLKINV"):
        guard = f"GF180MCU_FD_SC_MCU7T5V0__{cell}_FUNC_V"
        start = f"`ifndef {guard}"
        end = f"`endif // {guard}"
        if source.count(start) != 1 or source.count(end) != 1:
            raise ValueError(f"Expected exactly one {cell} functional model")

        before, _, remaining = source.partition(start)
        body, separator, after = remaining.partition(end)
        if not separator:
            raise ValueError(f"Missing end of {cell} functional model")

        body, count = re.subn(
            r"(?m)^([ \t]*not)(?=[ \t]+MGM_BG_0\([ \t]*ZN,[ \t]*I[ \t]*\)[ \t]*;)",
            r"\1 #1",
            body,
        )
        if count != 1:
            raise ValueError(f"Expected exactly one undelayed NOT gate in {cell}")
        source = before + start + body + end + after

    return "`timescale 1ns / 1ps\n" + source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(prepare_models(args.source.read_text()))


if __name__ == "__main__":
    main()
