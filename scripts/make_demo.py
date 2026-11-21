"""Create a tiny, deterministic RNA fixture without downloading research data."""
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

root = Path("data")
root.mkdir(exist_ok=True)
counts = sparse.csr_matrix(np.array([[0, 1, 4], [3, 0, 2], [1, 5, 0], [2, 0, 1]], dtype=np.int32))
normalized = counts.astype(np.float64)
normalized.data = np.log1p(normalized.data)
obs = pd.DataFrame({"cell_type": pd.Categorical(["T", "B", "T", "Mono"]),
                    "batch": ["a", "a", "b", "b"]},
                   index=["cell-1", "cell-2", "cell-3", "cell-4"])
var = pd.DataFrame({"symbol": ["CD3D", "MS4A1", "LYZ"]}, index=["gene-1", "gene-2", "gene-3"])
adata = ad.AnnData(normalized, obs=obs, var=var, layers={"counts": counts, "data": normalized.copy()})
adata.obsm["umap"] = pd.DataFrame([[0., 1.], [1., 0.], [2., 2.], [1., 3.]],
                                   index=obs.index, columns=["UMAP_1", "UMAP_2"])
path = root / "demo.h5ad"
if path.exists():
    raise SystemExit(f"Refusing to overwrite {path}")
adata.write_h5ad(path)
print(path)
