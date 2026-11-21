"""Presentation helpers for the local workspace; no conversion logic lives here."""
import base64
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
    matrix = "".join(
        f'<rect x="{24 + col * 19}" y="{48 + row * 19}" width="11" height="11" '
        f'fill="{["#bd4935", "#ddd8cf", "#938b80"][(col * 3 + row * 5) % 7 % 3]}"/>'
        for row in range(7) for col in range(7)
    )
    points = [(314, 94), (327, 72), (334, 103), (344, 86), (355, 112), (367, 96),
              (327, 121), (310, 113), (348, 132), (373, 121), (390, 150), (403, 136),
              (413, 156), (395, 172), (420, 181), (375, 167), (445, 84), (457, 64),
              (470, 93), (450, 109), (480, 77), (466, 121), (484, 110), (429, 101)]
    scatter = "".join(f'<circle cx="{x}" cy="{y}" r="4" fill="#bd4935"/>' for x, y in points)
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 510 235">'
           '<g fill="none" stroke="#d2cdc3"><path d="M20 205h135M300 205h192"/>'
           '<path d="M290 35v170"/></g>' + matrix + scatter +
           '<g fill="none" stroke="#282820" stroke-width="2">'
           '<path d="M177 106h84m-12-10 12 10-12 10M261 136h-84m12-10-12 10 12 10"/>'
           '</g></svg>')
    graphic = base64.b64encode(svg.encode()).decode()
    st.markdown(
        '<div class="workspace-top"><span>SC Data Bridge / 数据转换</span>'
        '<span class="local-pill">本机处理</span></div>'
        '<header class="hero"><div class="hero-copy">'
        '<h1>跨越格式<br><em>延续探索</em></h1>'
        '<p>连接 Seurat 与 AnnData。<br>看清数据，明确映射，逐项核验。</p></div>'
        '<figure class="bridge-visual">'
        '<div class="figure-labels"><strong>Seurat <span>.rds</span></strong>'
        '<strong>AnnData <span>.h5ad</span></strong></div>'
        f'<img src="data:image/svg+xml;base64,{graphic}" alt="表达矩阵与坐标点阵的抽象转换示意"/>'
        '<figcaption>两种格式，同一份研究。<span>结构转换示意</span></figcaption>'
        '</figure></header>', unsafe_allow_html=True,
    )
