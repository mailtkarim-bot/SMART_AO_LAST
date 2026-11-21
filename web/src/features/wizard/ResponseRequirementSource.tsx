import type {ApiClient} from "../../infrastructure/api";
import type {CaseDceReading} from "../../shared/types";
import {useOwnedState} from "../../shared/useOwnedState";

export function ResponseRequirementSource({api, scopeKey, caseId, dceVersionId, requirement}: {
  api: Pick<ApiClient, "getCaseDceRequirementSource">;
  scopeKey: string;
  caseId: string;
  dceVersionId: string;
  requirement: CaseDceReading["requirements"][number];
}) {
  const anchor = requirement.source_anchor;
  const owner = JSON.stringify([scopeKey, caseId, dceVersionId, requirement.requirement_id, anchor]);
  const [state, setState, owns] = useOwnedState(owner, {busy: false, text: "", unknown: false});
  async function read() {
    if (state.busy) return;
    setState({busy: true, text: "", unknown: false});
    try {
      const reading = await api.getCaseDceRequirementSource(caseId, requirement.requirement_id);
      if (!owns()) return;
      if (reading.case_id !== caseId || reading.dce_version_id !== dceVersionId || reading.requirement_id !== requirement.requirement_id
        || !anchor || anchor.dce_version_id !== dceVersionId) throw Error("SOURCE_CONTEXT_UNKNOWN");
      const text = reading.source_excerpt;
      const fields = ["source_anchor_id", "dce_version_id", "dce_document_id", "extraction_id", "source_sha256", "fragment_sha256", "fragment_ordinal", "extractor_id", "extractor_version"] as const;
      if (typeof text !== "string" || !text.trim() || text.length > 12000 || reading.source_excerpt_state !== "EXACT_SOURCE"
        || !reading.source_anchor || fields.some(key => reading.source_anchor?.[key] !== anchor[key])) throw Error("SOURCE_TEXT_UNKNOWN");
      setState({busy: false, text, unknown: false});
    } catch {setState({busy: false, text: "", unknown: true});}
  }
  return <div>
    <p>{requirement.document_family} · {requirement.source_locator_label}</p>
    <button className="secondary-button" type="button" disabled={state.busy} onClick={() => void read()}>{state.busy ? "Relecture…" : "Relire le texte acheteur"}</button>
    {state.text && <><blockquote>{state.text}</blockquote><p>Texte source relu. Couverture : UNKNOWN ; aucune réponse ni validation déduite.</p></>}
    {state.unknown && <p role="status">Texte acheteur non vérifié : UNKNOWN. Relisez la source DCE avant de choisir une preuve ou de rédiger.</p>}
  </div>;
}
