import pytest

from prepare_gate_models import prepare_models


def model(cell: str, gate: str = "not MGM_BG_0( ZN, I );") -> str:
    guard = f"GF180MCU_FD_SC_MCU7T5V0__{cell}_FUNC_V"
    return f"`ifndef {guard}\n{gate}\n`endif // {guard}\n"


def test_delays_only_the_two_functional_models():
    unrelated = "not MGM_BG_0( ZN, I );\n"
    result = prepare_models(unrelated + model("INV") + model("CLKINV"))

    assert result.startswith("`timescale 1ns / 1ps\n" + unrelated)
    assert result.count("not #1 MGM_BG_0( ZN, I );") == 2


@pytest.mark.parametrize(
    "source",
    [
        model("INV"),
        model("INV") + model("INV") + model("CLKINV"),
        model("INV", "not #1 MGM_BG_0( ZN, I );") + model("CLKINV"),
        "`timescale 1ps / 1ps\n" + model("INV") + model("CLKINV"),
    ],
)
def test_rejects_unexpected_library(source):
    with pytest.raises(ValueError):
        prepare_models(source)
