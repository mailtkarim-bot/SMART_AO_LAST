from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile

import pytest
from openpyxl import Workbook, load_workbook


def template(formula="SUM(E2:E3)"):
    w = Workbook()
    s = w.active
    s.title = "Prix"
    s["A1"] = "DPGF"
    s["E2"] = 2
    s["E3"] = 3
    s["E4"] = "=" + formula
    for row in (2, 3, 4):
        for col in "FGH":
            s[f"{col}{row}"].number_format = "#,##0.00"
    b = BytesIO()
    w.save(b)
    return b.getvalue()


def inspect(raw):
    from app.modules.membership.infrastructure.native_price_xlsx import inspect_native_price

    return inspect_native_price(raw)


def fill(raw, loc="Prix!G2", value="12.34"):
    from app.modules.membership.infrastructure.native_price_xlsx import render_native_price

    r = next(r for r in inspect(raw)["regions"] if r["locator"] == loc)
    return render_native_price(
        raw, [{**r, "value": value, "source_line_id": "line", "value_kind": "UNIT_PRICE_HT"}]
    )


def test_numeric_fill_preserves_frame_formula_styles_and_other_zip_parts():
    raw = template()
    before = sha256(raw).hexdigest()
    result = fill(raw)
    w = load_workbook(BytesIO(result["content"]))
    assert w["Prix"]["G2"].value == 12.34 and w["Prix"]["G2"].data_type == "n"
    assert w["Prix"]["E4"].value == "=SUM(E2:E3)" and w["Prix"]["E2"].value == 2
    assert w["Prix"]["G2"].number_format == "#,##0.00"
    with ZipFile(BytesIO(raw)) as a, ZipFile(BytesIO(result["content"])) as b:
        assert a.namelist() == b.namelist()
        assert [n for n in a.namelist() if a.read(n) != b.read(n)] == ["xl/worksheets/sheet1.xml"]
    assert sha256(raw).hexdigest() == before
    assert result["formulas"][0]["state"] == "PRESERVED_NOT_RECALCULATED"
    assert result["cells"][0]["value"] == "12.34"


def test_source_formulas_are_not_globally_enabled_for_the_technical_frame():
    from app.modules.preparation.infrastructure.buyer_xlsx import inspect_template

    with pytest.raises(ValueError, match="ACTIVE_CONTENT"):
        inspect_template(template())
    assert inspect(template())["formulas"]


@pytest.mark.parametrize(
    "formula",
    [
        'WEBSERVICE("https://invalid.example")',
        'HYPERLINK("x")',
        "'[other.xlsx]x'!A1",
        "NOW()",
        "SUM(E2:E3)+FOO()",
    ],
)
def test_nonlocal_or_unrecognized_formulas_are_refused(formula):
    with pytest.raises(ValueError, match="FORMULA"):
        inspect(template(formula))


def test_formula_dependencies_and_formula_cells_cannot_be_written():
    raw = template("SUM(F2:F3)")
    with pytest.raises(ValueError, match="FORMULA_INPUT"):
        fill(raw, "Prix!F2", "2")
    from app.modules.membership.infrastructure.native_price_xlsx import render_native_price

    with pytest.raises(ValueError):
        render_native_price(
            raw, [{"locator": "Prix!E4", "expected_xml_sha256": "f" * 64, "value": "2"}]
        )


@pytest.mark.parametrize("value", ["=1+1", "-1", "NaN", "Infinity", "90071992547409.91"])
def test_not_numeric_negative_nonfinite_or_excel_precision_loss_is_refused(value):
    with pytest.raises(ValueError, match="NUMBER|PRECISION"):
        fill(template(), value=value)


def test_unknown_value_is_left_blank_and_reported_not_zero():
    result = fill(template(), value=None)
    assert load_workbook(BytesIO(result["content"]))["Prix"]["G2"].value is None
    assert result["cells"][0]["state"] == "MISSING"


def test_single_cell_array_arithmetic_is_preserved_without_execution():
    from app.modules.preparation.infrastructure.buyer_xlsx import S
    from lxml import etree

    raw = template("SUM(E2:E3*20)")
    out = BytesIO()
    with ZipFile(BytesIO(raw)) as a, ZipFile(out, "w") as b:
        for entry in a.infolist():
            data = a.read(entry)
            if entry.filename == "xl/worksheets/sheet1.xml":
                root = etree.fromstring(data)
                f = root.find(f".//{{{S}}}f")
                f.set("t", "array")
                f.set("ref", "E4")
                data = etree.tostring(root)
            b.writestr(entry, data)
    result = fill(out.getvalue())
    assert result["formulas"][0]["expression"] == "SUM(E2:E3*20)"


@pytest.mark.parametrize("shape", ["duplicate", "orphan", "child"])
def test_every_preserved_formula_node_must_be_validated(shape):
    from app.modules.preparation.infrastructure.buyer_xlsx import S
    from lxml import etree

    raw = template()
    out = BytesIO()
    with ZipFile(BytesIO(raw)) as a, ZipFile(out, "w") as b:
        for entry in a.infolist():
            data = a.read(entry)
            if entry.filename == "xl/worksheets/sheet1.xml":
                root = etree.fromstring(data)
                f = root.find(f".//{{{S}}}f")
                if shape == "duplicate":
                    etree.SubElement(f.getparent(), f"{{{S}}}f").text = 'WEBSERVICE("x")'
                elif shape == "orphan":
                    etree.SubElement(root, f"{{{S}}}f").text = 'WEBSERVICE("x")'
                else:
                    etree.SubElement(f, f"{{{S}}}f").text = 'WEBSERVICE("x")'
                data = etree.tostring(root)
            b.writestr(entry, data)
    with pytest.raises(ValueError, match="FORMULA"):
        inspect(out.getvalue())


def with_passive_metadata(raw, *, bad=False):
    from app.modules.preparation.infrastructure.buyer_xlsx import S

    out = BytesIO()
    meta = f'''<metadata xmlns="{S}" xmlns:xda="http://schemas.microsoft.com/office/spreadsheetml/2017/dynamicarray">
<metadataTypes count="1">
<metadataType name="XLDAPR" minSupportedVersion="120000"
 copy="1" pasteAll="1" pasteValues="1" merge="1" splitFirst="1"
 rowColShift="1" clearFormats="1" clearComments="1" assign="1" coerce="1" cellMeta="1"/>
</metadataTypes>
<futureMetadata name="XLDAPR" count="1">
<bk>
<extLst>
<ext uri="{{bdbb8cdc-fa1e-496e-a857-3c3f30c029c3}}">
<xda:dynamicArrayProperties fDynamic="1" fCollapsed="0"/>
</ext>
</extLst>
</bk>
</futureMetadata>
<cellMetadata count="1">
<bk>
<rc t="1" v="0"/>
</bk>
</cellMetadata>
</metadata>'''
    if bad:
        meta = meta.replace('name="XLDAPR"', 'name="UNRECOGNIZED"')
    with ZipFile(BytesIO(raw)) as a, ZipFile(out, "w") as b:
        for entry in a.infolist():
            b.writestr(entry, a.read(entry))
        b.writestr("xl/metadata.xml", meta)
        b.writestr("xl/calcChain.xml", f'<calcChain xmlns="{S}"><c r="E4" i="1"/></calcChain>')
    return out.getvalue()


def test_known_passive_array_metadata_and_local_calculation_chain_are_preserved():
    raw = with_passive_metadata(template())
    result = fill(raw)
    with ZipFile(BytesIO(raw)) as a, ZipFile(BytesIO(result["content"])) as b:
        assert a.read("xl/metadata.xml") == b.read("xl/metadata.xml")
        assert a.read("xl/calcChain.xml") == b.read("xl/calcChain.xml")
    from app.modules.preparation.infrastructure.buyer_xlsx import inspect_template

    with pytest.raises(ValueError):
        inspect_template(raw)


def test_unrecognized_metadata_is_not_generically_enabled():
    with pytest.raises(ValueError, match="METADATA"):
        inspect(with_passive_metadata(template(), bad=True))


def test_array_output_outside_sum_is_not_assumed_scalar():
    with pytest.raises(ValueError, match="FORMULA"):
        inspect(template("E2:E3*20"))
