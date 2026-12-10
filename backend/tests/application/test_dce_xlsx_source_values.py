"""DCE spreadsheet evidence is literal source data, never calculated prices."""

from io import BytesIO
from zipfile import ZipFile

import pytest
from app.modules.dce.application.extraction import _project_document
from openpyxl import Workbook

MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def workbook_bytes(values):
    workbook = Workbook()
    workbook.active.title = "DPGF"
    for coordinate, value in values.items():
        workbook.active[coordinate] = value
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def project(raw):
    return _project_document(media_type=MIME, source_bytes=raw)


@pytest.mark.parametrize("value, expected", [(1, "1"), (0, "0"), (12.5, "12.5"), (-2, "-2")])
def test_literal_quantities_remain_source_values_with_exact_cell(value, expected):
    result = project(workbook_bytes({"A1": "Quantité estimative MOE", "E11": value}))
    quantity = next((f for f in result.fragments if f.locator_json.get("cell") == "E11"), None)
    assert quantity is not None
    assert quantity.text == expected
    assert quantity.locator_json == {
        "kind": "xlsx_cell",
        "sheet": "DPGF",
        "cell": "E11",
        "part": 1,
    }
    assert result.status == "COMPLETED"


def test_formula_is_source_expression_requiring_review_not_cached_result():
    raw = workbook_bytes({"A1": "Quantité estimative MOE", "E11": 1, "E12": "=E11*2"})
    output = BytesIO()
    with ZipFile(BytesIO(raw)) as source, ZipFile(output, "w") as target:
        for item in source.infolist():
            content = source.read(item)
            if item.filename == "xl/worksheets/sheet1.xml":
                content = content.replace(b"<f>E11*2</f><v></v>", b"<f>E11*2</f><v>999</v>")
            target.writestr(item, content)
    result = project(output.getvalue())
    assert result.status == "REVIEW_REQUIRED"
    assert result.failure_code == "XLSX_FORMULA_REVIEW_REQUIRED"
    formula = next(f for f in result.fragments if f.locator_json.get("cell") == "E12")
    assert formula.text == "=E11*2"
    assert formula.locator_json["kind"] == "xlsx_cell"
    assert all(f.text != "999" for f in result.fragments)


def test_text_only_workbook_retains_legacy_locator_and_status():
    result = project(workbook_bytes({"B2": "Désignation"}))
    assert result.status == "COMPLETED"
    assert result.fragments[0].locator_json == {
        "kind": "xlsx_cell",
        "sheet": "DPGF",
        "cell": "B2",
        "part": 1,
    }


def test_array_formula_expression_is_not_omitted_or_evaluated():
    from openpyxl.worksheet.formula import ArrayFormula

    raw = workbook_bytes({"A1": "Estimation", "E11": ArrayFormula(ref="E11", text="=SUM(E8:E9)")})
    result = project(raw)
    assert result.status == "REVIEW_REQUIRED"
    assert any(f.text == "=SUM(E8:E9)" for f in result.fragments)


def test_numeric_cells_obey_existing_fragment_limit(monkeypatch):
    import app.modules.dce.application.extraction as extraction

    monkeypatch.setattr(extraction, "MAX_XLSX_TEXT_CELLS", 1)
    result = project(workbook_bytes({"A1": 0, "A2": 1}))
    assert result.status == "REJECTED_LIMIT"
    assert result.fragments == ()
