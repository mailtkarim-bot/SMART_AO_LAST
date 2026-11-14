import { useRef, useState } from "react";

import type { ApiError, CreateCaseInput } from "../../shared/types";

type Props = {
  onCreate: (input: CreateCaseInput) => Promise<void>;
  disabled?: boolean;
};

const scopeOptions: Array<{ value: CreateCaseInput["scope_kind"]; label: string }> = [
  { value: "SINGLE_LOT", label: "Lot unique" },
  { value: "MULTI_LOT", label: "Lots multiples" },
  { value: "TRANCHE", label: "Tranche" },
  { value: "VARIANT", label: "Variante" },
  { value: "CUSTOM", label: "Périmètre personnalisé" },
];

// ponytail: keep EXP-01 manual until a reference picker can provide the
// mandatory origin_reference_id for opportunity/import/customer origins.
const originOptions: Array<{ value: NonNullable<CreateCaseInput["origin_kind"]>; label: string }> = [
  { value: "MANUAL", label: "Création manuelle" },
];

const initialForm: CreateCaseInput = {
  title: "",
  object_description: "",
  scope_kind: "SINGLE_LOT",
  lot_numbers: [],
  tranche_reference: "",
  variant_reference: "",
  scope_justification: "",
  origin_kind: "MANUAL",
  origin_rationale: "",
};

export function CreateCasePanel({ onCreate, disabled = false }: Props) {
  const [form, setForm] = useState<CreateCaseInput>(initialForm);
  const [lotText, setLotText] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submissionState, setSubmissionState] = useState<"idle" | "unknown">("idle");
  const [formError, setFormError] = useState<string | null>(null);
  const usesLots = form.scope_kind === "SINGLE_LOT" || form.scope_kind === "MULTI_LOT";
  const usesJustification = form.scope_kind === "MULTI_LOT" || form.scope_kind === "CUSTOM";
  const pendingCommand = useRef<{
    signature: string;
    command_id: string;
    idempotency_key: string;
    correlation_id: string;
  } | null>(null);

  function update<K extends keyof CreateCaseInput>(key: K, value: CreateCaseInput[K]) {
    setSubmissionState("idle");
    setFormError(null);
    setForm((current) => ({ ...current, [key]: value }));
  }

  function changeScope(kind: CreateCaseInput["scope_kind"]) {
    setSubmissionState("idle");
    setFormError(null);
    setLotText("");
    setForm((current) => ({
      ...current, scope_kind: kind, tranche_reference: "", variant_reference: "", scope_justification: "",
    }));
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const lots = lotText
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);
    setSubmissionState("idle");
    if (form.scope_kind === "SINGLE_LOT" && lots.length !== 1) {
      setFormError("Un lot unique exige exactement un lot. Choisissez « Lots multiples » pour un regroupement sourcé.");
      return;
    }
    if (form.scope_kind === "MULTI_LOT" && lots.length < 2) {
      setFormError("Déclarez au moins deux lots pour un regroupement sourcé.");
      return;
    }
    if (!form.origin_rationale?.trim()) {
      setFormError("Renseignez le motif de création manuelle de cette Affaire.");
      return;
    }
    const normalized = {
      ...form,
      title: form.title.trim(),
      object_description: form.object_description.trim(),
      lot_numbers: usesLots ? lots : [],
      tranche_reference: form.scope_kind === "TRANCHE" ? form.tranche_reference?.trim() || undefined : undefined,
      variant_reference: form.scope_kind === "VARIANT" ? form.variant_reference?.trim() || undefined : undefined,
      scope_justification: usesJustification ? form.scope_justification?.trim() || undefined : undefined,
      origin_rationale: form.origin_rationale.trim(),
    };
    const signature = JSON.stringify(normalized);
    if (pendingCommand.current?.signature !== signature) {
      pendingCommand.current = {
        signature,
        command_id: crypto.randomUUID(),
        idempotency_key: crypto.randomUUID(),
        correlation_id: crypto.randomUUID(),
      };
    }
    setSubmitting(true);
    try {
      await onCreate({
        ...normalized,
        command_id: pendingCommand.current.command_id,
        idempotency_key: pendingCommand.current.idempotency_key,
        correlation_id: pendingCommand.current.correlation_id,
      });
      pendingCommand.current = null;
      setSubmissionState("idle");
      setForm(initialForm);
      setLotText("");
    } catch (error) {
      // The parent reports known failures. Keep identifiers for uncertain network outcomes.
      if (!(error instanceof Error && typeof (error as ApiError).status === "number")) {
        setSubmissionState("unknown");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="section-block create-case-section" id="create-case-section">
      <div className="section-heading">
        <div>
          <span className="section-kicker">NOUVELLE AFFAIRE</span>
          <h2>Créer une affaire</h2>
        </div>
        <span className="rule-tag">Commande idempotente</span>
      </div>
      <p className="section-note">
        Le périmètre est enregistré côté serveur avant toute lecture DCE, chiffrage ou décision.
        Aucun identifiant d’affaire n’est saisi manuellement.
      </p>
      <form className="create-case-form" onSubmit={submit}>
        <label>
          <span>Titre de l’affaire</span>
          <input
            required
            maxLength={240}
            value={form.title}
            onChange={(event) => update("title", event.target.value)}
            placeholder="Ex. Réhabilitation énergétique du groupe scolaire"
          />
        </label>
        <label className="form-wide">
          <span>Objet et description</span>
          <textarea
            required
            maxLength={10_000}
            rows={4}
            value={form.object_description}
            onChange={(event) => update("object_description", event.target.value)}
            placeholder="Décrivez le périmètre fonctionnel connu et les limites actuelles."
          />
        </label>
        <label>
          <span>Type de périmètre</span>
          <select
            value={form.scope_kind}
            onChange={(event) => changeScope(event.target.value as CreateCaseInput["scope_kind"])}
          >
            {scopeOptions.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </label>
        <p className="form-wide section-note">Un changement de type demande de renseigner ses nouvelles références ; aucun lot n’est choisi automatiquement.</p>
        {usesLots && <label>
          <span>{form.scope_kind === "SINGLE_LOT" ? "Numéro du lot" : "Numéros de lots"}</span>
          <input
            required
            value={lotText}
            onChange={(event) => {
              setSubmissionState("idle");
              setFormError(null);
              setLotText(event.target.value);
            }}
            placeholder={form.scope_kind === "SINGLE_LOT" ? "01" : "01, 02A, 04"}
          />
          {form.scope_kind === "MULTI_LOT" && <small>Séparez les lots par des virgules.</small>}
        </label>}
        {form.scope_kind === "TRANCHE" && <label>
          <span>Référence tranche</span>
          <input
            required
            maxLength={240}
            value={form.tranche_reference ?? ""}
            onChange={(event) => update("tranche_reference", event.target.value)}
            placeholder="Ex. Tranche ferme"
          />
        </label>}
        {form.scope_kind === "VARIANT" && <label>
          <span>Référence variante</span>
          <input
            required
            maxLength={240}
            value={form.variant_reference ?? ""}
            onChange={(event) => update("variant_reference", event.target.value)}
            placeholder="Ex. Variante V1"
          />
        </label>}
        <label>
          <span>Origine</span>
          <select
            value={form.origin_kind}
            onChange={(event) => update("origin_kind", event.target.value as CreateCaseInput["origin_kind"])}
          >
            {originOptions.map((option) => (
              <option key={option.value} value={option.value}>{option.label}</option>
            ))}
          </select>
        </label>
        <label className="form-wide">
          <span>Motif de création manuelle</span>
          <textarea
            required
            maxLength={2_000}
            rows={3}
            value={form.origin_rationale ?? ""}
            onChange={(event) => update("origin_rationale", event.target.value)}
            placeholder="Pourquoi ouvrez-vous cette Affaire à partir des informations connues ?"
          />
        </label>
        {usesJustification && <label className="form-wide">
          <span>Justification sourcée du périmètre</span>
          <textarea
            required
            maxLength={2_000}
            rows={3}
            value={form.scope_justification ?? ""}
            onChange={(event) => update("scope_justification", event.target.value)}
            placeholder="Référence et motif du regroupement ou du périmètre personnalisé."
          />
        </label>}
        {formError && <p className="form-wide form-status" role="alert">{formError}</p>}
        <div className="form-actions form-wide">
          <button className="primary-button" type="submit" disabled={disabled || submitting}>
            {submitting
              ? "Vérification en cours…"
              : submissionState === "unknown"
                ? "Vérifier et réessayer"
                : "Créer l’affaire"}<span>→</span>
          </button>
        </div>
        {submissionState === "unknown" && (
          <p className="form-wide form-status" role="status">
            Création à vérifier : la réponse du serveur n’a pas été reçue. L’intention sera rejouée avec les mêmes identifiants.
          </p>
        )}
      </form>
    </section>
  );
}
