from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy import sparse

from .io import BridgeError
from .model import Dataset


@dataclass
class Mapping:
    x: str
    counts: str | None = None
    data: str | None = None
    embeddings: bool = True
    assay: str = "RNA"

    def __post_init__(self):
        if not isinstance(self.x, str) or not isinstance(self.assay, str):
            raise BridgeError("映射中的 x 和 assay 必须是字符串。")
        if any(v is not None and not isinstance(v, str) for v in (self.counts, self.data)):
            raise BridgeError("counts/data 必须是矩阵名称字符串或 null。")
        if not isinstance(self.embeddings, bool):
            raise BridgeError("embeddings 必须为 JSON 布尔值 true/false。")

    def to_dict(self):
        return asdict(self)

    @classmethod
    def suggest(cls, dataset: Dataset, assay: str = "RNA"):
        keys = dataset.matrices
        prefix = "layers/" if dataset.format == "h5ad" else ""
        counts = prefix + "counts" if prefix + "counts" in keys else None
        data = prefix + "data" if prefix + "data" in keys else None
        x = "X" if "X" in keys else data or counts or next(iter(keys), "")
        return cls(x=x, counts=counts, data=data, assay=assay)

    def targets(self, target_format: str):
        prefix = "layers/" if target_format == "h5ad" else ""
        result = {"X": self.x}
        for role in ("counts", "data"):
            if getattr(self, role) is not None:
                result[prefix + role] = getattr(self, role)
        return result

    def validate(self, dataset: Dataset):
        if not self.assay or "/" in self.assay:
            raise BridgeError("assay 名称不能为空或包含 /。")
        for label, identifiers in (("细胞", dataset.cells), ("基因", dataset.genes)):
            if not identifiers or pd.Index(identifiers).has_duplicates:
                raise BridgeError(f"{label}标识符为空或重名，请先修复；工具不会自动重命名。")
            if any(not str(x).strip() for x in identifiers):
                raise BridgeError(f"{label}包含空标识符。")
        for source in self.targets("h5ad").values():
            if source not in dataset.matrices:
                raise BridgeError(f"映射源不存在：{source}")
            m = dataset.matrices[source]
            if m.rows != dataset.cells or m.columns != dataset.genes:
                raise BridgeError(f"{source} 的细胞/基因集合或顺序不完整；首版不自动拼接部分 layer。")
            values = m.values.data if sparse.issparse(m.values) else np.asarray(m.values)
            if not np.isfinite(values).all():
                raise BridgeError(f"{source} 含 NaN/Inf，不能通过完整性验收。")
        if self.counts:
            m = dataset.matrices[self.counts].values
            values = m.data if sparse.issparse(m) else np.asarray(m)
            if np.any(values < 0) or np.any(values != np.floor(values)):
                raise BridgeError("选定的 counts 含负数或小数，请确认原始计数位置。")
        if self.embeddings:
            for key, matrix in dataset.embeddings.items():
                if matrix.rows != dataset.cells:
                    raise BridgeError(f"降维 {key} 的细胞集合或顺序不完整。")

    def omissions(self, dataset: Dataset) -> list[str]:
        selected = set(self.targets("h5ad").values())
        omitted = list(dataset.unsupported)
        omitted.extend(k for k in dataset.matrices if k not in selected)
        if not self.embeddings:
            omitted.extend(f"obsm/{k}" for k in dataset.embeddings)
        return omitted
