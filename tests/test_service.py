import json
import shutil

import pytest

from sc_data_bridge.io import BridgeError, read_dataset
from sc_data_bridge.mapping import Mapping
from sc_data_bridge.service import convert


def test_refuses_overwrite_before_backend(source, tmp_path):
    output = tmp_path / "existing.rds"
    output.write_text("keep me")
    with pytest.raises(BridgeError, match="已存在"):
        convert(source, output)
    assert output.read_text() == "keep me"


def test_missing_r_is_actionable(source, tmp_path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    with pytest.raises(BridgeError, match="Rscript"):
        convert(source, tmp_path / "new.rds")


def test_failed_verification_publishes_report_only(source, tmp_path, monkeypatch):
    from copy import deepcopy

    from sc_data_bridge import service
    before = read_dataset(source)
    after = deepcopy(before)
    after.format = "rds"
    after.matrices = {"X": after.matrices["X"], "counts": after.matrices["layers/counts"],
                      "data": after.matrices["layers/data"]}
    after.matrices["counts"].values[0, 1] += 1
    monkeypatch.setattr(service, "run_r", lambda action, *args, **kw: "")
    monkeypatch.setattr(service, "read_dataset", lambda path, *args: before if path == source else after)
    output = tmp_path / "candidate.rds"
    report = convert(source, output, Mapping.suggest(before))
    assert report.status == "fail"
    assert not output.exists()
    saved = json.loads((tmp_path / "candidate.rds.report.json").read_text())
    assert saved["context"]["output_published"] is False
