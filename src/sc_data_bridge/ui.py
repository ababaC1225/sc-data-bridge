"""Presentation helpers for the local workspace; no conversion logic lives here."""
import base64
import inspect
from html import escape
from pathlib import Path

import streamlit as st


def apply_styles():
    css = (Path(__file__).parent / "assets" / "workspace.css").read_text(encoding="utf-8")
    # Inline the bundled display font so remote users need no external font request.
    font = (Path(__file__).parent / "assets" / "bridge-display.ttf").read_bytes()
    encoded = base64.b64encode(font).decode("ascii")
    face = ("@font-face{font-family:Bridge Display;src:url(data:font/ttf;base64,"
            + encoded + ") format('truetype');font-weight:400 700;font-display:swap;}")
    st.markdown(f"<style>{face}{css}</style>", unsafe_allow_html=True)


def section(number: str, title: str, description: str, anchor: str):
    st.markdown(
        f'<div class="section-heading" id="{escape(anchor)}">'
        f'<span class="section-number">{escape(number)}</span>'
        f'<div><h2>{escape(title)}</h2><p>{escape(description)}</p></div></div>',
        unsafe_allow_html=True,
    )


def steps(current: int):
    items = []
    for index, label in enumerate(["选择数据", "确认映射", "转换核验", "查看报告"]):
        state = "complete" if index < current else "active" if index == current else "pending"
        mark = "✓" if index < current else f"0{index + 1}"
        items.append(f'<div class="workflow-step {state}"><span>{mark}</span>'
                     f'<strong>{label}</strong></div>')
    st.markdown('<div class="workflow" aria-label="转换流程">' + "".join(items) + '</div>',
                unsafe_allow_html=True)


def format_route(source_format: str | None = None):
    source, target = ("AnnData", "Seurat") if source_format == "h5ad" else ("Seurat", "AnnData")
    left, right = (".h5ad", ".rds") if source_format == "h5ad" else (".rds", ".h5ad")
    st.markdown(
        f'<div class="format-route"><div><span class="format-icon">{source[0]}</span>'
        f'<div><strong>{source}</strong><code>{left}</code></div></div>'
        '<span class="route-arrow" aria-hidden="true"><svg viewBox="0 0 48 32">'
        '<path d="M4 10h38m-8-8 8 8-8 8"/>'
        + ('<path d="M44 24H6m8-8-8 8 8 8"/>' if not source_format else '')
        + '</svg></span>' 
        f'<div><span class="format-icon target">{target[0]}</span>'
        f'<div><strong>{target}</strong><code>{right}</code></div></div></div>',
        unsafe_allow_html=True,
    )


def empty_state():
    st.markdown('''<div class="empty-state">
      <div class="empty-symbol" aria-hidden="true"><svg viewBox="0 0 48 48">
      <path d="M8 10h32v28H8zM8 19h32M19 19v19M29 19v19"/></svg></div>
      <h3>数据概览将在这里呈现</h3>
      <p>检查文件后，即可预览表达矩阵、细胞注释与降维坐标。</p>
      <div class="empty-tags"><span>表达矩阵</span><span>细胞注释</span><span>降维坐标</span></div>
    </div>''', unsafe_allow_html=True)


def file_badge(name: str, size: int):
    display_size = f"{size / 1024 / 1024:.1f} MB" if size >= 1024 * 1024 else f"{size / 1024:.1f} KB"
    st.markdown(f'<div class="file-badge"><span class="file-dot"></span>'
                f'<strong>{escape(name)}</strong><span>{display_size}</span></div>',
                unsafe_allow_html=True)


def masthead():
    # Abstract format translation; this is not measured research data.
    cells = "".join(
        f'<rect class="matrix-cell" style="--cell-delay:{(col * .12 + row * .08 + (1.3 if x == 348 else 0)):.2f}s" x="{x + col * 15}" y="{79 + row * 15}" width="9" height="9" rx="1" '
        f'fill="{["#f6f5f0", "#d4d4c8", "#b34532"][(col + row * 3) % 5 % 3]}" '
        f'opacity="{0.35 if (col + row) % 4 == 0 else 0.9}"/>'
        for x in (42, 348) for row in range(8) for col in range(8)
    )
    threads = "".join(
        f'<path class="bridge-thread" style="--flow-delay:{row * -.3}s" d="M162 {83 + row * 15} C230 {83 + row * 15}, '
        f'270 {188 - row * 15}, 340 {188 - row * 15}"/>'
        for row in range(8)
    )
    svg = ('<svg class="bridge-art" role="img" aria-label="Seurat 与 AnnData 的抽象结构映射示意，非真实数据" xmlns="http://www.w3.org/2000/svg" viewBox="0 48 500 176">'
           '<g fill="none" stroke="#f6f5f0" opacity=".12">'
           '<path d="M24 57h452M24 215h452M24 57v158M476 57v158"/>'
           '</g>' + cells + '<g fill="none" stroke="#d4d4c8" '
           'stroke-width="1.3" opacity=".4">' + threads + '</g>'
           '<g class="flow-particles" fill="none" stroke="#f6f5f0" stroke-width="3">'
           + threads + '</g>'
           '</svg>')
    graphic = base64.b64encode(svg.encode()).decode()
    body = (
        '<div class="workspace-top"><span>SC Data Bridge / 数据转换</span>'
        '<span class="local-pill">本机处理</span></div>'
        '<header class="hero"><div class="hero-copy">'
        '<h1>跨越格式<br><em>延续探索</em></h1>'
        '<p>连接 Seurat 与 AnnData。<br>看清数据，明确映射，逐项核验。</p></div>'
        '<figure class="bridge-visual">'
        '<div class="figure-labels"><strong>Seurat <span>.rds</span></strong>'
        '<strong>AnnData <span>.h5ad</span></strong></div>'
        f'<img class="bridge-art" src="data:image/svg+xml;base64,{graphic}" alt="结构转换示意，非真实数据"/>'
        '<figcaption>两种格式，同一份研究。<span>结构转换示意</span></figcaption>'
        '<button class="motion-toggle" type="button" aria-pressed="false" hidden>暂停动画</button>'
        '</figure></header>'
    )
    # Older Streamlit versions retain the static graphic without requiring JavaScript.
    if 'unsafe_allow_javascript' in inspect.signature(st.html).parameters:
        script = (Path(__file__).parent / 'assets' / 'workspace-motion.js').read_text()
        st.html(body + '<script>' + script + '</script>', unsafe_allow_javascript=True)
    else:
        st.html(body)
