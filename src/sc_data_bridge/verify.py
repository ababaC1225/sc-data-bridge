import json
from collections import Counter
from dataclasses import dataclass, field
from html import escape

import numpy as np
import pandas as pd
from scipy import sparse

from .model import Dataset, Matrix


@dataclass
class Report:
    checks: list[dict] = field(default_factory=list)
    context: dict = field(default_factory=dict)

    def add(self, name, status, detail):
        self.checks.append({"name": name, "status": status, "detail": detail})

    @property
    def status(self):
        states = {c["status"] for c in self.checks}
        return "fail" if "fail" in states else "warning" if "warning" in states else "pass"

    def to_dict(self):
        return {"schema_version": 1, "status": self.status, "context": self.context,
                "checks": self.checks}

    def json(self):
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2, allow_nan=False)

    def html(self):
        rows = "".join(
            f'<tr><td>{escape(c["name"])}</td><td class="{c["status"]}">'
            f'{c["status"]}</td><td>{escape(str(c["detail"]))}</td></tr>' for c in self.checks
        )
        return f'''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>SC Data Bridge · 完整性报告</title><style>
body{{font:16px system-ui;max-width:1100px;margin:48px auto;padding:24px;color:#18322f}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:12px;text-align:left;
border-bottom:1px solid #dce6e2}}.pass{{color:#16724d}}.warning{{color:#996300}}
.fail{{color:#b42318}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f1f6f4;padding:20px}}
</style><h1>SC Data Bridge</h1><p>完整性检查：<b class="{self.status}">{self.status}</b></p>
<p>pass 表示所列检查通过；warning 表示存在遗漏或表示变化；fail 表示检查失败。</p>
<table><tr><th>检查项</th><th>状态</th><th>结果</th></tr>{rows}</table>
<h2>映射与执行信息</h2><pre>{escape(json.dumps(self.context, ensure_ascii=False, indent=2))}</pre>
</html>'''


def _identifiers(report, label, before, after):
    if not before or not after or any(not str(x).strip() for x in before + after):
        report.add(label, "fail", "标识符集合为空或包含空名称。")
        return False
    if len(set(before)) != len(before) or len(set(after)) != len(after):
        report.add(label, "fail", "存在重复标识符，不能进行可靠对齐。")
        return False
    missing = list((Counter(before) - Counter(after)).elements())
    added = list((Counter(after) - Counter(before)).elements())
    if missing or added:
        report.add(label, "fail", f"缺失 {len(missing)}，新增 {len(added)}；"
                   f"缺失示例 {missing[:8]}；新增示例 {added[:8]}")
        return False
    report.add(label, "pass" if before == after else "warning",
               "标识符及顺序一致。" if before == after else "顺序发生改变；后续数值按标识符对齐检查。")
    return True


def _matrix_equal(a, b, row_order, column_order, rtol, atol):
    if a.shape != b.shape:
        return False, "矩阵维度不一致。"
    # Bound dense working blocks to roughly one million elements, including sparse inputs.
    rows_per_block = max(1, 1_000_000 // max(a.shape[1], 1))
    if sparse.issparse(a):
        a = a.tocsr()
    if sparse.issparse(b):
        b = b.tocsr()
    mismatch, max_error, nonfinite = 0, 0.0, 0
    for start in range(0, a.shape[0], rows_per_block):
        stop = min(start + rows_per_block, a.shape[0])
        left = a[start:stop]
        right = b[row_order[start:stop], :][:, column_order]
        left = left.toarray() if sparse.issparse(left) else np.asarray(left)
        right = right.toarray() if sparse.issparse(right) else np.asarray(right)
        finite = np.isfinite(left) & np.isfinite(right)
        nonfinite += int(np.count_nonzero(~finite))
        # Exact counts comparison does not cast int64 to float (which can lose precision).
        if rtol == 0 and atol == 0:
            if left.dtype != right.dtype:
                # Python scalar equality avoids NumPy's lossy int64/float64 promotion.
                equal = left.astype(object) == right.astype(object)
            else:
                equal = left == right
        else:
            equal = np.isclose(left, right, rtol=rtol, atol=atol, equal_nan=False)
        mismatch += int(np.count_nonzero(~equal | ~finite))
        if np.any(finite):
            delta = np.abs(left[finite].astype(np.longdouble) -
                           right[finite].astype(np.longdouble))
            max_error = max(max_error, float(np.max(delta, initial=0)))
    return mismatch == 0, f"全量比较；差异元素 {mismatch}，非有限值 {nonfinite}，最大绝对误差 {max_error:.6g}。"


def _compare_matrix(report, name, before: Matrix, after: Matrix, rtol, atol,
                    named_columns=True):
    if Counter(before.rows) != Counter(after.rows) or len(set(after.rows)) != len(after.rows):
        report.add(name, "fail", "矩阵行标识符不一致或重名。")
        return
    row_order = pd.Index(after.rows).get_indexer(before.rows)
    if named_columns:
        if before.columns is None or after.columns is None:
            report.add(name, "fail", "表达矩阵缺少基因标识符。")
            return
        if (Counter(before.columns) != Counter(after.columns) or
                len(set(after.columns)) != len(after.columns)):
            report.add(name, "fail", "矩阵列标识符不一致或重名。")
            return
        col_order = pd.Index(after.columns).get_indexer(before.columns)
    else:
        col_order = np.arange(after.values.shape[1])
    ok, detail = _matrix_equal(before.values, after.values, row_order, col_order, rtol, atol)
    report.add(name, "pass" if ok else "fail", detail)
    if not named_columns and before.columns is not None:
        report.add(name + "/列名", "pass" if before.columns == after.columns else "warning",
                   "降维列名一致。" if before.columns == after.columns else
                   f"降维列名改变或丢失：{before.columns} → {after.columns}")


def _metadata(report, label, before, after, rtol, atol):
    if before.index.has_duplicates or after.index.has_duplicates:
        return
    if set(before.index) != set(after.index):
        report.add(label, "fail", "注释索引不同，无法全量比较。")
        return
    after = after.reindex(before.index)
    for col in before.columns:
        name = f"{label}/{col}"
        if col not in after:
            report.add(name, "fail", "注释列丢失。")
            continue
        left, right = before[col], after[col]
        missing_equal = np.array_equal(left.isna().to_numpy(), right.isna().to_numpy())
        valid = ~left.isna() & ~right.isna()
        if pd.api.types.is_numeric_dtype(left.dtype) and pd.api.types.is_numeric_dtype(right.dtype):
            if pd.api.types.is_integer_dtype(left.dtype) and pd.api.types.is_integer_dtype(right.dtype):
                values_equal = list(left[valid]) == list(right[valid])
            else:
                values_equal = np.allclose(left[valid].to_numpy(dtype=float),
                                           right[valid].to_numpy(dtype=float),
                                           rtol=rtol, atol=atol, equal_nan=False)
        else:
            values_equal = list(left[valid].astype(object)) == list(right[valid].astype(object))
        ok = bool(missing_equal and values_equal)
        report.add(name, "pass" if ok else "fail", "注释值和缺失位置一致。" if ok else "注释值或缺失位置改变。")
        lc, rc = isinstance(left.dtype, pd.CategoricalDtype), isinstance(right.dtype, pd.CategoricalDtype)
        if lc or rc:
            same = (lc and rc and left.cat.categories.tolist() == right.cat.categories.tolist()
                    and left.cat.ordered == right.cat.ordered)
            if not same:
                report.add(name + "/分类定义", "warning", "分类水平、顺序或分类类型发生变化。")
        elif str(left.dtype) != str(right.dtype):
            report.add(name + "/类型", "warning", f"{left.dtype} → {right.dtype}")
    added = [str(c) for c in after.columns if c not in before.columns]
    if added:
        report.add(label + "/新增列", "warning", str(added))


def verify(before: Dataset, after: Dataset, matrix_mapping: dict[str, str] | None = None,
           embeddings=True, rtol=1e-7, atol=1e-8) -> Report:
    if not np.isfinite([rtol, atol]).all() or rtol < 0 or atol < 0:
        raise ValueError("数值容差必须为有限的非负数。")
    report = Report(context={"rtol": rtol, "atol": atol, "matrix_check": "full",
                             "counts_comparison": "exact"})
    _identifiers(report, "细胞标识符", before.cells, after.cells)
    _identifiers(report, "基因标识符", before.genes, after.genes)
    mapping = matrix_mapping if matrix_mapping is not None else {k: k for k in before.matrices}
    if not mapping:
        report.add("表达矩阵", "fail", "没有可比较的表达矩阵。")
    for target, source in mapping.items():
        name = f"矩阵 {source} → {target}"
        if source not in before.matrices or target not in after.matrices:
            report.add(name, "fail", "源或目标矩阵不存在。")
            continue
        exact = target.split("/")[-1] == "counts"
        _compare_matrix(report, name, before.matrices[source], after.matrices[target],
                        0 if exact else rtol, 0 if exact else atol)
    _metadata(report, "细胞注释", before.obs, after.obs, rtol, atol)
    _metadata(report, "基因注释", before.var, after.var, rtol, atol)
    if embeddings:
        for name, matrix in before.embeddings.items():
            if name not in after.embeddings:
                report.add(f"降维/{name}", "fail", "降维坐标丢失或名称改变。")
            else:
                _compare_matrix(report, f"降维/{name}", matrix, after.embeddings[name],
                                rtol, atol, named_columns=False)
    for name in before.unsupported:
        report.add(f"未核验/{name}", "warning", "此结构不在首版核验范围内，不能视为已通过检查。")
    return report
