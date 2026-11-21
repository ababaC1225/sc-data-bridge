"""Local Streamlit workspace. Run with `sc-bridge ui`."""
import hashlib
import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from sc_data_bridge.io import read_dataset
from sc_data_bridge.mapping import Mapping
from sc_data_bridge.service import convert, doctor
from sc_data_bridge.ui import (
    apply_styles,
    empty_state,
    file_badge,
    format_route,
    masthead,
    section,
    steps,
)

st.set_page_config(page_title="SC Data Bridge · 数据工作台", page_icon="↔", layout="wide")
apply_styles()

has_data = st.session_state.get("dataset") is not None
has_report = st.session_state.get("report") is not None
current_step = 3 if has_report else 1 if has_data else 0

with st.sidebar:
    st.markdown('''<div class="brand"><div class="brand-mark" aria-hidden="true"><svg viewBox="0 0 48 48"><path d="M7 17h32m-9-9 9 9-9 9M41 32H9m9-9-9 9 9 9"/></svg></div>
      <div><strong>SC Data<br>Bridge<span>.</span></strong><small>单细胞数据工作台</small></div></div>
      <div class="sidebar-label">工作空间</div>''', unsafe_allow_html=True)
    for number, title, anchor, available in [
        (0, "数据检查", "import-data", True),
        (1, "映射与转换", "map-data", has_data),
        (3, "完整性报告", "integrity-report", has_report),
    ]:
        selected = " selected" if current_step == number else ""
        if not available:
            selected += " unavailable"
        tag = "a" if available else "div"
        href = f' href="#{anchor}"' if available else ""
        st.markdown(f'<{tag}{href} class="sidebar-link{selected}">'
                    f'<span>0{1 if number == 0 else 2 if number == 1 else 3}</span>{title}</{tag}>',
                    unsafe_allow_html=True)
    st.divider()
    st.markdown('<div class="sidebar-label">运行环境</div>', unsafe_allow_html=True)
    health = st.session_state.get("backend_health")
    if health:
        if health["conversion_ready"]:
            st.success("转换环境已就绪", icon="✓")
        else:
            st.warning("转换依赖待安装", icon="⚠")
        with st.expander("查看环境详情"):
            st.json(health)
    else:
        st.caption("检查 R 环境，确认转换依赖可用。")
    if st.button("检查转换依赖", use_container_width=True):
        with st.spinner("检查环境…"):
            st.session_state.backend_health = doctor()
        st.rerun()
    st.markdown('''<div class="privacy-note"><strong>本地处理，安心使用</strong>
      <p>数据由本机进程读取和转换。检查结果与源文件分开保存。</p></div>''',
                unsafe_allow_html=True)
    with st.expander("支持范围与使用提示"):
        st.caption("支持普通单细胞 RNA 的单个 assay。首版不支持空间图像和复杂多组学。")
        st.caption("检查会将数据读入内存。大文件建议使用本地路径，并预留足够的内存和磁盘空间。")

masthead()
steps(current_step)

source = None
inspect_requested = st.session_state.pop("inspect_requested", False)
main, guide = st.columns([1.65, 1], gap="large")
with main, st.container(key="import-panel"):
    section("01", "选择并检查数据", "从一个 Seurat 或 AnnData 文件开始。", "import-data")
    mode = st.radio("文件来源", ["本地路径", "选择文件"], horizontal=True,
                    key="source_mode", label_visibility="collapsed")
    if mode == "本地路径":
        location = st.text_input("数据文件路径", placeholder="输入 .h5ad 或 .rds 文件的完整路径",
                                 key="source_path")
        if location:
            source = Path(location).expanduser()
    else:
        upload = st.file_uploader("选择 .h5ad 或 Seurat .rds", type=["h5ad", "rds"])
        if upload is not None:
            digest = hashlib.sha256(upload.getbuffer()).hexdigest()
            if st.session_state.get("upload_digest") != digest:
                previous = st.session_state.get("upload_tmp")
                if previous:
                    previous.cleanup()
                directory = tempfile.TemporaryDirectory(prefix="sc-bridge-upload-")
                st.session_state.upload_tmp = directory
                uploaded_path = Path(directory.name) / ("input" + Path(upload.name).suffix.lower())
                uploaded_path.write_bytes(upload.getbuffer())
                st.session_state.upload_digest = digest
                st.session_state.upload_path = str(uploaded_path)
            source = Path(st.session_state.upload_path)
    with st.expander("Assay 设置", expanded=False):
        assay = st.text_input("Seurat RNA assay 名称", "RNA")
        st.caption("通常保留 RNA 即可。读取 RDS 时选择源 assay，导出 RDS 时作为目标 assay 名称。")
    identity = None
    if source is not None:
        try:
            stat = source.stat()
            if source.is_file():
                identity = (str(source.resolve()), stat.st_size, stat.st_mtime_ns, assay)
                file_badge(upload.name if mode == "选择文件" else source.name, stat.st_size)
            else:
                st.warning("请选择数据文件，而不是文件夹。")
        except OSError:
            st.warning("文件不存在或不可读取，请检查路径。")
    if st.session_state.get("identity") != identity:
        for key in ("dataset", "report", "output_file", "report_mapping"):
            st.session_state.pop(key, None)
        st.session_state.identity = identity
        # Keep the progress indicator and sidebar synchronized with the selected file.
        if has_data or has_report:
            if inspect_requested:
                st.session_state.inspect_requested = True
            st.rerun()
    inspect_col, demo_col = st.columns(2)
    inspect_clicked = inspect_col.button("检查文件", type="primary", disabled=identity is None,
                                          use_container_width=True)
    demo_path = Path(__file__).resolve().parents[2] / "data" / "demo.h5ad"
    if demo_path.is_file():
        def open_demo():
            st.session_state.source_mode = "本地路径"
            st.session_state.source_path = str(demo_path)
            st.session_state.inspect_requested = True
        demo_col.button("试用演示数据", on_click=open_demo, use_container_width=True)
    st.caption("检查只读取文件，不修改源数据。")
    if inspect_clicked or (inspect_requested and identity is not None):
        try:
            with st.spinner("读取文件并检查结构…"):
                st.session_state.dataset = read_dataset(source, assay)
            st.rerun()
        except (RuntimeError, OSError, ValueError, TypeError, KeyError) as exc:
            st.error(str(exc))

with guide, st.container(key="guide-panel"):
    st.markdown('<h2 class="guide-heading">转换有据，结果可查。</h2>', unsafe_allow_html=True)
    format_route(source.suffix.lower().lstrip(".") if source else None)
    st.markdown('''<div class="guide-title">每一次转换，逐项核验</div>
      <div class="check-item"><b aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m5 12 4 4 10-10"/></svg></b><span><strong>细胞与基因</strong><small>检查遗漏、重名和顺序变化</small></span></div>
      <div class="check-item"><b aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m5 12 4 4 10-10"/></svg></b><span><strong>表达矩阵</strong><small>全量比较所选矩阵的数值</small></span></div>
      <div class="check-item"><b aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m5 12 4 4 10-10"/></svg></b><span><strong>注释与降维</strong><small>检查注释值、坐标及列名是否保留</small></span></div>
      <div class="guide-foot">不支持或未选择的内容会单独列出。<br>核验失败时，仅生成报告。</div>''',
                unsafe_allow_html=True)

dataset = st.session_state.get("dataset")
if dataset is None:
    empty_state()
else:
    inventory = dataset.inventory()
    st.markdown("")
    columns = st.columns(4)
    for col, title, value in zip(columns, ["细胞", "基因", "表达矩阵", "降维"],
                                 [len(dataset.cells), len(dataset.genes),
                                  len(dataset.matrices), len(dataset.embeddings)]):
        col.metric(title, f"{value:,}")
    with st.container(key="overview-panel"):
        section("↳", "数据概览", "文件中的真实结构，转换前一目了然。", "data-overview")
        matrix_tab, obs_tab, embedding_tab, details_tab = st.tabs(
            ["表达矩阵", "细胞注释", "降维坐标", "完整结构"])
        with matrix_tab:
            rows = [{"矩阵位置": key, "细胞 × 基因": " × ".join(f"{n:,}" for n in item["shape"]),
                     "存储方式": "稀疏" if item["sparse"] else "稠密", "数值类型": item["dtype"],
                     "非有限值": item["nonfinite"]}
                    for key, item in inventory["matrices"].items()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True, row_height=60)
        with obs_tab:
            st.caption("展示前 20 个细胞的注释。完整核验会检查全部细胞。")
            st.dataframe(dataset.obs.head(20), use_container_width=True, row_height=60)
        with embedding_tab:
            if dataset.embeddings:
                for name, embedding in dataset.embeddings.items():
                    st.caption(f"{name} · {embedding.values.shape[1]} 个维度")
                    values = embedding.values[:10]
                    if hasattr(values, "toarray"):
                        values = values.toarray()
                    st.dataframe(pd.DataFrame(values, index=embedding.rows[:10],
                                              columns=embedding.columns), use_container_width=True, row_height=60)
            else:
                st.info("这个文件没有可预览的数值降维坐标。")
        with details_tab:
            st.json(inventory, expanded=False)

    with st.container(key="mapping-panel"):
        section("02", "确认数据映射", "为每一份矩阵选择明确的目标位置。", "map-data")
        suggested = Mapping.suggest(dataset, assay)
        keys = list(dataset.matrices)
        if not keys:
            st.error("没有可转换的表达矩阵。")
            st.stop()
        widget_key = hashlib.sha256(repr(identity).encode()).hexdigest()[:12]
        options = [None] + keys
        x_col, counts_col, data_col = st.columns(3, gap="medium")
        with x_col:
            x = st.selectbox("主矩阵 → X", keys, index=keys.index(suggested.x), key="x" + widget_key)
            st.caption("用于下游分析的主表达矩阵")
        with counts_col:
            counts = st.selectbox("原始计数 → counts", options, index=options.index(suggested.counts),
                                  format_func=lambda v: v or "不映射 / 来源不明", key="counts" + widget_key)
            st.caption("未归一化的原始计数")
        with data_col:
            data = st.selectbox("归一化结果 → data", options, index=options.index(suggested.data),
                                format_func=lambda v: v or "不映射 / 来源不明", key="data" + widget_key)
            st.caption("已经完成归一化的表达结果")
        st.caption("请根据数据来源确认含义；整数矩阵不一定是原始计数，工具不会执行归一化。")
        embeddings = st.checkbox("保留降维坐标并检查列名", value=True, key="emb" + widget_key)
        mapping = Mapping(x, counts, data, embeddings, assay)
        if st.session_state.get("report") and st.session_state.get("report_mapping") != mapping.to_dict():
            for key in ("report", "output_file", "report_mapping"):
                st.session_state.pop(key, None)
            st.rerun()
        omissions = mapping.omissions(dataset)
        if omissions:
            st.warning("有内容不会转换，请在继续前查看。")
            with st.expander(f"查看 {len(omissions)} 项未映射内容"):
                st.dataframe(pd.DataFrame({"未转换内容": omissions}), hide_index=True, row_height=60,
                             use_container_width=True)
        st.download_button("下载映射 JSON", json.dumps(mapping.to_dict(), ensure_ascii=False, indent=2),
                           "mapping.json", "application/json")

    with st.container(key="convert-panel"):
        section("03", "转换并全量核验", "转换后重新读取文件，逐项检查数据是否保留。", "convert-data")
        suffix = ".rds" if dataset.format == "h5ad" else ".h5ad"
        output = st.text_input("输出文件路径", str(Path.cwd() / "outputs" / ("converted" + suffix)),
                               key="dest" + widget_key)
        st.caption("转换文件与 HTML / JSON 报告保存到此目录；已有文件不会被覆盖。")
        if st.button("开始转换与全量检查", type="primary", use_container_width=True):
            st.session_state.pop("report", None)
            st.session_state.pop("output_file", None)
            try:
                with st.status("正在转换与核验，请稍候…", expanded=True) as status:
                    st.write("读取源数据 → 执行映射 → 重新读取目标 → 全量核验")
                    report = convert(source, output, mapping)
                    status.update(label="核验完成" if report.status != "fail" else "核验未通过",
                                  state="complete" if report.status != "fail" else "error")
                st.session_state.report = report
                st.session_state.report_mapping = mapping.to_dict()
                if report.status != "fail":
                    st.session_state.output_file = output
                st.rerun()
            except (RuntimeError, OSError, ValueError, TypeError, KeyError) as exc:
                st.error(str(exc))

report = st.session_state.get("report")
if report:
    with st.container(key="report-panel"):
        section("04", "完整性报告", "每一项差异都有记录，每一份结果都可追溯。", "integrity-report")
        {"pass": st.success, "warning": st.warning, "fail": st.error}[report.status](
            {"pass": "所列检查全部通过。", "warning": "转换完成，请查看遗漏或表示变化。",
             "fail": "核验失败：未发布转换文件，请查看报告。"}[report.status])
        summary = st.columns(3)
        for column, state, label in zip(summary, ["pass", "warning", "fail"], ["通过", "需关注", "失败"]):
            column.metric(label, sum(item["status"] == state for item in report.checks))
        checks = pd.DataFrame(report.checks).rename(columns={"name": "检查项", "status": "状态", "detail": "结果"})
        checks["状态"] = checks["状态"].map({"pass": "✓ 通过", "warning": "△ 需关注", "fail": "✕ 失败"})
        st.dataframe(checks, use_container_width=True, hide_index=True, row_height=60)
        html_col, json_col = st.columns(2)
        html_col.download_button("下载 HTML 报告", report.html(), "integrity-report.html", "text/html",
                                  use_container_width=True)
        json_col.download_button("下载 JSON 报告", report.json(), "integrity-report.json", "application/json",
                                  use_container_width=True)
        output_file = st.session_state.get("output_file")
        if output_file:
            st.success(f"转换文件已保存：{output_file}")

st.markdown('''<div class="footer"><span>SC Data Bridge · 单细胞数据的可靠衔接</span>
  <span>本地处理 &nbsp; / &nbsp; 显式映射 &nbsp; / &nbsp; 全量核验</span></div>''', unsafe_allow_html=True)
