# SC Data Bridge

**看清单细胞文件里有什么，明确选择映射，再检查转换中发生了什么。**

仓库和文件夹：`sc-data-bridge` · Python 包：`sc_data_bridge` · 命令：`sc-bridge`

SC Data Bridge 是面向普通单细胞 RNA 数据的本地工具，使用
[anndataR](https://anndatar.scverse.org/) 转换 Seurat `.rds` 与 AnnData `.h5ad`。
本项目负责结构预览、映射选择、独立核验与报告，不重新实现格式转换算法。

## 当前 MVP

- 本地可视化界面：选择文件/输入路径 → 预览 → 映射 → 转换 → 报告。
- CLI：`doctor`、`inspect`、`plan`、`convert`、`verify`、`ui`。
- 全量检查细胞/基因的缺失、重名和顺序变化。
- 对所选表达矩阵全量逐块比较：counts 精确比较；其他数值默认 `rtol=1e-7, atol=1e-8`。
- 检查细胞/基因注释值、缺失位置、分类水平和降维坐标；报告降维列名变化。
- R → H5AD 将降维坐标保存为 DataFrame，保留列名。
- JSON 和可离线打开的 HTML 报告，包含映射、版本、遗漏项、检查结果。
- 核验失败只输出报告；不发布转换结果。不覆盖已有文件。

**状态：早期 MVP。** Python 检查与界面有自动测试；真实 R 集成测试需要安装下面的
R 依赖。常规数据转换已在 Linux / Python 3.13 / anndataR 1.2.3 / Seurat 5.5.1 /
SeuratObject 5.4.0 上验证。更多真实研究数据仍需持续补充。

## 安装与启动

需要 Python 3.11+。在仓库目录运行：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
sc-bridge ui
```

打开终端显示的本地地址（通常为 `http://127.0.0.1:8501`）。文件在本机处理。
如果已在本仓库创建 `.venv` 和 `.r-env`，可直接运行 `bash scripts/start.sh`，自动使用这两个环境。
H5AD 预览和 H5AD 之间的检查只需要 Python；RDS 预览还需要 R、SeuratObject、Matrix、jsonlite。
双向转换额外需要 Seurat、anndataR 和 rhdf5。

安装与当前 Bioconductor 相容的 R 后，运行：

```bash
Rscript scripts/install_r_deps.R
sc-bridge doctor
```

也可以使用独立的 Conda 环境（无需系统管理员权限）：

```bash
conda env create --prefix .r-env -f environment-r.yml
export PATH="$PWD/.r-env/bin:$PATH"
.venv/bin/sc-bridge doctor
.venv/bin/sc-bridge ui
```

`doctor` 返回 `conversion_ready: true` 才能执行转换。安装方式依据
[anndataR 官方说明](https://anndatar.scverse.org/#installation)，系统需能编译所需 R 包。
无需把原始研究数据上传到第三方服务。只对自己信任的 RDS 文件使用 R 读取功能。

## 用演示文件体验

```bash
python scripts/make_demo.py
sc-bridge inspect data/demo.h5ad
sc-bridge verify data/demo.h5ad data/demo.h5ad --output outputs-demo.html
```

生成的是 4 个细胞、3 个基因的合成数据，包含稀疏 counts、log1p 后的 data、注释和带列名的 UMAP。
不下载真实患者或研究数据。再次运行不会覆盖已有演示文件。

## 转换

先生成并检查映射：

```bash
sc-bridge plan data/demo.h5ad --output mapping.json
# 编辑 mapping.json，确认 counts/data 的含义
sc-bridge convert data/demo.h5ad outputs/demo.rds --mapping mapping.json
```

示例 H5AD → Seurat 映射：

```json
{
  "x": "X",
  "counts": "layers/counts",
  "data": "layers/data",
  "embeddings": true,
  "assay": "RNA"
}
```

`x` 必填；`counts`、`data` 可为 `null`，表示来源未知或不映射。
整数矩阵不一定是原始计数，工具不会自动把 `X` 当作 counts，也不会进行归一化。
映射到 Seurat 后主矩阵位于 `RNA` assay 的 `X` layer，另外两个角色为 `counts` 和 `data` layer。
反向转换时，源名称使用 Seurat layer 名（例如 `counts`、`data`），目标为 AnnData 的 `X`、
`layers/counts`、`layers/data`。

转换输出：

```text
outputs/demo.rds              # 所列核验未失败时才生成
outputs/demo.rds.report.json
outputs/demo.rds.report.html
```

不在映射内的其他 layer、其他 assay 和不支持的结构会明确列入遗漏项。
即使转换文件可读，存在内容丢弃时也不会给出纯绿色报告。

已有文件也可单独比较：

```bash
sc-bridge verify data/demo.h5ad outputs/demo.rds \
  --mapping mapping.json --output comparison.html
```

`verify` 的跨格式比较必须指定映射；同格式默认按同名表达矩阵比较。
它检查源文件的内容是否保留，并非两个对象所有内部状态的完全等价证明。
返回码：`0` 为检查未失败（可能有 warning），`1` 为运行/依赖/输入错误，`2` 为核验失败。

## 检查的边界

| 内容 | 首版处理 |
| --- | --- |
| 单个选定 RNA assay 的完整 counts/data/X | 映射并全量核验 |
| 细胞/基因名称、顺序、注释 | 检查；不自动修复重名 |
| 数值降维坐标 | 映射、全量核验、检查列名 |
| 分类注释 | 比较值、缺失位置、分类水平和 ordered 属性 |
| 数值存储类型变化 | 注释类型变化提示；矩阵验收以数值为准，类型见结构清单 |
| `raw`、其他 layers、其他 assays | 未选择项/不支持项清单；不推断生物学含义 |
| `varm`、`varp`、`obsp`、`uns`、loadings、graphs、neighbors | 首版不映射、不核验内部内容 |
| Seurat active.ident、variable features、commands、misc 等分析状态 | 明确提示不保留；需要时先另存到注释 |
| 空间图像、复杂多组学、Seurat 分批拆开的部分 layers | 不支持；有图像的 Seurat 转换拒绝；部分 layer 映射拒绝 |

顺序改变会产生 warning，矩阵随后按标识符对齐比较。
NaN/Inf 不是“数值一致”的通过条件。矩阵比较不使用抽样或仅比较总和。
RDS 源与目标的核验数据直接从 SeuratObject 导出，不用同一个 anndataR 往返结果冒充原始值。
RDS 检查使用临时 Matrix Market 文件，完成后自动清理。
对 anndataR 1.2 在单行注释中写出的标量，工具按
[AnnData DataFrame 存储规范](https://anndata.readthedocs.io/en/stable/fileformat-prose.html#dataframe-specification-v0-2-0)
将暂存输出中的标量恢复为长度为 1 的数组，记录修复项后再核验数值；不修改源文件。

**内存限制：** 首版会读入整个对象（包括 H5AD）并为核验保留源、目标。
矩阵比较的稠密临时块约为一百万元素；这不代表整个程序是流式处理。
请确保足够的内存和临时磁盘空间，先以小文件验证。大队列 backed/chunked 读取属于后续工作。
界面文件选择器有 Streamlit 的上传大小限制，大文件请使用本地路径。

## 开发与测试

```bash
python -m pip install -e '.[dev]'
ruff check src tests scripts
pytest -q
# 安装 R 依赖后，强制真实转换测试，缺依赖时直接失败
SC_BRIDGE_REQUIRE_R=1 pytest -q -m integration
```

`constraints-tested.txt` 记录本地验证使用的 Python 核心依赖版本。
在 Python 3.13 上可用 `pip install -c constraints-tested.txt -e '.[dev]'` 复现这些版本；
这不是全部传递依赖的锁文件。

测试覆盖稀疏/稠密等价、计数变化、整数精度、细胞/基因顺序变化、标识符遗漏或重名、
注释和缺失值变化、分类水平、降维列名、未支持结构提示、CLI、界面预览、已有文件保护、
核验失败时不发布结果，以及真实 Seurat ↔ H5AD 往返。

目录：`src/sc_data_bridge/` 为 Python 核心与界面，`src/sc_data_bridge/r/bridge.R` 为 R 适配器，
`tests/` 为测试，`scripts/` 为依赖安装和演示数据脚本。

## 依据与后续方向

- [官方 Seurat 映射说明](https://anndatar.scverse.org/articles/usage_seurat.html)
- [as_AnnData 参数](https://anndatar.scverse.org/reference/as_AnnData.html)
- [as_Seurat 参数](https://anndatar.scverse.org/reference/as_Seurat.html)
- [降维列名保留请求 #459](https://github.com/scverse/anndataR/issues/459)

下一步优先扩大真实数据测试集、固定经过验证的 R/Python 兼容版本、处理大文件，
再逐项扩展 raw、loadings 和 graphs；空间和多组学不属于当前验收范围。

MIT License。项目名用于本仓库，不代表已注册商标或已占用同名 PyPI 包。
