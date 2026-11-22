import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { EnterpriseCapability, EnterpriseCompany } from "../../shared/types";
import { EnterpriseLibraryPanel } from "./EnterpriseLibraryPanel";

const company: EnterpriseCompany = {
  company_id: "company-1",
  aggregate_revision: 4,
  legal_name: "Bâtir Durable SAS",
  trade_name: "Bâtir Durable",
  siren: "123456789",
  siret: "12345678900010",
  vat_number: "FR12123456789",
  address_line1: "1 rue des Travaux",
  postal_code: "75001",
  city: "Paris",
  country_code: "FR",
  documents: [
    {
      document_id: "document-1",
      document_kind: "KBIS",
      document_label: "Kbis 2026",
      issued_at: "2026-01-01T00:00:00Z",
      expires_at: "2027-01-01T00:00:00Z",
      verification_status: "VALIDATED",
      verification_revision: 2,
    },
  ],
};

const capability: EnterpriseCapability = {
  capability_id: "capability-1",
  company_id: "company-1",
  aggregate_revision: 3,
  capability_kind: "QUALIFICATION",
  name: "Qualification travaux publics",
  summary: "Travaux de réhabilitation",
  state: "ACTIVE",
  versions: [],
};

function renderPanel(
  overrides: Partial<React.ComponentProps<typeof EnterpriseLibraryPanel>> = {},
) {
  const props: React.ComponentProps<typeof EnterpriseLibraryPanel> = {
    enterpriseCompany: null,
    enterpriseCapabilities: [],
    enterpriseCapabilityForm: { capability_kind: "QUALIFICATION", name: "", summary: "" },
    enterpriseCapabilityVersionForm: {
      capability_id: "",
      expected_revision: "0",
      title: "",
      description: "",
      valid_from: "",
      valid_until: "",
      usage_scope: "",
      proof_document_ids: [],
    },
    enterpriseCompanyForm: {
      legal_name: "",
      trade_name: "",
      siren: "",
      siret: "",
      vat_number: "",
      address_line1: "",
      postal_code: "",
      city: "",
      country_code: "FR",
    },
    enterpriseDocumentForm: { document_kind: "KBIS", document_label: "", expires_at: "" },
    enterpriseFile: null,
    enterpriseUploading: false,
    enterpriseVerificationDocumentId: "",
    enterpriseVerificationOutcome: "VALIDATED",
    enterpriseVerificationReason: "DOCUMENT_ACCEPTED",
    setEnterpriseCapabilityForm: vi.fn(),
    setEnterpriseCapabilityVersionForm: vi.fn(),
    setEnterpriseCompanyForm: vi.fn(),
    setEnterpriseDocumentForm: vi.fn(),
    setEnterpriseFile: vi.fn(),
    setEnterpriseVerificationDocumentId: vi.fn(),
    setEnterpriseVerificationOutcome: vi.fn(),
    setEnterpriseVerificationReason: vi.fn(),
    formatDate: () => "1 janvier 2026",
    onCreateCompany: vi.fn(),
    onCreateCapability: vi.fn(),
    onAddCapabilityVersion: vi.fn(),
    onUploadDocument: vi.fn(),
    onVerifyDocument: vi.fn(),
    ...overrides,
  };
  return render(<EnterpriseLibraryPanel {...props} />);
}

describe("EnterpriseLibraryPanel", () => {
  it("classifies a non-financial candidature piece without disguising it as a method note", () => {
    const setEnterpriseDocumentForm = vi.fn();
    renderPanel({enterpriseCompany: company, setEnterpriseDocumentForm});
    const kind = screen.getByLabelText("Type de pièce");
    expect(screen.getByRole("option", {name: "Pièce de candidature non financière"})).toHaveValue("CANDIDATURE");
    fireEvent.change(kind, {target: {value: "CANDIDATURE"}});
    expect(setEnterpriseDocumentForm).toHaveBeenCalledWith(expect.objectContaining({document_kind: "CANDIDATURE"}));
  });

  it("only advertises supported enterprise upload formats", () => {
    renderPanel({enterpriseCompany: company});
    expect(screen.getByLabelText("Fichier")).toHaveAttribute("accept", ".pdf,.docx,.xlsx");
  });

  it("keeps an unknown candidature date visible without forcing a fabricated expiry", () => {
    renderPanel({enterpriseCompany: company, enterpriseDocumentForm: {document_kind: "CANDIDATURE", document_label: "DC1 synthétique", expires_at: ""}});
    expect(screen.getByLabelText("Échéance documentaire connue (facultatif)")).not.toBeRequired();
    expect(screen.getByText(/Sans date, l’échéance documentaire reste UNKNOWN/)).toBeInTheDocument();
  });

  it("renders the patron-only company creation state", () => {
    const onCreateCompany = vi.fn();
    renderPanel({ onCreateCompany });

    expect(screen.getByRole("heading", { name: "Créer la fiche entreprise" })).toBeInTheDocument();
    expect(screen.getByText("PATRON")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Créer la fiche entreprise/ }));
    expect(onCreateCompany).toHaveBeenCalledTimes(1);
  });

  it("renders validated documents and capabilities without financial fields", () => {
    renderPanel({ enterpriseCompany: company, enterpriseCapabilities: [capability] });

    expect(screen.getByText("Bâtir Durable SAS")).toBeInTheDocument();
    expect(screen.getByText("KBIS · Kbis 2026")).toBeInTheDocument();
    expect(screen.getAllByText("VALIDATED")).toHaveLength(2);
    expect(screen.getByText("QUALIFICATION · Qualification travaux publics")).toBeInTheDocument();
    expect(screen.getByText(/Le binaire est envoyé uniquement vers la quarantaine privée/)).toBeInTheDocument();
    expect(screen.queryByText(/marge|prix de vente|coût direct/i)).not.toBeInTheDocument();
  });

  it("delegates human verification and keeps upload disabled until a file exists", () => {
    const onVerifyDocument = vi.fn();
    renderPanel({
      enterpriseCompany: company,
      enterpriseVerificationDocumentId: "document-1",
      onVerifyDocument,
    });

    fireEvent.click(screen.getByRole("button", { name: /Enregistrer la décision/ }));
    expect(onVerifyDocument).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("button", { name: /Téléverser et enregistrer/ })).toBeDisabled();
    expect(screen.getByText(/vérification humaine reste une action séparée/)).toBeInTheDocument();
  });
});


it("rend l'échéance inconnue et expirée visibles sans remplacer la vérification humaine", () => {
  renderPanel({ enterpriseCompany: { ...company, documents: [
    { ...company.documents[0], document_id: "unknown-proof", expires_at: null },
    { ...company.documents[0], document_id: "expired-proof", expires_at: "2020-01-01T00:00:00Z" },
  ] } });
  expect(screen.getByText(/Validité déclarée : UNKNOWN/)).toBeVisible();
  expect(screen.getByText(/Échéance déclarée dépassée : EXPIRED/)).toBeVisible();
  expect(screen.getAllByText("VALIDATED", { selector: "span" })).toHaveLength(2);
  expect(screen.getByText(/ne vaut pas validité officielle/)).toBeVisible();
});

it("requires an explicit proof choice and clears that choice when changing capability",()=>{
 const setForm=vi.fn();
 renderPanel({enterpriseCompany:company,enterpriseCapabilities:[capability],setEnterpriseCapabilityVersionForm:setForm});
 const proof=screen.getByRole("checkbox",{name:/Kbis 2026/});
 expect(proof).not.toBeChecked();
 fireEvent.click(proof);
 const update=setForm.mock.calls.at(-1)![0];
 expect(update({proof_document_ids:[]})).toEqual(expect.objectContaining({proof_document_ids:["document-1"]}));
 fireEvent.change(screen.getByLabelText("Capacité à versionner"),{target:{value:"capability-1"}});
 expect(setForm).toHaveBeenLastCalledWith(expect.objectContaining({capability_id:"capability-1",proof_document_ids:[]}));
});

it("offers a method note as its own document family",()=>{
 renderPanel({enterpriseCompany:company});
 expect(screen.getByRole("option",{name:"Note de méthode"})).toBeInTheDocument();
});

it("lets the user remove a previously selected proof after it expires",()=>{
 const setForm=vi.fn();
 const form={capability_id:"capability-1",expected_revision:"3",title:"Version",description:"",valid_from:"",valid_until:"",usage_scope:"",proof_document_ids:["document-1"]};
 renderPanel({enterpriseCompany:{...company,documents:[{...company.documents[0],verification_status:"EXPIRED"}]},enterpriseCapabilities:[capability],enterpriseCapabilityVersionForm:form,setEnterpriseCapabilityVersionForm:setForm});
 const checkbox=screen.getByRole("checkbox",{name:/Kbis 2026/});
 expect(checkbox).toBeChecked();expect(checkbox).not.toBeDisabled();
 fireEvent.click(checkbox);
 expect(setForm.mock.calls.at(-1)![0](form).proof_document_ids).toEqual([]);
});
