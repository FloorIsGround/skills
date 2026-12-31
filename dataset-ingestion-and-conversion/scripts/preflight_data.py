"""Executable tokenized-batch and cross-document packing preflight checks.

Import `audit_chat` and `audit_packing` into your training repo's preflight suite
and wire them to your production tokenizer, collator, and model forward pass.
Run this file directly (`python preflight_data.py`) to execute a CPU self-test
including deliberate negative controls.
"""
from __future__ import annotations

import torch
import torch.nn.functional as F


@torch.no_grad()
def audit_chat(batch, tokenizer, expected_ids, target, stops, stop_ids, forward_loss, *, verbose: bool = True):
    """Verify decoded chat tokens, role masks, pad==EOS stop safety, and single-shift CE."""
    ids, labels = batch["input_ids"], batch["labels"]
    real = batch["attention_mask"].bool()
    live = labels.ne(-100)
    assert ids.shape == labels.shape == real.shape == target.shape == stops.shape
    assert torch.equal(ids, expected_ids), "Tokenized input_ids differ from golden fixture"
    assert torch.equal(live, target.bool()), "Unexpected masked or supervised span"
    assert not (live & ~real).any(), "Supervised token falls on masked padding"
    assert not live[:, 0].any() and not (live[:, 1:] & ~real[:, :-1]).any(), "Target lacks real predecessor"
    assert torch.equal(labels[live], ids[live]), "Labels already shifted or corrupted"
    assert stops.any() and live[stops.bool()].all(), "Missing supervision on emitted stop token"
    assert set(ids[stops.bool()].tolist()) <= set(stop_ids), "Stop mask points to non-stop token ID"
    if tokenizer.pad_token_id == tokenizer.eos_token_id:
        eos = ids.eq(tokenizer.eos_token_id)
        assert (eos & ~real).any() and (eos & stops.bool()).any(), "Fixture must include both pad and stop EOS"
        assert not live[eos & ~real].any(), "Padding EOS must be masked (-100)"
        assert live[eos & stops.bool()].all(), "Emitted EOS stop must stay supervised"
    if verbose:
        for row, mask in zip(ids, live):
            print("input:", repr(tokenizer.decode(row.tolist(), skip_special_tokens=False)))
            print("targets:", repr(tokenizer.decode(row[mask].tolist(), skip_special_tokens=False)))
            print("supervised indices:", mask.nonzero().flatten().tolist())
    logits, actual = forward_loss(batch)
    shifted = labels[:, 1:]
    per_token = F.cross_entropy(
        logits[:, :-1].float().transpose(1, 2),
        shifted,
        ignore_index=-100,
        reduction="none",
    )
    assert per_token[shifted.eq(-100)].eq(0).all()
    torch.testing.assert_close(actual.float(), per_token[shifted.ne(-100)].mean())


@torch.no_grad()
def audit_packing(run, left, right, replacements, *, atol: float = 1e-5, rtol: float = 1e-4):
    """Verify packed cross-document attention/state isolation and per-segment position resets.

    `run(ids, lengths, labels)` must execute the production packed path and return
    `(logits, scalar_mean_ce, local_position_ids)`.
    """
    assert left.ndim == right.ndim == 2 and left.size(0) == right.size(0) == 1
    a, b = left.size(1), right.size(1)
    assert a >= 2 and b >= 2 and len(replacements) >= 2
    ids = torch.cat([left, right], dim=1)
    labels = ids.clone()
    labels[:, : a + 1] = -100  # Mask segment 0 and segment 1's first token (boundary).
    standalone_labels = right.clone()
    standalone_labels[:, 0] = -100

    alone, alone_loss, single_positions = run(right, (b,), standalone_labels)
    packed, packed_loss, positions = run(ids, (a, b), labels)
    assert torch.equal(positions[..., a:], single_positions), "Packed position_ids did not reset"
    reference_loss = F.cross_entropy(alone[:, :-1].float().flatten(0, 1), right[:, 1:].flatten())

    def close(actual, expected):
        torch.testing.assert_close(actual.float(), expected.float(), atol=atol, rtol=rtol)

    close(alone_loss, reference_loss)
    close(packed[:, a:], alone)
    close(packed_loss, reference_loss)
    for replacement in replacements:
        assert replacement.shape == left.shape and not torch.equal(replacement, left)
        changed = torch.cat([replacement, right], dim=1)
        logits, loss, changed_positions = run(changed, (a, b), labels)
        assert torch.equal(changed_positions, positions)
        assert not torch.equal(logits[:, :a], packed[:, :a]), "Perturbation had no effect on segment 0"
        close(logits[:, a:], packed[:, a:])
        close(loss, reference_loss)


def _self_test() -> None:
    torch.manual_seed(0)
    vocab = 16
    eos_id = 15

    class ToyTokenizer:
        pad_token_id = eos_id
        eos_token_id = eos_id

        @staticmethod
        def decode(ids, skip_special_tokens=False):
            return " ".join(f"<EOS>" if i == eos_id else f"t{i}" for i in ids)

    proj = torch.nn.Embedding(vocab, vocab)

    def toy_forward_loss(batch):
        logits = proj(batch["input_ids"])
        loss = F.cross_entropy(
            logits[:, :-1].transpose(1, 2),
            batch["labels"][:, 1:],
            ignore_index=-100,
        )
        return logits, loss

    # Tokens: [sys, user, tool_obs, asst1, asst2, EOS(stop), EOS(pad)]
    ids = torch.tensor([[1, 2, 3, 4, 5, eos_id, eos_id]])
    attn = torch.tensor([[1, 1, 1, 1, 1, 1, 0]])
    target = torch.tensor([[0, 0, 0, 1, 1, 1, 0]])
    stops = torch.tensor([[0, 0, 0, 0, 0, 1, 0]])
    labels = torch.where(target.bool(), ids, torch.full_like(ids, -100))
    batch = {"input_ids": ids, "attention_mask": attn, "labels": labels}
    audit_chat(batch, ToyTokenizer(), ids, target, stops, {eos_id}, toy_forward_loss, verbose=False)

    # Negative control: masking stop EOS must fail
    bad_labels = labels.clone()
    bad_labels[0, 5] = -100
    try:
        audit_chat({**batch, "labels": bad_labels}, ToyTokenizer(), ids, target, stops, {eos_id}, toy_forward_loss, verbose=False)
    except AssertionError:
        pass
    else:
        raise RuntimeError("audit_chat failed to reject masked stop token")

    # Packing positive + negative control
    w_q = torch.nn.Linear(vocab, vocab, bias=False)
    w_k = torch.nn.Linear(vocab, vocab, bias=False)
    w_v = torch.nn.Linear(vocab, vocab, bias=False)

    def make_runner(isolate: bool):
        def run(seq_ids, lengths, seq_labels):
            pos = torch.cat([torch.arange(n) for n in lengths]).unsqueeze(0)
            x = proj(seq_ids) + 0.05 * pos.unsqueeze(-1).float()
            q, k, v = w_q(x), w_k(x), w_v(x)
            t = seq_ids.size(1)
            scores = (q @ k.transpose(-2, -1)) / (vocab**0.5)
            idx = torch.arange(t)
            causal = idx[:, None] >= idx[None, :]
            if isolate:
                seg = torch.cat([torch.full((n,), i) for i, n in enumerate(lengths)])
                mask = causal & (seg[:, None] == seg[None, :])
            else:
                mask = causal
            scores = scores.masked_fill(~mask.unsqueeze(0), float("-inf"))
            out = torch.softmax(scores, dim=-1) @ v
            loss = F.cross_entropy(out[:, :-1].transpose(1, 2), seq_labels[:, 1:], ignore_index=-100)
            return out, loss, pos
        return run

    left = torch.tensor([[1, 2, 3]])
    right = torch.tensor([[4, 5, 6, 7]])
    repls = [torch.tensor([[8, 9, 10]]), torch.tensor([[11, 12, 13]])]
    audit_packing(make_runner(isolate=True), left, right, repls)
    try:
        audit_packing(make_runner(isolate=False), left, right, repls)
    except AssertionError:
        pass
    else:
        raise RuntimeError("audit_packing failed to catch cross-document leakage")

    print("preflight_data.py self-test PASSED (positives + negative controls).")


if __name__ == "__main__":
    _self_test()
