import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { CreateCaseInput } from "../../shared/types";
import { CreateCasePanel } from "./CreateCasePanel";

describe("CreateCasePanel", () => {
  it("submits the bounded case form and normalizes comma-separated lots", async () => {
    const onCreate = vi.fn<(input: CreateCaseInput) => Promise<void>>().mockResolvedValue();
    render(<CreateCasePanel onCreate={onCreate} />);

    fireEvent.change(screen.getByLabelText("Titre de l’affaire"), {
      target: { value: "  Réhabilitation énergétique  " },
    });
    fireEvent.change(screen.getByLabelText("Objet et description"), {
      target: { value: " Travaux sur le groupe scolaire. " },
    });
    fireEvent.change(screen.getByLabelText("Motif de création manuelle"), {
      target: { value: " Ouverture déclarée pour étude locale. " },
    });
    fireEvent.change(screen.getByLabelText("Type de périmètre"), {
      target: { value: "MULTI_LOT" },
    });
    fireEvent.change(screen.getByPlaceholderText("01, 02A, 04"), {
      target: { value: "01, 02A, , 04" },
    });
    fireEvent.change(screen.getByLabelText("Justification sourcée du périmètre"), {
      target: { value: "Hypothèse initiale" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Créer l’affaire/ }));

    await waitFor(() => expect(onCreate).toHaveBeenCalledOnce());
    expect(onCreate).toHaveBeenCalledWith(expect.objectContaining({
      title: "Réhabilitation énergétique",
      object_description: "Travaux sur le groupe scolaire.",
      scope_kind: "MULTI_LOT",
      lot_numbers: ["01", "02A", "04"],
      tranche_reference: undefined,
      variant_reference: undefined,
      scope_justification: "Hypothèse initiale",
      origin_kind: "MANUAL",
      origin_rationale: "Ouverture déclarée pour étude locale.",
      command_id: expect.any(String),
      idempotency_key: expect.any(String),
      correlation_id: expect.any(String),
    }));
    expect(screen.getByLabelText("Titre de l’affaire")).toHaveValue("");
  });

  it("does not offer mixed scope references for a single lot", () => {
    render(<CreateCasePanel onCreate={vi.fn()} />);
    expect(screen.getByLabelText("Numéro du lot")).toBeRequired();
    expect(screen.queryByLabelText("Référence tranche")).toBeNull();
    expect(screen.queryByLabelText("Référence variante")).toBeNull();
    expect(screen.queryByLabelText("Justification sourcée du périmètre")).toBeNull();
    expect(screen.getByLabelText("Motif de création manuelle")).toBeRequired();
  });

  it("refuses an ambiguous single lot before sending a command", async () => {
    const onCreate = vi.fn<(input: CreateCaseInput) => Promise<void>>();
    render(<CreateCasePanel onCreate={onCreate} />);
    fireEvent.change(screen.getByLabelText("Titre de l’affaire"), { target: { value: "École" } });
    fireEvent.change(screen.getByLabelText("Objet et description"), { target: { value: "Travaux" } });
    fireEvent.change(screen.getByLabelText("Motif de création manuelle"), { target: { value: "Étude déclarée" } });
    fireEvent.change(screen.getByLabelText("Numéro du lot"), { target: { value: "1, 2" } });
    fireEvent.click(screen.getByRole("button", { name: /Créer l’affaire/ }));
    expect(onCreate).not.toHaveBeenCalled();
    expect(await screen.findByRole("alert")).toHaveTextContent(/exactement un lot/);
  });

  it.each([
    ["TRANCHE", "Référence tranche", "T1"],
    ["VARIANT", "Référence variante", "V1"],
    ["CUSTOM", "Justification sourcée du périmètre", "Périmètre sourcé de recette"],
  ])("keeps only the declared references when changing to %s", async (kind, label, value) => {
    const onCreate = vi.fn<(input: CreateCaseInput) => Promise<void>>().mockResolvedValue();
    render(<CreateCasePanel onCreate={onCreate} />);
    fireEvent.change(screen.getByLabelText("Titre de l’affaire"), { target: { value: "École" } });
    fireEvent.change(screen.getByLabelText("Objet et description"), { target: { value: "Travaux" } });
    fireEvent.change(screen.getByLabelText("Motif de création manuelle"), { target: { value: "Étude déclarée" } });
    fireEvent.change(screen.getByLabelText("Numéro du lot"), { target: { value: "1" } });
    fireEvent.change(screen.getByLabelText("Type de périmètre"), { target: { value: kind } });
    expect(screen.queryByLabelText("Numéro du lot")).toBeNull();
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
    fireEvent.click(screen.getByRole("button", { name: /Créer l’affaire/ }));
    await waitFor(() => expect(onCreate).toHaveBeenCalledOnce());
    expect(onCreate.mock.calls[0]?.[0]).toEqual(expect.objectContaining({
      scope_kind: kind, lot_numbers: [], origin_rationale: "Étude déclarée",
    }));
  });

  it("keeps EXP-01 on the only origin the form can complete", () => {
    render(<CreateCasePanel onCreate={vi.fn<(input: CreateCaseInput) => Promise<void>>()} />);

    expect(screen.getByLabelText("Origine")).toHaveValue("MANUAL");
    expect(screen.getByLabelText("Origine").querySelectorAll("option")).toHaveLength(1);
  });

  it("reuses the same command after an uncertain failure", async () => {
    const onCreate = vi.fn<(input: CreateCaseInput) => Promise<void>>()
      .mockRejectedValueOnce(new Error("response lost"))
      .mockResolvedValueOnce();
    render(<CreateCasePanel onCreate={onCreate} />);
    fireEvent.change(screen.getByLabelText("Titre de l’affaire"), { target: { value: "École" } });
    fireEvent.change(screen.getByLabelText("Objet et description"), { target: { value: "Travaux" } });
    fireEvent.change(screen.getByLabelText("Motif de création manuelle"), { target: { value: "Étude déclarée" } });
    fireEvent.change(screen.getByLabelText("Numéro du lot"), { target: { value: "1" } });

    fireEvent.click(screen.getByRole("button", { name: /Créer l’affaire/ }));
    await waitFor(() => expect(onCreate).toHaveBeenCalledTimes(1));
    expect(screen.getByRole("status")).toHaveTextContent("Création à vérifier");
    expect(screen.queryByText(/Affaire créée/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /Vérifier et réessayer/ }));
    await waitFor(() => expect(onCreate).toHaveBeenCalledTimes(2));

    expect(onCreate.mock.calls[1]?.[0].command_id).toBe(onCreate.mock.calls[0]?.[0].command_id);
    expect(onCreate.mock.calls[1]?.[0].idempotency_key).toBe(onCreate.mock.calls[0]?.[0].idempotency_key);
  });

  it("does not call the command boundary when required fields are empty", () => {
    const onCreate = vi.fn<(input: CreateCaseInput) => Promise<void>>();
    render(<CreateCasePanel onCreate={onCreate} />);

    fireEvent.click(screen.getByRole("button", { name: /Créer l’affaire/ }));

    expect(onCreate).not.toHaveBeenCalled();
  });
});
