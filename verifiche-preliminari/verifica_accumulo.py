"""Confronta gradienti su batch intero e microbatch. Uso: python verifica_accumulo.py <repo MiniPLE>."""
import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path

import torch
import torch.nn.functional as F


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.repo.resolve()))
    from model import MiniPLE, MiniPLEConfig

    torch.manual_seed(1337)
    torch.set_num_threads(2)
    config = MiniPLEConfig(vocab_size=32, max_seq_len=12, n_layers=2,
                           d_model=16, d_ff=32, n_heads=2, n_kv_heads=1, head_dim=8,
                           local_window=4, attention_pattern="GL", ple_dim=4,
                           attn_backend="sdpa", loss_backend="chunked")
    full = MiniPLE(config).float().cpu().eval()
    weighted, naive = deepcopy(full), deepcopy(full)
    seq = torch.tensor([[1,2,3,4,5,6,7,0], [1,2,8,9,10,11,12,13]])
    # Maschera sugli ID originali. L'ultimo target di ciascuna risposta è fine turno.
    mask = torch.tensor([[0,0,0,0,0,1,1,0], [0,0,0,1,1,1,1,1]], dtype=torch.bool)
    x, y, active = seq[:,:-1], seq[:,1:], mask[:,1:]
    total = active.sum().item()
    hidden = full._decoder(x)
    logits = F.linear(hidden[active], full.token_embedding.weight)
    reference = F.cross_entropy(logits, y[active])
    reference.backward()
    for model, by_token in ((weighted, True), (naive, False)):
        for i in range(len(seq)):
            part = active[i]
            states = model._decoder(x[i:i+1])[0,part]
            mean_ce = model._linear_ce(states, y[i,part])
            weight = part.sum().item()/total if by_token else 1/len(seq)
            (weight*mean_ce).backward()

    def compare(model, check):
        maximum = 0.
        for (name, p), (other_name, q) in zip(full.named_parameters(), model.named_parameters(), strict=True):
            assert name == other_name
            if p.grad is None and q.grad is None:
                continue
            assert p.grad is not None and q.grad is not None
            if check:
                torch.testing.assert_close(p.grad, q.grad, rtol=1e-4, atol=1e-5)
            maximum = max(maximum, (p.grad-q.grad).abs().max().item())
        return maximum
    good, bad = compare(weighted, True), compare(naive, False)
    assert bad > 1e-4, "La prova deve rilevare la media non pesata"
    print(json.dumps({"torch": torch.__version__, "device":"cpu", "seed":1337,
                      "active_per_example":active.sum(1).tolist(), "reference_ce":reference.item(),
                      "max_abs_gradient_error_weighted":good,
                      "max_abs_gradient_error_unweighted":bad, "checks_passed":True}, indent=2))


if __name__ == "__main__":
    main()
