"""Attribution methods for PROTAC models.

1. Branch ablation (any ProtacModel): how much does each input branch (SMILES,
   POI, E3 ligase, cell type) move the prediction when its embedding is zeroed?
2. Atom attributions (Morgan-fingerprint models): integrated gradients on the
   fingerprint bits, redistributed onto the atoms that define each bit, drawn as
   a highlighted structure.
"""
from __future__ import annotations
from typing import Callable, Dict, Iterable, List, Mapping, Sequence, Tuple

import numpy as np

BRANCHES = ('smiles_encoder', 'poi_seq_encoder', 'e3_ligase_encoder', 'cell_type_encoder')


# ---------------------------------------------------------------- pure numpy
def bits_to_atom_scores(bit_scores: Mapping[int, float],
                        bit_info: Mapping[int, Sequence[Tuple[int, int]]],
                        env_atoms: Callable[[int, int], Iterable[int]],
                        n_atoms: int) -> np.ndarray:
    """Spread fingerprint-bit scores onto atoms.

    A bit set by several substructures (hash collision, or the same
    substructure occurring twice) splits its score evenly among them; each
    substructure's share is split evenly among its atoms. Total score is
    conserved for every bit that appears in `bit_info`.

    Args:
        bit_scores: {bit index: attribution}.
        bit_info: RDKit-style {bit: ((center_atom, radius), ...)}.
        env_atoms: (center_atom, radius) -> atom indices of that environment.
    """
    atoms = np.zeros(n_atoms, dtype=np.float64)
    for bit, score in bit_scores.items():
        occurrences = bit_info.get(bit)
        if not occurrences:
            continue
        share = score / len(occurrences)
        for center, radius in occurrences:
            env = sorted(set(env_atoms(center, radius)) | {center})
            for a in env:
                atoms[a] += share / len(env)
    return atoms


# ---------------------------------------------------------------- torch parts
def branch_ablation(model, batch, target: int = 0) -> Dict[str, np.ndarray]:
    """Change in output `target` when each branch's embedding is zeroed.

    Returns {branch: delta (B,)} with delta = output(full) - output(branch zeroed),
    plus 'full' (the unablated output). Positive delta = the branch pushed the
    prediction up. Zero is an arbitrary baseline for a learned embedding, so
    read results as relative importance, not as exact additive contributions.
    """
    import torch
    model.eval()
    with torch.no_grad():
        full = model(batch)[:, target].float().cpu().numpy()
        result = {'full': full}
        for name in BRANCHES:
            module = getattr(model, name, None)
            if module is None:
                continue
            handle = module.register_forward_hook(lambda m, i, o: torch.zeros_like(o))
            try:
                ablated = model(batch)[:, target].float().cpu().numpy()
            finally:
                handle.remove()
            result[name.replace('_encoder', '')] = full - ablated
    return result


def fingerprint_integrated_gradients(model, batch, fp_key: str = 'morgan_fp',
                                     target: int = 0, steps: int = 32) -> np.ndarray:
    """Integrated gradients of output `target` w.r.t. the fingerprint input,
    zero-fingerprint baseline. Returns (B, n_bits); rows sum approximately to
    output(x) - output(baseline)."""
    import torch
    model.eval()
    fp = batch[fp_key].detach().float()
    total = torch.zeros_like(fp)
    for k in range(1, steps + 1):
        scaled = (fp * (k / steps)).requires_grad_(True)
        batch[fp_key] = scaled
        model(batch)[:, target].sum().backward()
        total += scaled.grad
    batch[fp_key] = fp
    return (total / steps * fp).cpu().numpy()


def morgan_atom_attributions(model, batch, smiles: Sequence[str], radius: int = 2,
                             n_bits: int = 1024, target: int = 0,
                             steps: int = 32) -> List[np.ndarray]:
    """Per-atom attribution for each molecule in `batch` (needs RDKit)."""
    from rdkit import Chem
    from rdkit.Chem import AllChem
    ig = fingerprint_integrated_gradients(model, batch, 'morgan_fp', target, steps)
    out = []
    for smi, row in zip(smiles, ig):
        mol = Chem.MolFromSmiles(smi)
        info = {}
        AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=n_bits, bitInfo=info)

        def env(center, r, _mol=mol):
            if r == 0:
                return [center]
            bonds = Chem.FindAtomEnvironmentOfRadiusN(_mol, r, center)
            atoms = set()
            for b in bonds:
                bond = _mol.GetBondWithIdx(b)
                atoms.update((bond.GetBeginAtomIdx(), bond.GetEndAtomIdx()))
            return atoms or [center]

        scores = {int(b): float(row[b]) for b in info}
        out.append(bits_to_atom_scores(scores, info, env, mol.GetNumAtoms()))
    return out


def draw_atom_attributions(smiles: str, atom_scores: np.ndarray, path: str,
                           size: Tuple[int, int] = (900, 600)) -> None:
    """Write an SVG. Blue atoms raise the output, red atoms lower it; colour
    intensity is scaled to the largest |score| in this molecule."""
    from rdkit import Chem
    from rdkit.Chem.Draw import rdMolDraw2D
    mol = Chem.MolFromSmiles(smiles)
    scale = float(np.abs(atom_scores).max()) or 1.0
    colors, radii = {}, {}
    for i, s in enumerate(atom_scores):
        t = min(abs(s) / scale, 1.0)
        if t < 0.05:
            continue
        colors[i] = (1 - 0.7 * t, 1 - 0.7 * t, 1.0) if s > 0 else (1.0, 1 - 0.7 * t, 1 - 0.7 * t)
        radii[i] = 0.3 + 0.3 * t
    drawer = rdMolDraw2D.MolDraw2DSVG(*size)
    drawer.DrawMolecule(mol, highlightAtoms=list(colors), highlightAtomColors=colors,
                        highlightAtomRadii=radii, highlightBonds=[])
    drawer.FinishDrawing()
    with open(path, 'w') as f:
        f.write(drawer.GetDrawingText())
