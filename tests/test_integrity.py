import json
from copy import deepcopy

import numpy as np
import pytest
from scipy import sparse

from sc_data_bridge.cli import main
from sc_data_bridge.io import BridgeError, read_dataset
from sc_data_bridge.mapping import Mapping
from sc_data_bridge.verify import Report, verify


def test_identical_sparse_dense(source):
    before = read_dataset(source)
    after = deepcopy(before)
    after.matrices["X"].values = after.matrices["X"].values.toarray()
    assert verify(before, after).status == "pass"


def test_changed_count_is_failure_even_at_large_magnitude(source):
    before = read_dataset(source)
    before.matrices["layers/counts"].values[0, 1] = 2**60
    after = deepcopy(before)
    after.matrices["layers/counts"].values[0, 1] += 1
    assert verify(before, after).status == "fail"


def test_counts_float_coercion_cannot_hide_integer_precision_loss(source):
    before = read_dataset(source)
    before.matrices["layers/counts"].values[0, 1] = 2**60 + 1
    after = deepcopy(before)
    after.matrices["layers/counts"].values = after.matrices["layers/counts"].values.astype(float)
    assert verify(before, after).status == "fail"


def test_order_change_aligns_values(tmp_path, source, adata):
    before = read_dataset(source)
    reordered = adata[[2, 0, 1], [1, 2, 0]].copy()
    path = tmp_path / "reordered.h5ad"
    reordered.write_h5ad(path)
    report = verify(before, read_dataset(path))
    assert report.status == "warning"
    assert all(c["status"] == "pass" for c in report.checks if c["name"].startswith("矩阵"))


@pytest.mark.parametrize("mutation", ["duplicate", "missing_cell", "annotation", "missing_column",
                                       "missing_matrix", "nan", "embedding", "missing_gene"])
def test_corruption_detected(source, mutation):
    before = read_dataset(source)
    after = deepcopy(before)
    if mutation == "duplicate":
        after.cells[1] = after.cells[0]
    elif mutation == "missing_cell":
        after.cells.pop()
    elif mutation == "missing_gene":
        after.genes.pop()
    elif mutation == "annotation":
        after.obs.iloc[0, 0] = "B"
    elif mutation == "missing_column":
        after.obs = after.obs.drop(columns="type")
    elif mutation == "missing_matrix":
        del after.matrices["layers/counts"]
    elif mutation == "nan":
        after.matrices["X"].values.data[0] = np.nan
    elif mutation == "embedding":
        after.embeddings["umap"].values[0, 0] = 42
    assert verify(before, after).status == "fail"


def test_embedding_names_and_category_levels_are_checked(source):
    before = read_dataset(source)
    after = deepcopy(before)
    after.embeddings["umap"].columns = None
    after.obs["type"] = after.obs["type"].cat.remove_unused_categories()
    report = verify(before, after)
    assert report.status == "warning"
    assert any(c["name"].endswith("列名") and c["status"] == "warning" for c in report.checks)
    assert any(c["name"].endswith("分类定义") for c in report.checks)


def test_mapping_does_not_infer_counts_from_X(source):
    dataset = read_dataset(source)
    del dataset.matrices["layers/counts"]
    mapping = Mapping.suggest(dataset)
    assert mapping.counts is None
    assert mapping.x == "X"


def test_mapping_rejects_invalid_counts_and_partial_layer(source):
    dataset = read_dataset(source)
    with pytest.raises(BridgeError, match="负数或小数"):
        Mapping("X", counts="X").validate(dataset)
    dataset.matrices["layers/counts"].columns = ["g1"]
    with pytest.raises(BridgeError, match="不完整"):
        Mapping.suggest(dataset).validate(dataset)


def test_unsupported_is_never_green(tmp_path, adata):
    adata.uns["analysis"] = {"seed": 42}
    adata.raw = adata.copy()
    path = tmp_path / "extras.h5ad"
    adata.write_h5ad(path)
    dataset = read_dataset(path)
    assert "uns/analysis" in dataset.unsupported
    assert verify(dataset, dataset).status == "warning"


def test_html_escapes_user_values():
    report = Report()
    report.add("<script>alert(1)</script>", "fail", "<img src=x onerror=alert(1)>")
    assert "<script>" not in report.html()
    assert "&lt;script&gt;" in report.html()
    assert json.loads(report.json())["status"] == "fail"


def test_cli_inspect_plan_verify_and_no_overwrite(source, tmp_path, capsys):
    assert main(["inspect", str(source)]) == 0
    assert json.loads(capsys.readouterr().out)["n_cells"] == 3
    plan = tmp_path / "mapping.json"
    assert main(["plan", str(source), "--output", str(plan)]) == 0
    assert main(["plan", str(source), "--output", str(plan)]) == 1
    output = tmp_path / "report.html"
    assert main(["verify", str(source), str(source), "--output", str(output)]) == 0
    assert "完整性检查" in output.read_text()


def test_empty_and_nonfinite_checks(source):
    dataset = read_dataset(source)
    assert verify(dataset, dataset, {}).status == "fail"
    with pytest.raises(ValueError):
        verify(dataset, dataset, rtol=float("nan"))
    dataset.matrices["X"].values = sparse.csr_matrix(np.full((3, 3), np.inf))
    assert verify(dataset, dataset).status == "fail"


def test_missing_metadata_value_is_not_empty_string(source):
    before = read_dataset(source)
    before.obs["text"] = [None, "", "NA"]
    after = deepcopy(before)
    after.obs["text"] = ["", "", "NA"]
    assert verify(before, after).status == "fail"


def test_single_cell_file(tmp_path, adata):
    path = tmp_path / "one.h5ad"
    adata[:1, :1].copy().write_h5ad(path)
    dataset = read_dataset(path)
    assert dataset.cells == ["c1"]
    Mapping.suggest(dataset).validate(dataset)
    assert verify(dataset, dataset).status == "pass"
