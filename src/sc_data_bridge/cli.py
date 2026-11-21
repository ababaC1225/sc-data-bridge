import argparse
import json
import subprocess
import sys
from pathlib import Path

from .io import BridgeError, read_dataset
from .mapping import Mapping
from .service import convert, doctor, load_mapping, save_report, write_new
from .verify import verify


def main(argv=None):
    parser = argparse.ArgumentParser(prog="sc-bridge", description="单细胞数据转换与完整性检查")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("doctor", help="检查 R 转换依赖")
    sub.add_parser("ui", help="启动本地可视化界面")
    inspect = sub.add_parser("inspect", help="查看文件结构")
    inspect.add_argument("input")
    inspect.add_argument("--assay", default="RNA")
    inspect.add_argument("--output")
    plan = sub.add_parser("plan", help="生成可编辑的映射 JSON")
    plan.add_argument("input")
    plan.add_argument("--assay", default="RNA")
    plan.add_argument("--output", required=True)
    conversion = sub.add_parser("convert", help="转换并全量核验")
    conversion.add_argument("input")
    conversion.add_argument("output")
    conversion.add_argument("--mapping", required=True, help="先运行 plan，再确认映射含义")
    check = sub.add_parser("verify", help="比较两个文件，可传入跨格式映射")
    check.add_argument("source")
    check.add_argument("target")
    check.add_argument("--mapping")
    check.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "doctor":
            result = doctor()
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["conversion_ready"] else 1
        if args.command == "ui":
            return subprocess.call([sys.executable, "-m", "streamlit", "run",
                                    str(Path(__file__).with_name("app.py")),
                                    "--server.address=127.0.0.1",
                                    "--browser.gatherUsageStats=false"])
        if args.command == "inspect":
            text = json.dumps(read_dataset(args.input, args.assay).inventory(),
                              ensure_ascii=False, indent=2)
            if args.output:
                write_new(Path(args.output), text)
            else:
                print(text)
            return 0
        if args.command == "plan":
            dataset = read_dataset(args.input, args.assay)
            mapping = Mapping.suggest(dataset, args.assay)
            write_new(Path(args.output), json.dumps(mapping.to_dict(), ensure_ascii=False, indent=2))
            print(f"映射已写入 {args.output}；请确认 counts/data 的来源后再转换。")
            return 0
        mapping = load_mapping(args.mapping)
        if args.command == "convert":
            report = convert(args.input, args.output, mapping)
            print(f"检查结果：{report.status}；报告：{args.output}.report.html")
            return 2 if report.status == "fail" else 0
        assay = mapping.assay if mapping else "RNA"
        before, after = read_dataset(args.source, assay), read_dataset(args.target, assay)
        if before.format != after.format and mapping is None:
            raise BridgeError("跨格式核验必须通过 --mapping 指定矩阵对应关系。")
        report = verify(before, after, mapping.targets(after.format) if mapping else None,
                        mapping.embeddings if mapping else True)
        if mapping:
            for item in mapping.omissions(before):
                report.add(f"未核验/{item}", "warning", "不在本次映射范围内。")
        report.context.update({"source": str(args.source), "target": str(args.target),
                               "mapping": mapping.to_dict() if mapping else None})
        save_report(report, args.output)
        print(f"检查结果：{report.status}；报告：{args.output}")
        return 2 if report.status == "fail" else 0
    except KeyboardInterrupt:
        return 130
    except (BridgeError, OSError, ValueError, TypeError, KeyError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
