"""TransE (Bordes et al., 2013) in plain numpy: a triple (h, r, t) is plausible when  h + r  is close to  t.

score(h, r, t) = -|| h + r - t ||_2   (higher = more plausible)
Training: margin ranking loss  max(0, gamma + d(pos) - d(neg))  with one corrupted (head or tail) negative per positive,
entity vectors re-normalised to unit length after every epoch.
"""
import numpy as np


class TransE:
    def __init__(self, n_ent, n_rel, dim=50, margin=1.0, lr=0.05, seed=42):
        rng = np.random.default_rng(seed)
        bound = 6.0 / np.sqrt(dim)
        self.E = rng.uniform(-bound, bound, (n_ent, dim))
        self.R = rng.uniform(-bound, bound, (n_rel, dim))
        self.R /= np.linalg.norm(self.R, axis=1, keepdims=True)
        self.E /= np.linalg.norm(self.E, axis=1, keepdims=True)
        self.dim, self.margin, self.lr, self.seed = dim, margin, lr, seed

    def score(self, h, r, t):
        return -np.linalg.norm(self.E[h] + self.R[r] - self.E[t], axis=-1)

    def score_tails(self, h, r, candidates):
        """score of (h, r, c) for every candidate entity id c."""
        return -np.linalg.norm((self.E[h] + self.R[r])[None, :] - self.E[candidates], axis=1)

    def fit(self, triples, epochs=300, batch=256, verbose=False):
        rng = np.random.default_rng(self.seed + 1)
        n_ent = self.E.shape[0]
        history = []
        for ep in range(epochs):
            self.E /= np.linalg.norm(self.E, axis=1, keepdims=True)
            order = rng.permutation(len(triples))
            total = 0.0
            for i in range(0, len(order), batch):
                b = triples[order[i:i + batch]]
                h, r, t = b[:, 0], b[:, 1], b[:, 2]
                corrupt_head = rng.random(len(b)) < 0.5
                rnd = rng.integers(0, n_ent, len(b))
                h2 = np.where(corrupt_head, rnd, h)
                t2 = np.where(corrupt_head, t, rnd)
                dpos = self.E[h] + self.R[r] - self.E[t]
                dneg = self.E[h2] + self.R[r] - self.E[t2]
                npos = np.linalg.norm(dpos, axis=1, keepdims=True) + 1e-9
                nneg = np.linalg.norm(dneg, axis=1, keepdims=True) + 1e-9
                viol = (self.margin + npos[:, 0] - nneg[:, 0]) > 0
                total += float(np.sum(np.maximum(0, self.margin + npos[:, 0] - nneg[:, 0])))
                if not viol.any():
                    continue
                gpos = (dpos / npos)[viol]
                gneg = (dneg / nneg)[viol]
                hv, rv, tv, h2v, t2v = h[viol], r[viol], t[viol], h2[viol], t2[viol]
                gE = np.zeros_like(self.E)
                gR = np.zeros_like(self.R)
                np.add.at(gE, hv, gpos); np.add.at(gE, tv, -gpos)
                np.add.at(gE, h2v, -gneg); np.add.at(gE, t2v, gneg)
                np.add.at(gR, rv, gpos - gneg)
                self.E -= self.lr * gE
                self.R -= self.lr * gR
            history.append(total / len(triples))
            if verbose and (ep % 50 == 0 or ep == epochs - 1):
                print(f"epoch {ep:4d}  loss {history[-1]:.4f}")
        self.E /= np.linalg.norm(self.E, axis=1, keepdims=True)
        return history

    def save(self, path):
        np.savez_compressed(path, E=self.E, R=self.R, margin=self.margin, lr=self.lr, seed=self.seed)

    @classmethod
    def load(cls, path):
        z = np.load(path)
        m = cls(z["E"].shape[0], z["R"].shape[0], dim=z["E"].shape[1], margin=float(z["margin"]), lr=float(z["lr"]), seed=int(z["seed"]))
        m.E, m.R = z["E"], z["R"]
        return m
