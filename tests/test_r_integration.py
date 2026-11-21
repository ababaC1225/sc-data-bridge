import os
import subprocess
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
import pytest

from sc_data_bridge.io import read_dataset
from sc_data_bridge.mapping import Mapping
from sc_data_bridge.service import convert, doctor
from sc_data_bridge.verify import verify


@pytest.fixture(scope="module")
def r_backend():
    result = doctor()
    if not result["conversion_ready"]:
        if os.environ.get("SC_BRIDGE_REQUIRE_R") == "1":
            pytest.fail(str(result))
        pytest.skip("R conversion dependencies are not installed")
    return result


@pytest.mark.integration
def test_real_bidirectional_conversion(r_backend, source, tmp_path):
    original = read_dataset(source)
    rds = tmp_path / "converted.rds"
    first = convert(source, rds, Mapping.suggest(original))
    assert first.status != "fail", first.json()
    seurat = read_dataset(rds)
    assert seurat.embeddings["umap"].columns == original.embeddings["umap"].columns
    h5ad = tmp_path / "roundtrip.h5ad"
    second = convert(rds, h5ad, Mapping.suggest(seurat))
    assert second.status != "fail", second.json()
    check = verify(original, read_dataset(h5ad))
    assert check.status != "fail", check.json()


@pytest.mark.integration
def test_native_seurat_snapshot_and_conversion(r_backend, tmp_path):
    # A native R fixture ensures both sides aren't manufactured by the same converter.
    script = Path(__file__).parent / "fixtures" / "native.R"
    source = tmp_path / "native.rds"
    subprocess.run([r_backend["Rscript"], "--vanilla", str(script), str(source)], check=True)
    before = read_dataset(source)
    assert before.cells == ["cell-1", "cell-2", "cell-3"]
    assert before.embeddings["pca"].columns == ["PC_1", "PC_2"]
    output = tmp_path / "native.h5ad"
    report = convert(source, output, Mapping.suggest(before))
    assert report.status != "fail", report.json()
    assert read_dataset(output).embeddings["pca"].columns == ["PC_1", "PC_2"]


@pytest.mark.integration
@pytest.mark.parametrize("counts_from_x", [True, False])
def test_one_cell_no_annotations_or_reductions(r_backend, tmp_path, counts_from_x):
    source = tmp_path / "single.h5ad"
    obj = ad.AnnData(np.array([[2.0]]), obs=pd.DataFrame(index=["cell-1"]),
                    var=pd.DataFrame(index=["gene-1"]))
    obj.write_h5ad(source)
    rds = tmp_path / "single.rds"
    mapping = Mapping("X", counts="X" if counts_from_x else None)
    first = convert(source, rds, mapping)
    assert first.status != "fail", first.json()
    result = read_dataset(rds)
    assert result.cells == ["cell-1"]
    assert result.genes == ["gene-1"]
    target = tmp_path / "single-roundtrip.h5ad"
    second = convert(rds, target, Mapping.suggest(result))
    assert second.status != "fail", second.json()


@pytest.mark.integration
def test_x_and_counts_can_select_different_sources(r_backend, tmp_path, adata):
    adata.X = adata.layers["counts"].copy()
    source = tmp_path / "custom.h5ad"
    adata.write_h5ad(source)
    result = convert(source, tmp_path / "custom.rds",
                     Mapping("layers/data", counts="X", data="layers/data"))
    assert result.status != "fail", result.json()
