"""Append-only transactions for non-releaseable XLSX writing reviews."""

import hashlib
import json
from uuid import uuid5

from app.modules.preparation.application.working_buyer_commands import (
    CreateWorkingBuyerXlsxCommand,
    RecordWorkingBuyerReviewCommand,
    WorkingXlsxField,
)
from app.modules.preparation.infrastructure.buyer_docx_sources import load_buyer_template
from app.modules.preparation.infrastructure.buyer_xlsx import xlsx_text
from app.modules.preparation.infrastructure.models import WorkingBuyerResponseRecord
from app.modules.preparation.infrastructure.working_buyer_sources import (
    canonical,
    digest,
    read_working_bytes,
    render_working_xlsx,
    reread_declared_sources,
    source_context,
    working_rows,
)
from app.platform.events.dispatcher import CommandExecutionError


class WorkingBuyerResponseHandler:
    def __init__(self, review):
        self.review = review

    def execute(self, *, session, command, context):
        create = isinstance(command, CreateWorkingBuyerXlsxCommand)
        record = isinstance(command, RecordWorkingBuyerReviewCommand)
        if context.actor_kind != ("PATRON_ADMIN" if record else "COLLABORATEUR"):
            raise CommandExecutionError("WORKING_BUYER_ROLE_REQUIRED")
        package = self.review._package(
            session=session, context=context, package_id=command.package_id
        )
        if package.aggregate_revision != command.expected_package_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        current = canonical(source_context(session, package))
        rows = [
            r
            for r in working_rows(session, context.tenant_id, package.id)
            if r.draft_id == command.draft_id
        ]
        if create:
            if digest(current) != command.expected_source_context_sha256:
                raise CommandExecutionError("WORKING_BUYER_SOURCES_CHANGED")
            docs = {d["document_id"]: d for d in json.loads(current)["documents"]}
            for field in command.fields:
                source = docs.get(str(field.source_document_id))
                if source is None or source["sha256"] != field.source_sha256:
                    raise CommandExecutionError("WORKING_BUYER_SOURCE_UNKNOWN")
            reread_declared_sources(
                session, package=package, fields=command.fields, reader=self.review
            )
            template = load_buyer_template(
                session,
                tenant_id=context.tenant_id,
                package=package,
                reference=command.template,
                storage=self.review._storage,
                content_format="XLSX",
            )
            raw = render_working_xlsx(template, command.fields)
            text = xlsx_text(raw)
            from app.modules.membership.public.text_safety import contains_forbidden_text

            if contains_forbidden_text(text):
                raise CommandExecutionError("FINANCIAL_DATA_FORBIDDEN")
            version = max((r.version for r in rows), default=0) + 1
            revision, state, note = 1, "DRAFT", None
            authoring = {
                "template": command.template.model_dump(mode="json"),
                "fields": [f.model_dump(mode="json") for f in command.fields],
            }
            sha = hashlib.sha256(raw).hexdigest()
            key = (
                f"working-buyer-responses/{context.tenant_id}/{package.id}/"
                f"{command.draft_id}/{version}.xlsx"
            )
            try:
                written = self.review._storage.write(storage_key=key, content=raw)
            except FileExistsError:
                written = hashlib.sha256(self.review._storage.read(storage_key=key)).hexdigest()
            if written != sha:
                raise CommandExecutionError("WORKING_BUYER_BYTES_UNKNOWN")
        else:
            latest = rows[-1] if rows else None
            if latest is None or (latest.version, latest.revision, latest.content_sha256) != (
                command.version,
                command.expected_revision,
                command.expected_content_sha256,
            ):
                raise CommandExecutionError("WORKING_BUYER_TARGET_UNKNOWN")
            if latest.source_context != current or digest(current) != latest.source_context_sha256:
                raise CommandExecutionError("WORKING_BUYER_SOURCES_CHANGED")
            authoring = latest.authoring_json
            reread_declared_sources(
                session,
                package=package,
                fields=[WorkingXlsxField.model_validate(f) for f in authoring["fields"]],
                reader=self.review,
            )
            template = load_buyer_template(
                session,
                tenant_id=context.tenant_id,
                package=package,
                reference=authoring["template"],
                storage=self.review._storage,
                content_format="XLSX",
            )
            raw, _ = read_working_bytes(self.review._storage, latest)
            if (
                render_working_xlsx(
                    template, [WorkingXlsxField.model_validate(f) for f in authoring["fields"]]
                )
                != raw
            ):
                # ZIP metadata may vary; the package renderer has stable entry metadata.
                raise CommandExecutionError("WORKING_BUYER_BYTES_UNKNOWN")
            if latest.state != ("REVIEW_REQUESTED" if record else "DRAFT"):
                raise CommandExecutionError("WORKING_BUYER_STATE_INVALID")
            version, revision = latest.version, latest.revision + 1
            sha, key = latest.content_sha256, latest.storage_key
            state = "REVIEWED_WITH_NOTES" if record else "REVIEW_REQUESTED"
            note = command.review_note if record else None
        session.add(
            WorkingBuyerResponseRecord(
                id=command.command_id,
                tenant_id=context.tenant_id,
                package_id=package.id,
                draft_id=command.draft_id,
                version=version,
                revision=revision,
                state=state,
                content_sha256=sha,
                storage_key=key,
                source_context=current,
                source_context_sha256=digest(current),
                authoring_json=authoring,
                review_note=note,
                actor_id=context.actor_id,
                membership_id=context.membership_id,
                command_id=command.command_id,
            )
        )
        package.aggregate_revision += 1
        return self.review._outcome(
            aggregate_type="WorkingBuyerResponse",
            aggregate_id=uuid5(package.id, str(command.draft_id)),
            revision=len(rows) + 1,
            event_type="WorkingBuyerResponseRecorded",
            payload={
                "draft_id": str(command.draft_id),
                "package_id": str(package.id),
                "version": version,
                "revision": revision,
                "source_context_sha256": digest(current),
                "state": state,
                "content_sha256": sha,
                "gate_effect": "NONE",
            },
            result_code="WORKING_BUYER_RESPONSE_RECORDED",
        )
