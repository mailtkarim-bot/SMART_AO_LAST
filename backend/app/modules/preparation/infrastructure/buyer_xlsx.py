"""Bounded, non-active XLSX buyer frames; only explicitly selected empty cells change."""

from __future__ import annotations

import io
import posixpath
import re
import stat
import zipfile
from hashlib import sha256
from pathlib import PurePosixPath

from lxml import etree

from app.modules.preparation.infrastructure.buyer_docx import (
    UNKNOWN,
    DocxFill,
    DocxRegion,
    FilledDocx,
    _xml,
)

S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CELL = re.compile(r"([A-Z]{1,3})([1-9][0-9]{0,6})\Z")
MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


_SUPPORTED_PART = re.compile(
    r"(?:\[Content_Types\]\.xml|_rels/\.rels|docProps/(?:app|core)\.xml|"
    r"xl/(?:workbook|styles|sharedStrings)\.xml|xl/_rels/workbook\.xml\.rels|"
    r"xl/theme/[A-Za-z0-9_.-]+\.xml|xl/worksheets/[A-Za-z0-9_.-]+\.xml|"
    r"xl/worksheets/_rels/[A-Za-z0-9_.-]+\.rels|xl/drawings/[A-Za-z0-9_.-]+\.xml|"
    r"xl/drawings/_rels/[A-Za-z0-9_.-]+\.rels|xl/media/[A-Za-z0-9_.-]+\.(?:png|jpe?g|gif|bmp|emf|wmf)|"
    r"xl/printerSettings/[A-Za-z0-9_.-]+\.bin)\Z"
)


def _validate_sheet(sheet):
    seen = set()
    row_ids = set()
    if sheet.tag != f"{{{S}}}worksheet":
        raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
    data = sheet.findall(f"{{{S}}}sheetData")
    cells = sheet.findall(f"{{{S}}}sheetData/{{{S}}}row/{{{S}}}c")
    if len(data) != 1 or len(cells) != len(sheet.findall(f".//{{{S}}}c")):
        raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
    for row in sheet.findall(f"{{{S}}}sheetData/{{{S}}}row"):
        row_number = row.get("r", "")
        if (
            not row_number.isdigit()
            or not 1 <= int(row_number) <= 1048576
            or int(row_number) in row_ids
        ):
            raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
        row_ids.add(int(row_number))
        for cell in row.findall(f"{{{S}}}c"):
            coordinate = cell.get("r", "")
            if coordinate in seen or _position(coordinate)[1] != int(row_number):
                raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
            seen.add(coordinate)
            if len(seen) > 10000:
                raise ValueError("XLSX_CELL_LIMIT")
    merges: list[tuple[tuple[int, int], tuple[int, int]]] = []
    for merge in sheet.findall(f"{{{S}}}mergeCells/{{{S}}}mergeCell"):
        ends = merge.get("ref", "").split(":")
        if len(ends) != 2:
            raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
        a, b = map(_position, ends)
        if (
            a[0] > b[0]
            or a[1] > b[1]
            or any(
                a[0] <= d[0] and c[0] <= b[0] and a[1] <= d[1] and c[1] <= b[1] for c, d in merges
            )
        ):
            raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
        merges.append((a, b))
        if len(merges) > 256:
            raise ValueError("XLSX_MERGE_LIMIT")


def _package(content, *, allow_local_formulas=False):
    if len(content) > 5 * 1024 * 1024:
        raise ValueError("XLSX_SIZE_LIMIT")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            entries = archive.infolist()
            if len(entries) > 200 or sum(x.file_size for x in entries) > 20 * 1024 * 1024:
                raise ValueError("XLSX_PACKAGE_LIMIT")
            parts: dict[str, bytes] = {}
            for entry in entries:
                if entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
                    raise ValueError("XLSX_COMPRESSION_REVIEW_REQUIRED")
                path = PurePosixPath(entry.filename)
                name = entry.filename.lower()
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or entry.filename in parts
                    or "\\" in entry.filename
                    or name in {n.lower() for n in parts}
                    or stat.S_ISLNK(entry.external_attr >> 16)
                    or entry.flag_bits & 1
                ):
                    raise ValueError("XLSX_PACKAGE_REVIEW_REQUIRED")
                if any(
                    x in name
                    for x in [
                        "vbaproject",
                        "activex/",
                        "embeddings/",
                        "externallinks/",
                        "connections.xml",
                        "querytables/",
                        "customxml/",
                        "_xmlsignatures/",
                    ]
                ):
                    raise ValueError("XLSX_ACTIVE_CONTENT_REVIEW_REQUIRED")
                if not _SUPPORTED_PART.fullmatch(entry.filename) and not (
                    allow_local_formulas
                    and entry.filename in {"xl/metadata.xml", "xl/calcChain.xml"}
                ):
                    raise ValueError("XLSX_UNSUPPORTED_PART_REVIEW_REQUIRED")
                raw = archive.read(entry)
                parts[entry.filename] = raw
                if name.endswith((".xml", ".rels")):
                    node = _xml(raw)
                    if name.endswith(".rels"):
                        base = str(PurePosixPath(entry.filename).parent.parent)
                        for relation in node:
                            target = relation.get("Target", "").strip()
                            resolved = posixpath.normpath(
                                target.lstrip("/")
                                if target.startswith("/")
                                else posixpath.join(base, target)
                            )
                            if (
                                relation.get("TargetMode", "internal").strip().lower() != "internal"
                                or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I)
                                or target.startswith("//")
                                or "\\" in target
                                or "%" in target
                                or resolved == ".."
                                or resolved.startswith("../")
                            ):
                                raise ValueError("XLSX_EXTERNAL_RELATIONSHIP_REVIEW_REQUIRED")
                    if name.startswith("xl/worksheets/") and node.xpath(
                        ("" if allow_local_formulas else ".//s:f | ")
                        + ".//s:formula | .//s:formula1 | .//s:formula2 | "
                        './/s:row[@hidden="1" or @hidden="true"] | '
                        './/s:col[@hidden="1" or @hidden="true"]',
                        namespaces={"s": S},
                    ):
                        raise ValueError("XLSX_ACTIVE_CONTENT_REVIEW_REQUIRED")
            types = _xml(parts["[Content_Types].xml"])
            if any(
                any(
                    token in node.get("ContentType", "").lower()
                    for token in ("vba", "macro", "activex", "oleobject")
                )
                for node in types
            ):
                raise ValueError("XLSX_ACTIVE_CONTENT_REVIEW_REQUIRED")
            main = [node for node in types if node.get("PartName") == "/xl/workbook.xml"]
            if (
                len(main) != 1
                or main[0].get("ContentType")
                != "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"
            ):
                raise ValueError("XLSX_CONTENT_TYPE_REQUIRED")
            workbook = _xml(parts["xl/workbook.xml"])
            if workbook.tag != f"{{{S}}}workbook" or len(workbook.findall(f"{{{S}}}sheets")) != 1:
                raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
            for defined in workbook.findall(f"{{{S}}}definedNames/{{{S}}}definedName"):
                if defined.get("name") not in {
                    "_xlnm.Print_Area",
                    "_xlnm.Print_Titles",
                    "_xlnm._FilterDatabase",
                } or any(c in (defined.text or "") for c in "[]()"):
                    raise ValueError("XLSX_DEFINED_NAME_REVIEW_REQUIRED")
            rels = _xml(parts["xl/_rels/workbook.xml.rels"])
            targets = {}
            relationship_tag = (
                "{http://schemas.openxmlformats.org/package/2006/relationships}Relationship"
            )
            for relation in rels:
                if relation.tag != relationship_tag:
                    continue
                identity = relation.get("Id")
                if not identity or identity in targets:
                    raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
                targets[identity] = (relation.get("Target", ""), relation.get("Type"))
            sheets: dict[str, tuple[str, etree._Element]] = {}
            for sheet in workbook.findall(f"{{{S}}}sheets/{{{S}}}sheet"):
                if sheet.get("state", "visible") != "visible":
                    raise ValueError("XLSX_HIDDEN_SHEET_REVIEW_REQUIRED")
                target, relationship_type = targets[sheet.get(f"{{{R}}}id")]
                if relationship_type != R + "/worksheet":
                    raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
                target = posixpath.normpath(
                    target.lstrip("/") if target.startswith("/") else "xl/" + target
                )
                if not target.startswith("xl/worksheets/") or target not in parts:
                    raise ValueError("XLSX_PART_REQUIRED")
                name = sheet.get("name", "")
                if (
                    not name
                    or len(name) > 31
                    or name.casefold() in {n.casefold() for n in sheets}
                    or target in {part for part, _ in sheets.values()}
                ):
                    raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
                parsed = _xml(parts[target])
                _validate_sheet(parsed)
                sheets[name] = (target, parsed)
            if not sheets or len(sheets) > 20:
                raise ValueError("XLSX_SHEET_LIMIT")
            if {n for n in parts if n.startswith("xl/worksheets/") and n.endswith(".xml")} != {
                part for part, _ in sheets.values()
            }:
                raise ValueError("XLSX_SHEET_REVIEW_REQUIRED")
            shared = []
            if "xl/sharedStrings.xml" in parts:
                shared = ["".join(n.itertext()) for n in _xml(parts["xl/sharedStrings.xml"])]
            try:
                used = {
                    int(value.text)
                    for _, sheet in sheets.values()
                    for value in sheet.xpath(
                        './s:sheetData/s:row/s:c[@t="s"]/s:v', namespaces={"s": S}
                    )
                }
            except (TypeError, ValueError) as error:
                raise ValueError("XLSX_STRING_REQUIRED") from error

            if any(value.strip() and index not in used for index, value in enumerate(shared)):
                raise ValueError("XLSX_UNUSED_TEXT_REVIEW_REQUIRED")
            return entries, parts, sheets, shared
    except (
        zipfile.BadZipFile,
        KeyError,
        TypeError,
        RuntimeError,
        NotImplementedError,
        etree.XMLSyntaxError,
    ) as error:
        raise ValueError("XLSX_PACKAGE_REVIEW_REQUIRED") from error


def _text(cell, shared):
    if cell.get("t") == "inlineStr":
        return "".join(cell.xpath("./s:is//s:t/text()", namespaces={"s": S}))
    value = cell.find(f"{{{S}}}v")
    if value is None:
        return ""
    if cell.get("t") == "s":
        try:
            return shared[int(value.text)]
        except (IndexError, TypeError, ValueError) as error:
            raise ValueError("XLSX_STRING_REQUIRED") from error
    return value.text or ""


def _position(value):
    match = CELL.fullmatch(value)
    if not match:
        raise ValueError("XLSX_CELL_REQUIRED")
    column = 0
    for char in match[1]:
        column = column * 26 + ord(char) - 64
    row = int(match[2])
    if column > 16384 or row > 1048576:
        raise ValueError("XLSX_CELL_REQUIRED")
    return column, row


def _regions(sheets, shared):
    result = []
    for name, (_, sheet) in sheets.items():
        merged = []
        for node in sheet.findall(f"{{{S}}}mergeCells/{{{S}}}mergeCell"):
            a, b = node.get("ref", "").split(":")
            merged.append((_position(a), _position(b)))
        for cell in sheet.findall(f"{{{S}}}sheetData/{{{S}}}row/{{{S}}}c"):
            coordinate = cell.get("r", "")
            position = _position(coordinate)
            if any(
                a[0] <= position[0] <= b[0] and a[1] <= position[1] <= b[1] and position != a
                for a, b in merged
            ):
                continue
            if _text(cell, shared).strip():
                continue
            digest = sha256(etree.tostring(cell, method="c14n")).hexdigest()
            result.append(DocxRegion(f"{name}!{coordinate}", digest, ""))
            if len(result) > 10000:
                raise ValueError("XLSX_REGION_LIMIT")
    if len(result) > 10000:
        raise ValueError("XLSX_REGION_LIMIT")
    return tuple(result)


def inspect_template(content):
    _, _, sheets, shared = _package(content)
    return _regions(sheets, shared)


def xlsx_text(content):
    _, _, sheets, shared = _package(content)
    values = []
    for name, (_, sheet) in sheets.items():
        for cell in sheet.findall(f"{{{S}}}sheetData/{{{S}}}row/{{{S}}}c"):
            text = _text(cell, shared)
            if text:
                values.append(f"{name}!{cell.get('r')}: {text}")
    if sum(len(value) for value in values) > 100000:
        raise ValueError("XLSX_TEXT_LIMIT")
    return "\n".join(values)


def fill_template(content: bytes, fills: tuple[DocxFill, ...]):
    from lxml import etree

    entries, parts, sheets, shared = _package(content)
    available = {r.locator: r for r in _regions(sheets, shared)}
    if not 1 <= len(fills) <= 64 or len({x.locator for x in fills}) != len(fills):
        raise ValueError("XLSX_REGION_SELECTION_REQUIRED")
    result = []
    for fill in fills:
        region = available.get(fill.locator)
        if region is None or region.xml_sha256 != fill.expected_xml_sha256:
            raise ValueError("XLSX_REGION_UNKNOWN")
        name, _, coordinate = fill.locator.rpartition("!")
        part, sheet = sheets[name]
        cell = sheet.find(f'{{{S}}}sheetData/{{{S}}}row/{{{S}}}c[@r="{coordinate}"]')
        assert cell is not None
        text = fill.text if fill.text is not None else UNKNOWN
        if len(text) > 16000:
            raise ValueError("XLSX_TEXT_REVIEW_REQUIRED")
        for child in list(cell):
            cell.remove(child)
        cell.set("t", "inlineStr")
        inline = etree.SubElement(cell, f"{{{S}}}is")
        node = etree.SubElement(inline, f"{{{S}}}t")
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        node.text = text
        parts[part] = etree.tostring(sheet, encoding="UTF-8", xml_declaration=True, standalone=True)
        result.append(
            DocxRegion(
                fill.locator,
                region.xml_sha256,
                text,
                "UNKNOWN" if fill.text is None or text.startswith(UNKNOWN) else "FILLED",
            )
        )
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for entry in entries:
            archive.writestr(entry, parts[entry.filename])
    by_locator = {region.locator: region for region in result}
    return FilledDocx(
        output.getvalue(),
        tuple(
            by_locator.get(
                region.locator, DocxRegion(region.locator, region.xml_sha256, "", "UNKNOWN")
            )
            for region in available.values()
        ),
    )
