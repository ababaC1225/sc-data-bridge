import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
from scipy import io as spio

from .model import Dataset, Matrix


class BridgeError(RuntimeError):
    pass


def run_r(action: str, source: Path | None = None, destination: Path | None = None,
          config: dict | None = None) -> str:
    executable = shutil.which("Rscript")
    if not executable:
        raise BridgeError("未找到 Rscript。请安装 R，并运行 Rscript scripts/install_r_deps.R。")
    script = Path(__file__).parent / "r" / "bridge.R"
    with tempfile.TemporaryDirectory(prefix="sc-bridge-config-") as tmp:
        config_path = Path(tmp) / "config.json"
        config_path.write_text(json.dumps(config or {}), encoding="utf-8")
        try:
            result = subprocess.run(
                [executable, "--vanilla", str(script), action, str(source or ""),
                 str(destination or ""), str(config_path)],
                check=False, capture_output=True, text=True, timeout=3600,
            )
        except subprocess.TimeoutExpired as exc:
            raise BridgeError("R 操作超过一小时，已停止；请检查文件规模和运行日志。") from exc
    if result.returncode:
        raise BridgeError((result.stderr or result.stdout).strip())
    return result.stdout + result.stderr


def read_h5ad(path: Path) -> Dataset:
    obj = ad.read_h5ad(path)
    cells, genes = obj.obs_names.tolist(), obj.var_names.tolist()
    # AnnData 0.13 also exposes X through the None layer key.
    matrices = {f"layers/{k}": Matrix(v, cells, genes)
                for k, v in obj.layers.items() if k is not None}
    if obj.X is not None:
        matrices["X"] = Matrix(obj.X, cells, genes)
    unsupported = []
    for slot in ("varm", "varp", "obsp", "uns"):
        unsupported.extend(f"{slot}/{k}" for k in getattr(obj, slot))
    if obj.raw is not None:
        unsupported.append("raw（可包含不同基因集合；首版不自动映射）")
    embeddings = {}
    for key, value in obj.obsm.items():
        columns = value.columns.astype(str).tolist() if isinstance(value, pd.DataFrame) else None
        array = value.to_numpy() if isinstance(value, pd.DataFrame) else value
        if len(array.shape) != 2 or not np.issubdtype(array.dtype, np.number):
            unsupported.append(f"obsm/{key}（非二维数值矩阵）")
        else:
            embeddings[key] = Matrix(array, cells, columns)
    return Dataset("h5ad", cells, genes, obj.obs.copy(), obj.var.copy(), matrices,
                   embeddings, unsupported)


def _frame(spec: dict, index: list[str]) -> pd.DataFrame:
    frame = pd.DataFrame(index=index)
    for name, column in (spec or {}).items():
        if column["type"] == "factor":
            frame[name] = pd.Categorical(column["values"], categories=column["levels"],
                                         ordered=column.get("ordered", False))
        else:
            dtype = {"integer": "Int64", "numeric": "float64", "logical": "boolean",
                     "character": "object"}.get(column["type"])
            frame[name] = pd.Series(column["values"], index=index, dtype=dtype)
    return frame


def read_rds(path: Path, assay: str = "RNA") -> Dataset:
    # Independent extraction through SeuratObject, not anndataR round-trip validation.
    with tempfile.TemporaryDirectory(prefix="sc-bridge-snapshot-") as tmp:
        root = Path(tmp)
        run_r("inspect", path, root, {"assay": assay})
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))

        def matrix(item):
            values = spio.mmread(root / item["file"])
            if hasattr(values, "tocsr"):
                values = values.tocsr()
            return Matrix(values, item["rows"], item["columns"])

        cells, genes = manifest["cells"], manifest["genes"]
        return Dataset(
            "rds", cells, genes, _frame(manifest["obs"], cells),
            _frame(manifest["var"], genes),
            {k: matrix(v) for k, v in manifest["matrices"].items()},
            {k: matrix(v) for k, v in (manifest["embeddings"] or {}).items()},
            manifest["unsupported"],
        )


def read_dataset(path: str | Path, assay: str = "RNA") -> Dataset:
    path = Path(path)
    if not path.is_file():
        raise BridgeError(f"文件不存在：{path}")
    if path.suffix.lower() == ".h5ad":
        return read_h5ad(path)
    if path.suffix.lower() == ".rds":
        return read_rds(path, assay)
    raise BridgeError("仅支持 .h5ad 和 Seurat .rds 文件。")
