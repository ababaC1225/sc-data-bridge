import importlib.metadata
import json
import os
import shutil
import tempfile
from pathlib import Path

from .compat import normalize_singleton_dataframes
from .io import BridgeError, read_dataset, run_r
from .mapping import Mapping
from .verify import Report, verify


def write_new(path: Path, text: str):
    with path.open("x", encoding="utf-8") as handle:
        handle.write(text)


def convert(source: str | Path, output: str | Path, mapping: Mapping | None = None) -> Report:
    source, output = Path(source).resolve(), Path(output).resolve()
    expected = {".rds": ".h5ad", ".h5ad": ".rds"}.get(source.suffix.lower())
    if expected is None or output.suffix.lower() != expected:
        raise BridgeError("转换必须为 .rds → .h5ad 或 .h5ad → .rds。")
    paths = [output, Path(str(output) + ".report.json"), Path(str(output) + ".report.html")]
    if source in paths or any(p.exists() for p in paths):
        raise BridgeError("输出文件或报告已存在，请换一个输出路径；不会覆盖已有文件。")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Check the backend before loading potentially large input data.
    versions = run_r("doctor")
    before = read_dataset(source, mapping.assay if mapping else "RNA")
    mapping = mapping or Mapping.suggest(before)
    mapping.validate(before)
    with tempfile.TemporaryDirectory(prefix=".sc-bridge-", dir=output.parent) as tmp:
        candidate = Path(tmp) / ("converted" + expected)
        log = run_r("convert", source, candidate, mapping.to_dict())
        repairs = normalize_singleton_dataframes(candidate) if expected == ".h5ad" else []
        after = read_dataset(candidate, mapping.assay)
        report = verify(before, after, mapping.targets(after.format), mapping.embeddings)
        if repairs:
            report.add("单行注释存储兼容修复", "warning",
                       "将后端写出的标量注释改为长度为 1 的数组，随后全量核验：" + ", ".join(repairs))
        for item in mapping.omissions(before):
            report.add(f"未转换/{item}", "warning", "首版未映射；需要时请从源文件单独处理。")
        if mapping.counts is None:
            report.add("原始计数", "warning", "未指定 counts；不能确认原始计数是否保留。")
        if mapping.data is None:
            report.add("归一化结果", "warning", "未指定 data；不能确认归一化结果是否保留。")
        if log.strip():
            report.add("转换后端日志", "warning", log.strip())
        report.context.update({
            "source": str(source), "requested_output": str(output),
            "mapping": mapping.to_dict(), "r_backend": versions.strip(),
            "python_packages": {p: importlib.metadata.version(p)
                                for p in ("sc-data-bridge", "anndata", "numpy", "pandas")},
            "source_inventory": before.inventory(), "target_inventory": after.inventory(),
            "output_published": report.status != "fail",
        })
        # Create reports without overwriting; only publish a verified candidate.
        staged_json = Path(tmp) / "report.json"
        staged_html = Path(tmp) / "report.html"
        staged_json.write_text(report.json(), encoding="utf-8")
        staged_html.write_text(report.html(), encoding="utf-8")
        created = []
        try:
            for staged, final in ((staged_json, paths[1]), (staged_html, paths[2])):
                os.link(staged, final)
                created.append(final)
            if report.status != "fail":
                os.link(candidate, output)  # same filesystem; exclusive and atomic publication
                created.append(output)
        except OSError:
            for path in created:
                path.unlink(missing_ok=True)
            raise
    return report


def save_report(report: Report, path: str | Path):
    path = Path(path)
    write_new(path, report.html() if path.suffix.lower() == ".html" else report.json())


def load_mapping(path: str | None) -> Mapping | None:
    if path is None:
        return None
    return Mapping(**json.loads(Path(path).read_text(encoding="utf-8")))


def doctor() -> dict:
    result = {"python": "ready", "Rscript": shutil.which("Rscript"), "conversion_ready": False}
    try:
        result["r_packages"] = run_r("doctor").strip()
        result["conversion_ready"] = True
    except BridgeError as exc:
        result["message"] = str(exc)
    return result
