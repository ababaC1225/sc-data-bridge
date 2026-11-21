import anndata as ad
import numpy as np
import pandas as pd
import pytest
from scipy import sparse


@pytest.fixture
def adata():
    counts = sparse.csr_matrix(np.array([[0, 1, 4], [3, 0, 2], [1, 5, 0]], dtype=np.int64))
    normalized = counts.astype(float)
    normalized.data = np.log1p(normalized.data)
    obs = pd.DataFrame({"type": pd.Categorical(["T", "B", None], categories=["T", "B", "Mono"]),
                        "quality": [0.8, np.nan, 0.9]}, index=["c1", "c2", "c3"])
    var = pd.DataFrame({"symbol": ["A", "B", "C"]}, index=["g1", "g2", "g3"])
    obj = ad.AnnData(normalized, obs=obs, var=var,
                    layers={"counts": counts, "data": normalized.copy()})
    obj.obsm["umap"] = pd.DataFrame([[0., 1.], [1., 0.], [2., 2.]],
                                    index=obs.index, columns=["UMAP_1", "UMAP_2"])
    return obj


@pytest.fixture
def source(tmp_path, adata):
    path = tmp_path / "source.h5ad"
    adata.write_h5ad(path)
    return path
