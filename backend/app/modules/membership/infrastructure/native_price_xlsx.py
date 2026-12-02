"""Numeric price bindings in an unchanged buyer frame; local formulas are never run."""

from __future__ import annotations

import ast
import io
import re
import zipfile
from decimal import Decimal, InvalidOperation
from hashlib import sha256

from lxml import etree

from app.modules.preparation.infrastructure.buyer_docx import _xml
from app.modules.preparation.infrastructure.buyer_xlsx import (
    S,
    _package,
    _position,
    _regions,
    _text,
)

REF = r"\$?[A-Z]{1,3}\$?[1-9][0-9]{0,6}"
RANGE = re.compile(rf"({REF}):({REF})")
TOKEN = re.compile(rf"(?:{REF}|SUM|[0-9]+(?:\.[0-9]+)?|[+*/(),:\s-])+\Z")


def _formula(expression):
    expression = expression.upper()
    if not expression or len(expression) > 2048 or not TOKEN.fullmatch(expression):
        raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
    ranges = [
        (_position(a.replace("$", "")), _position(b.replace("$", "")))
        for a, b in RANGE.findall(expression)
    ]
    if any(
        a[0] > b[0] or a[1] > b[1] or (b[0] - a[0] + 1) * (b[1] - a[1] + 1) > 10000
        for a, b in ranges
    ):
        raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
    refs = [_position(r.replace("$", "")) for r in re.findall(REF, expression)]
    safe = re.sub(REF, "0", RANGE.sub("RANGE", expression))
    try:
        tree = ast.parse(safe, mode="eval")
    except (ValueError, SyntaxError, RecursionError) as error:
        raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED") from error
    nodes = list(ast.walk(tree))
    if len(nodes) > 512:
        raise ValueError("NATIVE_PRICE_FORMULA_LIMIT")
    functions = {id(n.func) for n in nodes if isinstance(n, ast.Call)}
    scalar_ranges = {
        id(child)
        for n in nodes
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "SUM"
        for arg in n.args
        for child in ast.walk(arg)
    }
    for node in nodes:
        if not isinstance(
            node,
            (
                ast.Expression,
                ast.BinOp,
                ast.UnaryOp,
                ast.Add,
                ast.Sub,
                ast.Mult,
                ast.Div,
                ast.UAdd,
                ast.USub,
                ast.Constant,
                ast.Call,
                ast.Name,
                ast.Load,
            ),
        ):
            raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
        if isinstance(node, ast.Call) and (
            not isinstance(node.func, ast.Name) or node.func.id != "SUM" or node.keywords
        ):
            raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
        if isinstance(node, ast.Name) and not (
            (node.id == "SUM" and id(node) in functions)
            or (node.id == "RANGE" and id(node) in scalar_ranges)
        ):
            raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
    return refs, ranges


def _passive_metadata(parts, sheets, formulas):
    error = "NATIVE_PRICE_METADATA_REVIEW_REQUIRED"
    count = 0
    if "xl/metadata.xml" in parts:
        root = _xml(parts["xl/metadata.xml"])
        dap = "{http://schemas.microsoft.com/office/spreadsheetml/2017/dynamicarray}dynamicArrayProperties"
        tags = {
            f"{{{S}}}metadata": set(),
            f"{{{S}}}metadataTypes": {"count"},
            f"{{{S}}}metadataType": {
                "name",
                "minSupportedVersion",
                "copy",
                "pasteAll",
                "pasteValues",
                "merge",
                "splitFirst",
                "rowColShift",
                "clearFormats",
                "clearComments",
                "assign",
                "coerce",
                "cellMeta",
            },
            f"{{{S}}}futureMetadata": {"name", "count"},
            f"{{{S}}}bk": set(),
            f"{{{S}}}extLst": set(),
            f"{{{S}}}ext": {"uri"},
            dap: {"fDynamic", "fCollapsed"},
            f"{{{S}}}cellMetadata": {"count"},
            f"{{{S}}}rc": {"t", "v"},
        }
        nodes = list(root.iter())
        if (
            len(nodes) > 1000
            or root.tag != f"{{{S}}}metadata"
            or [c.tag for c in root]
            != [f"{{{S}}}metadataTypes", f"{{{S}}}futureMetadata", f"{{{S}}}cellMetadata"]
        ):
            raise ValueError(error)
        for n in nodes:
            if (
                n.tag not in tags
                or set(n.attrib) != tags[n.tag]
                or (n.text or "").strip()
                or (n.tail or "").strip()
            ):
                raise ValueError(error)
        types, future, cells = root
        if (
            types.get("count") != "1"
            or len(types) != 1
            or types[0].tag != f"{{{S}}}metadataType"
            or len(types[0])
            or types[0].get("name") != "XLDAPR"
            or types[0].get("minSupportedVersion") != "120000"
            or any(
                v not in {"0", "1"}
                for k, v in types[0].attrib.items()
                if k not in {"name", "minSupportedVersion"}
            )
        ):
            raise ValueError(error)
        if future.get("name") != "XLDAPR" or future.get("count") != "1":
            raise ValueError(error)
        expected = [f"{{{S}}}bk", f"{{{S}}}extLst", f"{{{S}}}ext", dap]
        node = future
        for tag in expected:
            if len(node) != 1 or node[0].tag != tag:
                raise ValueError(error)
            node = node[0]
        if (
            len(node)
            or any(v not in {"0", "1"} for v in node.attrib.values())
            or future[0][0][0].get("uri", "").lower() != "{bdbb8cdc-fa1e-496e-a857-3c3f30c029c3}"
        ):
            raise ValueError(error)
        if not (
            cells.get("count", "").isdigit()
            and 1 <= int(cells.get("count")) <= 200
            and len(cells) == int(cells.get("count"))
        ):
            raise ValueError(error)
        count = len(cells)
        for bk in cells:
            if (
                bk.tag != f"{{{S}}}bk"
                or len(bk) != 1
                or bk[0].tag != f"{{{S}}}rc"
                or len(bk[0])
                or dict(bk[0].attrib) != {"t": "1", "v": "0"}
            ):
                raise ValueError(error)
    for _, (_, sheet) in sheets.items():
        for cell in sheet.findall(f".//{{{S}}}c"):
            if "vm" in cell.attrib or (
                "cm" in cell.attrib
                and (not cell.get("cm", "").isdigit() or not 1 <= int(cell.get("cm")) <= count)
            ):
                raise ValueError(error)
    if "xl/calcChain.xml" in parts:
        root = _xml(parts["xl/calcChain.xml"])
        workbook = _xml(parts["xl/workbook.xml"])
        ids = {
            n.get("sheetId"): n.get("name") for n in workbook.findall(f"{{{S}}}sheets/{{{S}}}sheet")
        }
        if (
            root.tag != f"{{{S}}}calcChain"
            or root.attrib
            or len(root) > 800
            or any(not i or not i.isdigit() for i in ids)
        ):
            raise ValueError(error)
        current = next(iter(ids))
        known = {f["locator"] for f in formulas}
        for c in root:
            if (
                c.tag != f"{{{S}}}c"
                or len(c)
                or (c.text or "").strip()
                or (c.tail or "").strip()
                or not set(c.attrib) <= {"r", "i", "l", "a", "s", "t"}
                or any(v not in {"0", "1"} for k, v in c.attrib.items() if k not in {"r", "i"})
            ):
                raise ValueError(error)
            current = c.get("i", current)
            if current not in ids or f"{ids[current]}!{c.get('r')}" not in known:
                raise ValueError(error)


def _frame(raw):
    entries, parts, sheets, shared = _package(raw, allow_local_formulas=True)
    formulas = []
    dependencies = []
    formula_cells = set()
    for name, (_, sheet) in sheets.items():
        validated = []
        for cell in sheet.findall(f".//{{{S}}}c"):
            direct = cell.findall(f"{{{S}}}f")
            if not direct:
                continue
            if len(direct) != 1 or len(direct[0]) or (direct[0].tail or "").strip():
                raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
            formula = direct[0]
            validated.append(formula)
            coordinate = cell.get("r")
            loc = f"{name}!{coordinate}"
            formula_cells.add(loc)
            if dict(formula.attrib) not in ({}, {"t": "array", "ref": coordinate}):
                raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
            refs, ranges = _formula(formula.text or "")
            dependencies.append((name, refs, ranges))
            formulas.append(
                {"locator": loc, "expression": formula.text, "state": "PRESERVED_NOT_RECALCULATED"}
            )
            if len(formulas) > 200:
                raise ValueError("NATIVE_PRICE_FORMULA_LIMIT")
        if len(sheet.findall(f".//{{{S}}}f")) != len(validated):
            raise ValueError("NATIVE_PRICE_FORMULA_UNSUPPORTED")
    _passive_metadata(parts, sheets, formulas)
    regions = [
        {"locator": r.locator, "expected_xml_sha256": r.xml_sha256}
        for r in _regions(sheets, shared)
        if r.locator not in formula_cells
    ]
    return entries, parts, sheets, shared, formulas, dependencies, regions


def inspect_native_price(raw):
    _, _, sheets, shared, formulas, dependencies, regions = _frame(raw)
    for r in regions:
        name, _, cell = r["locator"].rpartition("!")
        pos = _position(cell)
        r["writable"] = not any(
            n == name
            and (
                pos in refs
                or any(a[0] <= pos[0] <= b[0] and a[1] <= pos[1] <= b[1] for a, b in ranges)
            )
            for n, refs, ranges in dependencies
        )
    context = [
        {"locator": f"{name}!{cell.get('r')}", "text": _text(cell, shared)[:1000]}
        for name, (_, sheet) in sheets.items()
        for cell in sheet.findall(f".//{{{S}}}c")
        if cell.find(f"{{{S}}}f") is None and _text(cell, shared).strip()
    ]
    return {
        "regions": regions,
        "sheets": list(sheets),
        "context": context[:1000],
        "context_limited": len(context) > 1000,
        "formulas": formulas,
        "coverage": "UNKNOWN",
    }


def _number(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,6})?", value
    ):
        raise ValueError("NATIVE_PRICE_NUMBER_REQUIRED")
    try:
        n = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as error:
        raise ValueError("NATIVE_PRICE_NUMBER_REQUIRED") from error
    if not n.is_finite() or n < 0:
        raise ValueError("NATIVE_PRICE_NUMBER_REQUIRED")
    digits = len(n.normalize().as_tuple().digits)
    if digits > 15 or n > Decimal("999999999999999"):
        raise ValueError("NATIVE_PRICE_PRECISION_REVIEW_REQUIRED")
    return format(n, "f")


def render_native_price(raw, values):
    entries, parts, sheets, shared, formulas, dependencies, regions = _frame(raw)
    if not 1 <= len(values) <= 601 or len({v["locator"] for v in values}) != len(values):
        raise ValueError("NATIVE_PRICE_BINDINGS_REQUIRED")
    available = {r["locator"]: r["expected_xml_sha256"] for r in regions}
    cells = []
    for field in values:
        loc = field["locator"]
        if available.get(loc) != field["expected_xml_sha256"]:
            raise ValueError("NATIVE_PRICE_CELL_CHANGED")
        name, _, coordinate = loc.rpartition("!")
        position = _position(coordinate)
        for sheet_name, refs, ranges in dependencies:
            if sheet_name == name and (
                position in refs
                or any(
                    a[0] <= position[0] <= b[0] and a[1] <= position[1] <= b[1] for a, b in ranges
                )
            ):
                raise ValueError("NATIVE_PRICE_FORMULA_INPUT_NOT_WRITABLE")
        value = None if field["value"] is None else _number(field["value"])
        cells.append({**field, "value": value, "state": "MISSING" if value is None else "FILLED"})
        if value is None:
            continue
        part, sheet = sheets[name]
        cell = sheet.find(f'{{{S}}}sheetData/{{{S}}}row/{{{S}}}c[@r="{coordinate}"]')
        if cell is None or _text(cell, shared).strip():
            raise ValueError("NATIVE_PRICE_CELL_CHANGED")
        for child in list(cell):
            cell.remove(child)
        if "cm" in cell.attrib or "vm" in cell.attrib:
            raise ValueError("NATIVE_PRICE_METADATA_CELL_NOT_WRITABLE")
        cell.set("t", "n")
        etree.SubElement(cell, f"{{{S}}}v").text = value
        parts[part] = etree.tostring(sheet, encoding="UTF-8", xml_declaration=True, standalone=True)
    result = io.BytesIO()
    with zipfile.ZipFile(result, "w") as output:
        for entry in entries:
            output.writestr(entry, parts[entry.filename])
    content = result.getvalue()
    if len(content) > 5 * 1024 * 1024:
        raise ValueError("NATIVE_PRICE_FILE_LIMIT")
    # No formula input was changed: preserve formula nodes and cached values verbatim.
    return {
        "content": content,
        "cells": cells,
        "formulas": formulas,
        "sha256": sha256(content).hexdigest(),
        "coverage": "UNKNOWN",
    }
