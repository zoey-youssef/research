"""How much of the card's time runs in our kernels (`gthrl.speed.kernel_coverage`; README.md, "How much is ours")."""

import json

import pytest
import torch

from gthrl.speed import kernel_coverage as kc

ELEMENTWISE = "_ZN2at6native29vectorized_elementwise_kernelILi4ENS0_15CUDAFunctor_addIfEE"


def event(name, ts, dur, cat="kernel"):
    return {"ph": "X", "cat": cat, "name": name, "ts": ts, "dur": dur}


def test_shares_by_hand():
    """Only kernels inside the annotation, ours by the kinds of our sources."""
    events = [
        event(kc.SPAN, 100, 100, "user_annotation"), event("attend_back_280_4_16", 100, 30), event("conv_back_40x28_32to32", 130, 10),
        event("ampere_sgemm_128x64_tn", 140, 40), event(ELEMENTWISE, 180, 20), event("Memcpy DtoH", 185, 500, "gpu_memcpy"),
        event("attend_280_4_16", 10, 500), event("ampere_sgemm_128x64_tn", 200, 500),
    ]
    got = kc.shares({"traceEvents": events}, kc.our_kinds())
    assert got == {"ms": 0.1, "ours": 0.4, "left": {"matrix products": 0.4, "sums and products by element": 0.2}}
    with pytest.raises(ValueError, match="annotation"):
        kc.shares({"traceEvents": events[1:]}, kc.our_kinds())
    with pytest.raises(ValueError, match="no kernels"):
        kc.shares({"traceEvents": events[:1]}, kc.our_kinds())


def test_whose_a_kernel_is():
    kinds = kc.our_kinds()
    ours = ("entry_160x112_12to16", "entry_weights_80x56_16to32", "entry_input_40x28_32to32", "conv_20x14_32to32_10011", "conv_back_20x14_32to32", "attend_280_4_16")
    assert all(kc.is_ours(name, kinds) for name in ours)
    for name, what in (
        ("_Z40fmha_cutlassB_f32_aligned_64x64_k32_sm80N22PyTorchMemEffAttention23AttentionBackwardKernel", "attention"),
        ("_ZN7cutlass7Kernel2I42cutlass_80_simt_sgemm_128x64_8x5_nt_align1EEvNT_6ParamsE", "matrix products"),
        ("_ZN2at6native53_GLOBAL__N__87a90936_20_layer_norm_kernel_cu_3ff0b71f28vectorized_layer_norm_kernelIffLb0E", "layer norms"),
        ("_ZN2at6native54_GLOBAL__N__b60354b3_21_ForeachPointwiseOp_cu_ef478fac25multi_tensor_apply_kernel", "the optimizer"),
        ("conv2d_grouped_direct_kernel", "convolutions"), (ELEMENTWISE, "sums and products by element"), ("something_new", "other"),
    ):
        assert not kc.is_ours(name, kinds) and kc.pytorchs(name) == what, name


def test_every_kind_of_our_kernels_has_a_row():
    """A new kernel needs a row in `OPERATIONS`, and a row's kernel a source."""
    assert set(kc.our_kinds()) == {k for _, forward, backward, *_ in kc.OPERATIONS for k in (*forward, *backward)}


def test_the_readme_holds_the_stored_numbers():
    with open(kc.README, encoding="utf-8") as f:
        text = f.read()
    assert kc.written(text, kc.load(kc.NUMBERS)) == text, "run kernel_coverage.py read"


def test_reading_a_trace_keeps_the_other_numbers(tmp_path, capsys):
    readme, numbers, trace = tmp_path / "README.md", tmp_path / "n.json", tmp_path / "t.json"
    readme.write_text("before\n%s\nold\n%s\nafter\n" % (kc.BEGIN, kc.END))
    numbers.write_text(json.dumps({"impala/update": {"ms": 1.0, "ours": 0.5, "left": {"other": 0.5}, "card": "A", "pictures": 4}}))
    trace.write_text(json.dumps({"traceEvents": [event(kc.SPAN, 0, 10, "user_annotation"), event(ELEMENTWISE, 1, 5)]}))
    where = ["--numbers", str(numbers), "--readme", str(readme)]
    kc.main([*where, "read", "squares/acting=%s" % trace, "--pictures", "16", "--card", "B"])
    stored, text = json.loads(numbers.read_text()), readme.read_text()
    assert stored["impala/update"]["ours"] == 0.5 and stored["squares/acting"] == {"ms": 0.01, "ours": 0.0, "left": {"sums and products by element": 1.0}, "card": "B", "pictures": 16}
    assert text.startswith("before\n") and text.endswith("\nafter\n") and "old" not in text and "| **50%** | other 50% | A, 4 pictures |" in text
    kc.main([*where, "left", "squares/acting"])
    assert capsys.readouterr().out == "100.0%  sums and products by element\n"
    with pytest.raises(SystemExit, match="isn't one of"):
        kc.main([*where, "read", "nature/update=x"])


@pytest.mark.parametrize("name", kc.NETWORKS)
@pytest.mark.parametrize("which", kc.PASSES)
def test_the_traced_passes(name, which, device):
    """What `trace` runs, small: no kernels to read but on CUDA, where our share is none or some as the network says."""
    device = torch.device(device)
    go = kc.passes(name, which, obs=(12, 64, 56), device=device, pictures=4, times=2, warm=1)
    if device.type != "cuda":
        go()
        return
    acts = torch.profiler.ProfilerActivity
    with torch.profiler.profile(activities=[acts.CPU, acts.CUDA]) as made, torch.profiler.record_function(kc.SPAN):
        go()
    events = [event(e.name, e.time_range.start, e.time_range.elapsed_us()) for e in made.events() if e.device_type == torch.autograd.DeviceType.CUDA and e.name != kc.SPAN]
    found = [kc.is_ours(e["name"], kc.our_kinds()) for e in events]
    assert found and any(found) == (which == "update" and kc.NETWORKS[name][1] == "fused")
