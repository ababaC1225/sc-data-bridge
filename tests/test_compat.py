import anndata as ad
import h5py
import numpy as np
import pandas as pd

from sc_data_bridge.compat import normalize_singleton_dataframes


def test_repairs_scalar_dataframe_index_and_columns_without_touching_uns(tmp_path):
    path = tmp_path / "scalar.h5ad"
    ad.AnnData(np.array([[2.]]), obs=pd.DataFrame({"score": [3.]}, index=["cell-1"]),
               var=pd.DataFrame(index=["gene-1"]), uns={"seed": 42}).write_h5ad(path)
    with h5py.File(path, "r+") as handle:
        for key in ("obs/_index", "var/_index", "obs/score"):
            old = handle[key]
            attrs, value, dtype = dict(old.attrs), old[0], old.dtype
            del handle[key]
            scalar = handle.create_dataset(key, data=value, dtype=dtype)
            scalar.attrs.update(attrs)
            scalar.attrs["encoding-type"] = "string" if "_index" in key else "numeric-scalar"
    assert len(normalize_singleton_dataframes(path)) == 3
    restored = ad.read_h5ad(path)
    assert restored.obs_names.tolist() == ["cell-1"]
    assert restored.var_names.tolist() == ["gene-1"]
    assert restored.obs["score"].tolist() == [3.]
    assert restored.uns["seed"] == 42
    assert normalize_singleton_dataframes(path) == []
