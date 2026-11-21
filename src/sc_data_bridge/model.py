from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse


@dataclass
class Matrix:
    values: Any
    rows: list[str]
    columns: list[str] | None


@dataclass
class Dataset:
    format: str
    cells: list[str]
    genes: list[str]
    obs: pd.DataFrame
    var: pd.DataFrame
    matrices: dict[str, Matrix]
    embeddings: dict[str, Matrix] = field(default_factory=dict)
    unsupported: list[str] = field(default_factory=list)

    def inventory(self) -> dict:
        def describe(m):
            values = m.values.data if sparse.issparse(m.values) else np.asarray(m.values)
            return {
                "shape": list(m.values.shape), "sparse": sparse.issparse(m.values),
                "dtype": str(m.values.dtype),
                "nonfinite": int(np.count_nonzero(~np.isfinite(values))),
                "negative": bool(np.any(values < 0)),
                "integer_like": bool(np.all(np.isfinite(values)) and
                                     np.all(values == np.floor(values))),
                "columns": m.columns if m.columns and len(m.columns) <= 50 else None,
            }

        return {
            "format": self.format, "n_cells": len(self.cells), "n_genes": len(self.genes),
            "duplicate_cells": int(pd.Index(self.cells).duplicated().sum()),
            "duplicate_genes": int(pd.Index(self.genes).duplicated().sum()),
            "obs_columns": {str(k): str(v) for k, v in self.obs.dtypes.items()},
            "var_columns": {str(k): str(v) for k, v in self.var.dtypes.items()},
            "matrices": {k: describe(v) for k, v in self.matrices.items()},
            "embeddings": {k: describe(v) for k, v in self.embeddings.items()},
            "unsupported": self.unsupported,
            "semantics": "整数矩阵不一定是原始计数；请根据数据来源确认 counts/data 的含义。",
        }

