"""Executable 4-stage training-step parity and fresh-process resume preflight.

Import `overfit`, `token_mean_parity`, `norm_gradients`, `unchanged_fraction`,
and `resume_parity` into your training repo's preflight tests.
Run directly (`python preflight_step.py`) for a CPU self-test with negative controls.
"""
from __future__ import annotations

import hashlib
import math
import multiprocessing as mp
import pickle
import random
import tempfile
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F


def overfit(model, batch, step, steps: int = 40, target_ratio: float = 0.6) -> list[float]:
    """Assert a deterministic repeated batch drives finite loss cleanly downward."""
    assert steps >= 10
    losses = [float(step(model, batch)) for _ in range(steps)]
    assert all(map(math.isfinite, losses)), f"Non-finite loss in overfit probe: {losses}"
    assert sum(losses[-5:]) < target_ratio * sum(losses[:5]), f"Failed to overfit: {losses}"
    return losses


def token_mean_parity(ref, candidate, joined, forward, accumulated, microbatches, *, atol: float = 1e-6, rtol: float = 1e-4):
    """Compare global concatenated FP32 token-mean gradients against accumulated/DP backward."""
    ref.zero_grad(set_to_none=True)
    candidate.zero_grad(set_to_none=True)
    logits = forward(ref, joined)
    targets = joined["labels"][:, 1:].reshape(-1)
    count = targets.ne(-100).sum()
    assert count > 0, "Joined reference batch has zero valid targets"
    total = F.cross_entropy(
        logits[:, :-1].float().flatten(0, 1),
        targets,
        ignore_index=-100,
        reduction="sum",
    )
    (total / count).backward()
    accumulated(candidate, microbatches)
    expected = dict(ref.named_parameters())
    actual = dict(candidate.named_parameters())
    assert expected.keys() == actual.keys()
    assert any(p.grad is not None for p in expected.values())
    for name, p in expected.items():
        g = actual[name].grad
        assert (g is None) == (p.grad is None), f"Grad presence mismatch on {name}"
        if g is not None:
            torch.testing.assert_close(g, p.grad, atol=atol, rtol=rtol, msg=name)


def norm_gradients(frozen, replica_grads, reference, *, atol: float = 1e-6, rtol: float = 1e-4):
    """Assert frozen weights receive no grads and replicated norm grads match unsharded reference."""
    assert frozen and all(not p.requires_grad and p.grad is None for p in frozen), "Frozen param received grad"
    assert replica_grads and torch.isfinite(reference).all() and reference.ne(0).any()
    for grad in replica_grads:
        torch.testing.assert_close(grad, reference, atol=atol, rtol=rtol)


def unchanged_fraction(parameter, update, active) -> float:
    """Measure fraction of active BF16 entries left bitwise unchanged by one optimizer step."""
    assert parameter.dtype == torch.bfloat16 and active.any()
    before = parameter.detach().clone()
    update()
    after = parameter.detach()
    assert torch.isfinite(before).all() and torch.isfinite(after).all()
    return (after[active] == before[active]).float().mean().item()


def state_digest(value) -> str:
    """Deterministic SHA-256 digest for tensors, ndarrays, dicts, and sequences."""
    if isinstance(value, torch.Tensor):
        t = value.detach().cpu().contiguous()
        value = (str(t.dtype), tuple(t.shape), t.reshape(-1).view(torch.uint8).numpy().tobytes())
    elif isinstance(value, np.ndarray):
        value = (value.dtype.str, value.shape, value.tobytes())
    elif isinstance(value, dict):
        value = tuple((k, state_digest(v)) for k, v in sorted(value.items(), key=lambda kv: repr(kv[0])))
    elif isinstance(value, (tuple, list)):
        value = tuple(map(state_digest, value))
    return hashlib.sha256(pickle.dumps(value, protocol=4)).hexdigest()


def _snapshot(run) -> tuple[str, ...]:
    cuda = torch.cuda.get_rng_state_all() if torch.cuda.is_initialized() else []
    return (
        state_digest(run.model.state_dict()),
        state_digest(run.optimizer.state_dict()),
        state_digest(torch.get_rng_state()),
        state_digest(cuda),
        state_digest(random.getstate()),
        state_digest(np.random.get_state()),
        state_digest(run.cursor()),
    )


def _resume_worker(factory, mode: str, half: int, root: str) -> None:
    root_path = Path(root)
    run = factory(913 if mode == "tail" else 42)
    if mode == "tail":
        run.load(root_path / "checkpoint")
    before = _snapshot(run)
    trace = [float(run.step()) for _ in range(half)]
    if mode == "prefix":
        run.save(root_path / "checkpoint")
    if mode == "full":
        middle = _snapshot(run)
        trace += [float(run.step()) for _ in range(half)]
    else:
        middle = None
    (root_path / mode).write_bytes(pickle.dumps((before, middle, trace, _snapshot(run))))


def resume_parity(factory, half: int = 4) -> None:
    """Compare N continuous steps vs N/2 -> save -> spawned fresh process -> load -> N/2.

    `factory(seed)` must be module-level (spawn-picklable) and return an adapter exposing
    `.model`, `.optimizer`, `.cursor()`, `.step() -> float`, `.save(path)`, `.load(path)`.
    """
    assert half > 0
    with tempfile.TemporaryDirectory() as root:
        results = {}
        for mode in ("full", "prefix", "tail"):
            p = mp.get_context("spawn").Process(target=_resume_worker, args=(factory, mode, half, root))
            p.start()
            p.join()
            assert p.exitcode == 0, f"Resume worker {mode} exited with {p.exitcode}"
            results[mode] = pickle.loads((Path(root) / mode).read_bytes())
        full, prefix, tail = (results[k] for k in ("full", "prefix", "tail"))
        fields = ("model", "optimizer", "torch_rng", "cuda_rng", "py_rng", "np_rng", "cursor")
        assert full[0] == prefix[0], f"Init mismatch: {dict(zip(fields, (a == b for a, b in zip(full[0], prefix[0]))))}"
        assert full[1] == prefix[3], f"Full/prefix midpoint mismatch: {dict(zip(fields, (a == b for a, b in zip(full[1], prefix[3]))))}"
        assert prefix[3] == tail[0], f"Prefix/tail reload mismatch: {dict(zip(fields, (a == b for a, b in zip(prefix[3], tail[0]))))}"
        assert full[3] == tail[3], f"Final state mismatch: {dict(zip(fields, (a == b for a, b in zip(full[3], tail[3]))))}"
        assert np.isfinite(full[2]).all() and full[2] == prefix[2] + tail[2], "Loss trace differs after resume"


class _ToyResumeAdapter:
    def __init__(self, seed: int, *, restore_rng: bool = True):
        torch.manual_seed(seed)
        random.seed(seed)
        np.random.seed(seed)
        self.restore_rng = restore_rng
        self.model = torch.nn.Sequential(torch.nn.Linear(8, 8), torch.nn.Dropout(0.2), torch.nn.Linear(8, 4))
        self.optimizer = torch.optim.AdamW(self.model.parameters(), lr=1e-2)
        self.pos = 0

    def cursor(self) -> int:
        return self.pos

    def step(self) -> float:
        x = torch.randn(4, 8)
        y = torch.randint(0, 4, (4,))
        self.optimizer.zero_grad(set_to_none=True)
        loss = F.cross_entropy(self.model(x), y)
        loss.backward()
        self.optimizer.step()
        self.pos += 1
        return float(loss.item())

    def save(self, path: Path) -> None:
        cuda_rng = torch.cuda.get_rng_state_all() if torch.cuda.is_initialized() else []
        torch.save(
            {
                "model": self.model.state_dict(),
                "optimizer": self.optimizer.state_dict(),
                "pos": self.pos,
                "torch_rng": torch.get_rng_state(),
                "cuda_rng": cuda_rng,
                "py_rng": random.getstate(),
                "np_rng": np.random.get_state(),
            },
            path,
        )

    def load(self, path: Path) -> None:
        ckpt = torch.load(path, map_location="cpu", weights_only=False)
        self.model.load_state_dict(ckpt["model"])
        self.optimizer.load_state_dict(ckpt["optimizer"])
        self.pos = ckpt["pos"]
        if self.restore_rng:
            torch.set_rng_state(ckpt["torch_rng"].cpu())
            if ckpt.get("cuda_rng") and torch.cuda.is_available():
                torch.cuda.init()
                torch.cuda.set_rng_state_all([t.cpu() for t in ckpt["cuda_rng"]])
            random.setstate(ckpt["py_rng"])
            np.random.set_state(ckpt["np_rng"])


def _good_factory(seed: int) -> _ToyResumeAdapter:
    return _ToyResumeAdapter(seed, restore_rng=True)


def _bad_factory(seed: int) -> _ToyResumeAdapter:
    return _ToyResumeAdapter(seed, restore_rng=False)


def _self_test() -> None:
    torch.manual_seed(7)
    vocab = 12
    model = torch.nn.Embedding(vocab, vocab)
    opt = torch.optim.AdamW(model.parameters(), lr=0.1)
    batch = {"input_ids": torch.tensor([[1, 2, 3, 4]]), "labels": torch.tensor([[-100, 2, 3, 4]])}

    def step_fn(m, b):
        opt.zero_grad(set_to_none=True)
        loss = F.cross_entropy(m(b["input_ids"])[:, :-1].transpose(1, 2), b["labels"][:, 1:], ignore_index=-100)
        loss.backward()
        opt.step()
        return loss.item()

    overfit(model, batch, step_fn, steps=20, target_ratio=0.5)

    # Unequal valid-token grad-accum parity + negative control (mean-of-means)
    ref = torch.nn.Embedding(vocab, vocab)
    cand = torch.nn.Embedding(vocab, vocab)
    cand.load_state_dict(ref.state_dict())
    mb1 = {"input_ids": torch.tensor([[1, 2, 3, 4]]), "labels": torch.tensor([[-100, 2, -100, -100]])}  # 1 valid
    mb2 = {"input_ids": torch.tensor([[5, 6, 7, 8]]), "labels": torch.tensor([[-100, 6, 7, 8]])}        # 3 valid
    joined = {k: torch.cat([mb1[k], mb2[k]], dim=0) for k in mb1}

    def fwd(m, b):
        return m(b["input_ids"])

    def accum_correct(m, mbs):
        total_valid = sum(b["labels"][:, 1:].ne(-100).sum().item() for b in mbs)
        for b in mbs:
            loss_sum = F.cross_entropy(fwd(m, b)[:, :-1].transpose(1, 2), b["labels"][:, 1:], ignore_index=-100, reduction="sum")
            (loss_sum / total_valid).backward()

    def accum_buggy(m, mbs):
        for b in mbs:
            loss_mean = F.cross_entropy(fwd(m, b)[:, :-1].transpose(1, 2), b["labels"][:, 1:], ignore_index=-100, reduction="mean")
            (loss_mean / len(mbs)).backward()

    token_mean_parity(ref, cand, joined, fwd, accum_correct, [mb1, mb2])
    try:
        token_mean_parity(ref, cand, joined, fwd, accum_buggy, [mb1, mb2])
    except AssertionError:
        pass
    else:
        raise RuntimeError("token_mean_parity failed to catch mean-of-means grad accum bug")

    # Frozen + BF16 low-LR unchanged fraction probe
    frozen_p = torch.nn.Parameter(torch.ones(4), requires_grad=False)
    ref_g = torch.tensor([0.5, -0.25, 0.1, 0.2])
    norm_gradients([frozen_p], [ref_g.clone(), ref_g.clone()], ref_g)

    bf16_p = torch.nn.Parameter(torch.ones(8, dtype=torch.bfloat16))
    frac = unchanged_fraction(bf16_p, lambda: bf16_p.data.sub_(torch.tensor(1e-5, dtype=torch.bfloat16)), torch.ones(8, dtype=torch.bool))
    assert frac == 1.0, f"Expected full BF16 underflow at 1.0 - 1e-5, got {frac}"

    # Fresh-process resume parity + negative control
    resume_parity(_good_factory, half=3)
    try:
        resume_parity(_bad_factory, half=3)
    except AssertionError:
        pass
    else:
        raise RuntimeError("resume_parity failed to catch missing RNG restore")

    print("preflight_step.py self-test PASSED (positives + negative controls).")


if __name__ == "__main__":
    _self_test()
