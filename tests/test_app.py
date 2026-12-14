from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize("ready", [True, False])
def test_dependency_check_keeps_home_usable(source, monkeypatch, ready):
    from sc_data_bridge import __file__ as package_path
    from sc_data_bridge import service

    monkeypatch.setattr(service, "doctor", lambda: {"conversion_ready": ready})
    app = AppTest.from_file(str(Path(package_path).with_name("app.py"))).run()
    next(b for b in app.button if b.label == "检查转换依赖").click().run()
    assert not app.exception
    messages = app.success if ready else app.warning
    expected = "转换环境已就绪" if ready else "转换依赖待安装"
    assert any(item.value == expected for item in messages)
    app.text_input[0].set_value(str(source)).run()
    next(b for b in app.button if b.label == "检查文件").click().run()
    assert not app.exception
    assert len(app.metric) == 4


def test_local_ui_inspection(source):
    from sc_data_bridge import __file__ as package_path
    app_path = Path(package_path).with_name("app.py")
    app = AppTest.from_file(str(app_path)).run()
    assert not app.exception
    app.text_input[0].set_value(str(source)).run()
    next(button for button in app.button if button.label == "检查文件").click().run()
    assert not app.exception
    assert len(app.metric) == 4
    assert app.selectbox[0].value == "X"


def test_selection_change_clears_preview(source):
    from sc_data_bridge import __file__ as package_path

    app = AppTest.from_file(str(Path(package_path).with_name("app.py"))).run()
    assert next(b for b in app.button if b.label == "检查文件").disabled
    app.text_input[0].set_value(str(source)).run()
    next(b for b in app.button if b.label == "检查文件").click().run()
    assert len(app.metric) == 4
    app.text_input[0].set_value("").run()
    assert not app.exception
    assert not app.metric
    assert next(b for b in app.button if b.label == "检查文件").disabled


def test_report_display_and_mapping_change(source, monkeypatch):
    from sc_data_bridge import __file__ as package_path
    from sc_data_bridge import service
    from sc_data_bridge.verify import Report

    report = Report()
    report.add("矩阵值", "pass", "全量检查通过")
    report.add("分类定义", "warning", "分类水平改变")
    monkeypatch.setattr(service, "convert", lambda *args, **kwargs: report)
    app = AppTest.from_file(str(Path(package_path).with_name("app.py"))).run()
    app.text_input[0].set_value(str(source)).run()
    next(b for b in app.button if b.label == "检查文件").click().run()
    next(b for b in app.button if b.label == "开始转换与全量检查").click().run()
    assert not app.exception
    assert len(app.metric) == 7
    assert any("转换完成" in item.value for item in app.warning)
    app.checkbox[0].uncheck().run()
    assert not app.exception
    assert len(app.metric) == 4
    assert "report" not in app.session_state
