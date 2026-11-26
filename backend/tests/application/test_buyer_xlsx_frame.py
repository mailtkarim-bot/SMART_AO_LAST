import io
import zipfile
from hashlib import sha256

import pytest
from app.modules.preparation.infrastructure.buyer_docx import DocxFill
from app.modules.preparation.infrastructure.buyer_xlsx import (
    fill_template,
    inspect_template,
    xlsx_text,
)
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font


def template():
    w = Workbook()
    s = w.active
    s.title = "CRT"
    s["A1"] = "Consigne acheteur"
    s["C6"] = 7.5
    s["D6"].font = Font(name="Arial", size=11)
    s.merge_cells("D6:D8")
    raw = io.BytesIO()
    w.save(raw)
    return raw.getvalue()


def test_only_explicit_empty_anchor_is_filled_and_every_other_part_is_unchanged():
    raw = template()
    regions = inspect_template(raw)
    r = next(x for x in regions if x.locator == "CRT!D6")
    result = fill_template(
        raw, (DocxFill(r.locator, r.xml_sha256, "Méthode proposée.\nManques : équipe UNKNOWN."),)
    )
    w = load_workbook(io.BytesIO(result.content))
    assert w["CRT"]["D6"].value.endswith("UNKNOWN.")
    assert w["CRT"]["C6"].value == 7.5 and str(next(iter(w["CRT"].merged_cells.ranges))) == "D6:D8"
    assert "équipe UNKNOWN" in xlsx_text(result.content)
    with zipfile.ZipFile(io.BytesIO(raw)) as a, zipfile.ZipFile(io.BytesIO(result.content)) as b:
        assert a.namelist() == b.namelist()
        assert all(a.read(n) == b.read(n) for n in a.namelist() if n != "xl/worksheets/sheet1.xml")


def test_stale_region_hash_or_nonempty_or_merged_child_is_refused():
    raw = template()
    for locator, digest in [("CRT!D6", "0" * 64), ("CRT!A1", "0" * 64), ("CRT!D7", "0" * 64)]:
        with pytest.raises(ValueError):
            fill_template(raw, (DocxFill(locator, digest, "Texte"),))


def test_formula_or_external_relationship_is_not_silently_preserved():
    w = Workbook()
    w.active["D6"] = "=1+1"
    b = io.BytesIO()
    w.save(b)
    with pytest.raises(ValueError):
        inspect_template(b.getvalue())
    w = Workbook()
    w.active["A1"] = "Lien"
    w.active["A1"].hyperlink = "https://example.invalid"
    b = io.BytesIO()
    w.save(b)
    with pytest.raises(ValueError):
        inspect_template(b.getvalue())


def test_output_and_empty_unknown_are_deterministic():
    raw = template()
    r = next(x for x in inspect_template(raw) if x.locator == "CRT!D6")
    a = fill_template(raw, (DocxFill(r.locator, r.xml_sha256, None),))
    b = fill_template(raw, (DocxFill(r.locator, r.xml_sha256, None),))
    assert sha256(a.content).digest() == sha256(b.content).digest()
    assert "UNKNOWN" in xlsx_text(a.content)


def test_malformed_xml_is_a_controlled_rejection():
    raw = template()
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for item in src.infolist():
            dst.writestr(
                item,
                b"<broken"
                if item.filename == "xl/worksheets/sheet1.xml"
                else src.read(item.filename),
            )
    with pytest.raises(ValueError, match="XLSX_PACKAGE_REVIEW_REQUIRED"):
        inspect_template(out.getvalue())


def test_literal_formula_text_is_not_written_as_an_executable_formula():
    raw = template()
    r = next(x for x in inspect_template(raw) if x.locator == "CRT!D6")
    result = fill_template(raw, (DocxFill(r.locator, r.xml_sha256, "=1+1"),))
    cell = load_workbook(io.BytesIO(result.content))["CRT"]["D6"]
    assert cell.value == "=1+1" and cell.data_type == "s"


def test_duplicate_cell_coordinates_never_expose_an_empty_hash_for_a_nonempty_cell():
    from lxml import etree

    raw = template()
    out = io.BytesIO()
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            body = src.read(entry.filename)
            if entry.filename == "xl/worksheets/sheet1.xml":
                root = etree.fromstring(body)
                row = root.find(f'.//{{{ns}}}row[@r="1"]')
                duplicate = etree.SubElement(row, f"{{{ns}}}c", r="A1")
                duplicate.set("t", "inlineStr")
                etree.SubElement(duplicate, f"{{{ns}}}is")
                body = etree.tostring(root)
            dst.writestr(entry, body)
    with pytest.raises(ValueError, match="XLSX_SHEET_REVIEW_REQUIRED"):
        inspect_template(out.getvalue())


def test_aliased_worksheet_part_is_not_exposed_as_two_independent_regions():
    from lxml import etree

    raw = template()
    out = io.BytesIO()
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            body = src.read(entry.filename)
            if entry.filename == "xl/workbook.xml":
                root = etree.fromstring(body)
                sheets = root.find(f"{{{ns}}}sheets")
                sheet = sheets[0]
                import copy

                other = copy.deepcopy(sheet)
                other.set("name", "Other")
                other.set("sheetId", "2")
                sheets.append(other)
                body = etree.tostring(root)
            dst.writestr(entry, body)
    with pytest.raises(ValueError, match="XLSX_SHEET_REVIEW_REQUIRED"):
        inspect_template(out.getvalue())


def test_cells_outside_the_worksheet_data_are_not_used_as_write_targets():
    from lxml import etree

    raw = template()
    out = io.BytesIO()
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            body = src.read(entry.filename)
            if entry.filename == "xl/worksheets/sheet1.xml":
                root = etree.fromstring(body)
                extension = etree.Element(f"{{{ns}}}extLst")
                cell = etree.SubElement(extension, f"{{{ns}}}c", r="D6", t="inlineStr")
                inline = etree.SubElement(cell, f"{{{ns}}}is")
                etree.SubElement(inline, f"{{{ns}}}t").text = "Contenu acheteur à préserver"
                root.insert(0, extension)
                body = etree.tostring(root)
            dst.writestr(entry, body)
    with pytest.raises(ValueError, match="XLSX_SHEET_REVIEW_REQUIRED"):
        inspect_template(out.getvalue())


def test_unrecognized_opaque_parts_are_not_silently_exported():
    raw = template()
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            dst.writestr(entry, src.read(entry.filename))
        dst.writestr("xl/model/item.data", b"opaque data not reviewed")
    with pytest.raises(ValueError, match="XLSX_UNSUPPORTED_PART_REVIEW_REQUIRED"):
        inspect_template(out.getvalue())


def test_external_target_is_refused_even_if_its_mode_attribute_is_missing():
    from lxml import etree

    workbook = Workbook()
    workbook.active["A1"] = "Lien"
    workbook.active["A1"].hyperlink = "https://example.invalid"
    raw = io.BytesIO()
    workbook.save(raw)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw.getvalue())) as src, zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            body = src.read(entry.filename)
            if entry.filename.endswith(".rels"):
                root = etree.fromstring(body)
                for node in root:
                    node.attrib.pop("TargetMode", None)
                body = etree.tostring(root)
            dst.writestr(entry, body)
    with pytest.raises(ValueError, match="XLSX_EXTERNAL_RELATIONSHIP_REVIEW_REQUIRED"):
        inspect_template(out.getvalue())


def test_duplicate_workbook_content_type_is_not_treated_as_an_unambiguous_frame():
    import copy

    from lxml import etree

    raw = template()
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as src, zipfile.ZipFile(out, "w") as dst:
        for entry in src.infolist():
            body = src.read(entry.filename)
            if entry.filename == "[Content_Types].xml":
                root = etree.fromstring(body)
                main = next(n for n in root if n.get("PartName") == "/xl/workbook.xml")
                root.append(copy.deepcopy(main))
                body = etree.tostring(root)
            dst.writestr(entry, body)
    with pytest.raises(ValueError):
        inspect_template(out.getvalue())
