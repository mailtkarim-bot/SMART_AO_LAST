import { afterEach, describe, expect, it, vi } from "vitest";

import { createApiClient } from "./api";

describe("api client response parsing", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("retries a capability proposal with the same human intent and exact candidate version", async () => {
    const input = {
      command_id: "command-1",
      idempotency_key: "retry-1",
      correlation_id: "correlation-1",
      capability_id: "capability-1",
      capability_version_id: "version-2",
      requirement_id: "requirement-current",
      justification: "Je propose cette version pour répondre à cette exigence.",
    };
    const receipt = { status: "SUCCEEDED", command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "CAPABILITY_PROPOSED_FOR_CASE", aggregate_refs: [], event_ids: ["event-1"], replayed: true };
    const fetchMock = vi.fn()
      .mockRejectedValueOnce(new TypeError("connection lost"))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("http://local.test", "synthetic-token");

    await expect(api.proposeCapability("case/1", input)).rejects.toThrow("connection lost");
    await expect(api.proposeCapability("case/1", input)).resolves.toEqual(receipt);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "http://local.test/api/v1/collaborator/cases/case%2F1/capability-proposals",
      "http://local.test/api/v1/collaborator/cases/case%2F1/capability-proposals",
    ]);
    expect(fetchMock.mock.calls[0]?.[1]?.method).toBe("POST");
    expect(fetchMock.mock.calls[0]?.[1]?.body).toBe(fetchMock.mock.calls[1]?.[1]?.body);
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1]?.body))).toEqual(input);
    expect(String(fetchMock.mock.calls[0]?.[1]?.body)).not.toMatch(/assignment_id|source_locator|proof_document|storage_key/i);
  });

  it.each(["selectPricingScenario", "archivePricingScenario"] as const)("%s keeps the exact version, reason and retry identities", async (method) => {
    const input = { command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1", transition_id: "transition-1", expected_version: 2, reason_code: "HUMAN_REVIEW", tenant_id: "must-not-be-sent", target_state: "must-not-be-sent" };
    const receipt = { status: "SUCCEEDED", command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "PRICING_SCENARIO_TRANSITIONED", scenario_id: "scenario/1", version: 3, event_ids: ["event-1"], replayed: false };
    const fetchMock = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify({ detail: "VERSION_CONFLICT" }), { status: 409 })).mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("http://local.test", "synthetic-token");
    expect(fetchMock).not.toHaveBeenCalled();
    await expect(api[method]("case/1", "scenario/1", input)).rejects.toMatchObject({ status: 409, detail: "VERSION_CONFLICT" });
    expect(fetchMock).toHaveBeenCalledOnce();
    expect(await api[method]("case/1", "scenario/1", input)).toEqual(receipt);
    const suffix = method === "selectPricingScenario" ? "selection" : "archive";
    expect(fetchMock.mock.calls[0][0]).toBe(`http://local.test/api/v1/patron/cases/case%2F1/pricing-scenarios/scenario%2F1/${suffix}`);
    expect(fetchMock.mock.calls[0][1].body).toBe(fetchMock.mock.calls[1][1].body);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ command_id: input.command_id, idempotency_key: input.idempotency_key, correlation_id: input.correlation_id, transition_id: input.transition_id, expected_version: 2, reason_code: "HUMAN_REVIEW" });
  });

  it("maps a non-JSON error response to the generic status message", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response("<html>proxy failure</html>", {
          status: 502,
          headers: { "Content-Type": "text/html" },
        }),
      ),
    );

    await expect(
      createApiClient("https://app.example.test", "token").listAssignedCases(),
    ).rejects.toThrow("La requête a échoué (502).");
  });
});

describe("C08 stable financial transport", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("creates a scenario with exact integer inputs and identical command identities on replay", async () => {
    const input = { command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1", scenario_id: "scenario-1", source_snapshot_id: "source-1", scenario_key: "Prudent local", scenario_type: "PRUDENT" as const, sales_adjustment_bps: -100, cost_adjustment_bps: 200, penalty_reserve_minor: 0, retention_reserve_minor: 100, guarantee_reserve_minor: 300, floor_margin_rate_bps: 0, target_margin_rate_bps: 1000, assumptions: { note: "Hypothèses synthétiques", sales_adjustment_bps: -100, cost_adjustment_bps: 200 } };
    const receipt = { status: "SUCCEEDED", command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "PRICING_SCENARIO_CREATED", scenario_id: input.scenario_id, version: 1, event_ids: ["event-1"], replayed: false };
    const fetchMock = vi.fn().mockImplementation(async () => new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token");
    expect(await api.createPricingScenario("case/1", input)).toEqual(receipt);
    await api.createPricingScenario("case/1", input);
    expect(fetchMock.mock.calls[0][0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/pricing-scenarios");
    expect(fetchMock.mock.calls[0][1].body).toBe(fetchMock.mock.calls[1][1].body);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual(input);
  });

  it.each([403, 404, 409])("preserves a publication refusal or conflict (%s) without returning success", async (status) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: "SYNTHETIC_REFUSAL" }), { status })));
    await expect(createApiClient("https://app.example.test", "token").publishFinancialReport("case-1", "report-1", {
      command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1", expected_revision: 2,
    })).rejects.toMatchObject({ status, detail: "SYNTHETIC_REFUSAL" });
  });

  it("does not fabricate a publication receipt or retry after a transport failure", async () => {
    const fetchMock = vi.fn().mockRejectedValue(new TypeError("Synthetic network failure"));
    vi.stubGlobal("fetch", fetchMock);
    await expect(createApiClient("https://app.example.test", "token").publishFinancialReport("case-1", "report-1", {
      command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1", expected_revision: 2,
    })).rejects.toThrow("Synthetic network failure");
    expect(fetchMock).toHaveBeenCalledOnce();
  });

  it("requests only the explicit private sales preview on an encoded exact source", async () => {
    const input = {expected_revision: 2, items: [{source_line_id: "line-1", lot_reference: "1", buyer_label: "Prestation", amount_is_ht: false, unit_price_ht_minor: null}]};
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({state: "PRIVATE_PREVIEW"}), {status: 200}));
    vi.stubGlobal("fetch", fetchMock);
    await createApiClient("https://app.example.test", "token").previewBuyerPrice("case/1", "report/1", input);
    expect(fetchMock).toHaveBeenCalledOnce();
    expect(fetchMock.mock.calls[0][0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/financial-reports/report%2F1/buyer-price-preview");
    expect(fetchMock.mock.calls[0][1].method).toBe("POST");
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual(input);
  });

  it("publishes with stable identities and reads the exact published source without qualifying UNKNOWN", async () => {
    const identity = { command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1", expected_revision: 0 };
    const receipt = { status: "SUCCEEDED", command_id: identity.command_id, idempotency_key: identity.idempotency_key, result_code: "FINANCIAL_REPORT_PUBLISHED", aggregate_refs: [{ aggregate_type: "FinancialReportSnapshot", aggregate_id: "report/1", aggregate_revision: 1 }], event_ids: ["event-1"], replayed: false };
    const source = { report_id: "report/1", case_id: "case/1", status: "PUBLISHED", aggregate_revision: 1, currency_code: "EUR", calculated_at: "2026-10-07T10:00:00Z", ruleset_version: 1, summary: {}, lines: [], margin_calculation: { state: "UNKNOWN", basis: "DECLARED_BASE_CATEGORIES", missing_categories: ["SALES"], basis_line_ids: [], total_cost_minor: null, gross_margin_minor: null, gross_margin_rate_bps: null, unknown_reason: "MISSING_BASE_CATEGORY", rate_unknown_reason: null } };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ...receipt, replayed: true }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(source), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token");
    expect(await api.publishFinancialReport("case/1", "report/1", identity)).toEqual(receipt);
    expect((await api.publishFinancialReport("case/1", "report/1", identity)).replayed).toBe(true);
    expect(await api.getPublishedFinancialReport("case/1", "report/1")).toEqual(source);
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/patron/cases/case%2F1/financial-reports/report%2F1/publications",
      "https://app.example.test/api/v1/patron/cases/case%2F1/financial-reports/report%2F1/publications",
      "https://app.example.test/api/v1/patron/cases/case%2F1/financial-reports/report%2F1",
    ]);
    expect(fetchMock.mock.calls[0][1].body).toBe(fetchMock.mock.calls[1][1].body);
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual(identity);
  });

  it("reads the immutable line comparison projection for the selected case", async () => {
    const projection = { case_id: "case-1", comparisons: [] };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(projection), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const result = await createApiClient("https://app.example.test", "token").listPartnerOfferLineComparisons("case/1");

    expect(result).toEqual(projection);
    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/cases/case%2F1/partner-offer-line-comparisons",
    );
  });

  it("records a line comparison with the caller's stable intent and exact source references", async () => {
    const receipt = { status: "SUCCEEDED", result_code: "PARTNER_OFFER_LINE_COMPARISON_RECORDED", aggregate_refs: [], event_ids: ["event-1"], replayed: false };
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "token");
    const input = {
      command_id: "command-1",
      idempotency_key: "retry-1",
      correlation_id: "correlation-1",
      record_id: "record-1",
      comparison_id: "comparison-1",
      scope_review_id: "review-1",
      expected_revision: 0,
      groups: [{
        group_id: "group-1",
        disposition: "NEEDS_CLARIFICATION" as const,
        rationale: "Les désignations ne suffisent pas à conclure.",
        members: [{
          receipt_event_id: "receipt-a",
          line_locator_state: "UNKNOWN" as const,
          line_locator: null,
          item_reference_state: "UNKNOWN" as const,
          item_reference: null,
          designation_state: "DECLARED" as const,
          designation: "Réseau enterré",
          unit_state: "UNKNOWN" as const,
          unit: null,
          quantity_state: "UNKNOWN" as const,
          quantity: null,
        }, {
          receipt_event_id: "receipt-b",
          line_locator_state: "UNKNOWN" as const,
          line_locator: null,
          item_reference_state: "UNKNOWN" as const,
          item_reference: null,
          designation_state: "UNKNOWN" as const,
          designation: null,
          unit_state: "UNKNOWN" as const,
          unit: null,
          quantity_state: "UNKNOWN" as const,
          quantity: null,
        }],
      }],
    };

    await client.recordPartnerOfferLineComparison("case/1", input);

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/cases/case%2F1/partner-offer-line-comparisons",
    );
    expect((fetchMock.mock.calls[0]?.[1] as RequestInit).method).toBe("POST");
    expect(JSON.parse(String((fetchMock.mock.calls[0]?.[1] as RequestInit).body))).toEqual(input);
    expect(input).not.toHaveProperty("tenant_id");
    expect(input).not.toHaveProperty("actor_id");
  });

  it("keeps supplied command identities byte-identical on retry", async () => {
    const fetchMock = vi.fn().mockImplementation(async () => new Response(JSON.stringify({ status: "SUCCEEDED" }), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token-test");
    const identity = { command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID() };
    await api.createDraft("case/a", identity);
    await api.createDraft("case/a", identity);
    const input = { ...identity, category: "DIRECT_COST" as const, label: "Zéro déclaré", quantity_decimal: "1", unit: "forfait", amount_minor: 0, expected_revision: 2 };
    await api.addLine("case/a", "report/1", input);
    await api.addLine("case/a", "report/1", input);
    expect(fetchMock.mock.calls[0][1].body).toBe(fetchMock.mock.calls[1][1].body);
    expect(fetchMock.mock.calls[2][1].body).toBe(fetchMock.mock.calls[3][1].body);
    expect(JSON.parse(fetchMock.mock.calls[2][1].body)).toMatchObject(identity);
    expect(fetchMock.mock.calls[2][0]).toBe("https://app.example.test/api/v1/patron/cases/case%2Fa/financial-reports/report%2F1/lines");
  });
});

describe("C12 result and handover transport", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("uses the Patron read and append-only result/order/P6/P7 contracts with stable identifiers", async () => {
    const receipt = {
      status: "SUCCEEDED", result_code: "RECORDED", aggregate_refs: [], event_ids: [], replayed: false,
    };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ case_id: "case-1", lot_references: ["01"], results: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const outcome = { command_id: "c1", idempotency_key: "i1", correlation_id: "r1", outcome_id: "o1", case_id: "case-1", lot_reference: "01", outcome: "WON" as const, source_locator: "notice://01", reservations: [], unknown_reason: null };
    const order = { command_id: "c2", idempotency_key: "i2", correlation_id: "r2", order_id: "or1", outcome_id: "o1", case_id: "case-1", decision: "ACCEPTED" as const, rationale: "Commande contrôlée" };
    const p6 = { command_id: "c3", idempotency_key: "i3", correlation_id: "r3", p6_control_id: "p6-1", order_id: "or1", case_id: "case-1", decision: "APPROVED" as const, reservations: [], rationale: "Clarifications revues" };
    const p7 = { command_id: "c4", idempotency_key: "i4", correlation_id: "r4", p7_result_id: "p7-1", p6_control_id: "p6-1", case_id: "case-1", result: "UNKNOWN" as const, source_locator: null, reason: "Retour en attente", reservations: [] };

    await client.listCaseExecutionResults("case-1");
    await client.recordCaseOutcome(outcome);
    await client.recordCaseOrder(order);
    await client.recordCaseP6Control("or/1", p6);
    await client.recordCaseP7Result("p6/1", p7);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/patron/cases/case-1/execution-results",
      "https://app.example.test/api/v1/patron/case-outcomes",
      "https://app.example.test/api/v1/patron/case-orders",
      "https://app.example.test/api/v1/patron/case-orders/or%2F1/p6",
      "https://app.example.test/api/v1/patron/case-p6/p6%2F1/p7",
    ]);
    for (const [index, expected] of [[1, outcome], [2, order], [3, p6], [4, p7]] as const) {
      const request = fetchMock.mock.calls[index]?.[1] as RequestInit;
      expect(JSON.parse(String(request.body))).toEqual(expected);
    }
  });
});

describe("C13 teaching applicability transport", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("reads target-scoped sources/history and posts only a source reference plus human decision", async () => {
    const receipt = { status: "SUCCEEDED", result_code: "CASE_TEACHING_APPLICABILITY_RECORDED", aggregate_refs: [], event_ids: [], replayed: false };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ case_id: "target-1", sources: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ case_id: "target-1", applicabilities: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const command = {
      command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1",
      applicability_id: "act-1", target_case_id: "target-1", source_case_id: "source-1",
      source_interview_id: "interview-1", source_rex_id: "rex-1", decision: "REVIEW_REQUIRED" as const,
      rationale: "À comparer au lot de l’Affaire cible", target_source_locator: "dce://target/lot-01",
    };

    await client.listCaseTeachingSources("target-1");
    await client.listCaseTeachingApplicabilities("target-1");
    await client.recordCaseTeachingApplicability(command);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/patron/cases/target-1/teaching-sources",
      "https://app.example.test/api/v1/patron/cases/target-1/teaching-applicabilities",
      "https://app.example.test/api/v1/patron/cases/target-1/teaching-applicabilities",
    ]);
    const body = JSON.parse(String((fetchMock.mock.calls[2]?.[1] as RequestInit).body));
    expect(body).toEqual(command);
    expect(body).not.toHaveProperty("source_snapshot");
  });
});

describe("C09 case partner transport", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("keeps request, receipt and engagement as distinct append commands", async () => {
    const receipt = { status: "SUCCEEDED", result_code: "RECORDED", aggregate_refs: [], event_ids: [], replayed: false };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ case_id: "case-1", events: [], can_request: true, can_receive: true, can_declare_engagement: false }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const request = { command_id: "c1", idempotency_key: "i1", correlation_id: "r1", event_id: "request-1", partner_id: "partner-1", case_id: "case-1", expected_revision: 0, partner_kind: "SUPPLIER" as const, partner_label: "Fournisseur", source_locator: "mail://request/1", rationale: "Consultation déclarée" };
    const received = { command_id: "c2", idempotency_key: "i2", correlation_id: "r2", event_id: "receipt-1", partner_id: "partner-1", case_id: "case-1", expected_revision: 1, request_event_id: "request-1", partner_kind: "SUPPLIER" as const, partner_label: "Fournisseur", source_locator: "mail://offer/1", rationale: "Offre reçue", valid_until: null, exclusions_state: "UNKNOWN" as const, exclusions: [], mandate_state: "NOT_APPLICABLE" as const, mandate_source_locator: null };
    const engagement = { command_id: "c3", idempotency_key: "i3", correlation_id: "r3", event_id: "engagement-1", partner_id: "partner-1", case_id: "case-1", expected_revision: 2, receipt_event_id: "receipt-1", source_locator: "agreement://signed/1", rationale: "Déclaration Patron" };

    await client.listCasePartnerEvents("case-1");
    await client.recordCasePartnerRequest(request);
    await client.recordCasePartnerReceipt(received);
    await client.declareCasePartnerEngagement(engagement);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/cases/case-1/partners",
      "https://app.example.test/api/v1/cases/case-1/partners/requests",
      "https://app.example.test/api/v1/cases/case-1/partners/receipts",
      "https://app.example.test/api/v1/cases/case-1/partners/engagements",
    ]);
    expect(JSON.parse(String((fetchMock.mock.calls[1]?.[1] as RequestInit).body))).toEqual(request);
    expect(JSON.parse(String((fetchMock.mock.calls[2]?.[1] as RequestInit).body))).toEqual(received);
    expect(JSON.parse(String((fetchMock.mock.calls[3]?.[1] as RequestInit).body))).toEqual(engagement);
  });
});

describe("C08 private partner offer price transport", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("lists prices in C08 and declares a value against the exact received C09 event", async () => {
    const list = {
      case_id: "case-1",
      offers: [{
        receipt_event_id: "receipt-1",
        partner_id: "partner-1",
        partner_kind: "SUPPLIER",
        partner_label: "Fournisseur A",
        partner_revision: 2,
        source_locator: "offre://v2.pdf",
        source_rationale: "Devis fournisseur du lot 7",
        valid_until: null,
        validity_current: "UNKNOWN",
        exclusions_state: "UNKNOWN",
        exclusions: [],
        mandate_state: "NOT_APPLICABLE",
        is_latest_receipt: true,
        price_state: "UNKNOWN",
        declarations: [],
      }],
    };
    const receipt = {
      status: "SUCCEEDED",
      result_code: "PARTNER_OFFER_PRICE_DECLARED",
      aggregate_refs: [],
      event_ids: ["declaration-1"],
      replayed: false,
    };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify(list), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const input = {
      command_id: "command-1",
      idempotency_key: "key-1",
      correlation_id: "correlation-1",
      declaration_id: "declaration-1",
      expected_revision: 0,
      amount_as_declared: "1234,50",
      currency_code: "MAD",
    };

    await client.listPartnerOfferPrices("case-1");
    await client.declarePartnerOfferPrice("case-1", "receipt-1", input);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/patron/cases/case-1/partner-offer-prices",
      "https://app.example.test/api/v1/patron/cases/case-1/partner-offer-prices/receipt-1/declarations",
    ]);
    expect(JSON.parse(String((fetchMock.mock.calls[1]?.[1] as RequestInit).body))).toEqual(input);
  });

  it("reads and records a scope review without sending offer amounts", async () => {
    const receipt = {
      status: "SUCCEEDED",
      result_code: "PARTNER_SCOPE_REVIEW_RECORDED",
      aggregate_refs: [],
      event_ids: ["review-1"],
      replayed: false,
    };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ case_id: "case-1", reviews: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify(receipt), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const input = {
      command_id: "command-1",
      idempotency_key: "key-1",
      correlation_id: "correlation-1",
      review_id: "review-1",
      comparison_id: "comparison-1",
      expected_revision: 0,
      decision: "NEEDS_CLARIFICATION" as const,
      rationale: "Le périmètre reste à confirmer.",
      offers: [
        { receipt_event_id: "receipt-1", inclusion_state: "UNKNOWN" as const, included_scope_note: null, exclusions_review_state: "UNKNOWN" as const, transport_state: "UNKNOWN" as const, transport_note: null },
        { receipt_event_id: "receipt-2", inclusion_state: "DECLARED" as const, included_scope_note: "Lot 7", exclusions_review_state: "REVIEWED" as const, transport_state: "INCLUDED" as const, transport_note: "Transport au site." },
      ],
    };

    await client.listPartnerOfferScopeReviews("case-1");
    await client.recordPartnerOfferScopeReview("case-1", input);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/patron/cases/case-1/partner-offer-scope-reviews",
      "https://app.example.test/api/v1/patron/cases/case-1/partner-offer-scope-reviews",
    ]);
    expect(JSON.parse(String((fetchMock.mock.calls[1]?.[1] as RequestInit).body))).toEqual(input);
    expect(JSON.stringify(input)).not.toContain("amount_as_declared");
  });
});


describe("BOAMP transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("lists observations and posts a closed qualification command", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ observations: [] }), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            qualification_id: "qualification-1",
            event_id: "event-1",
            replayed: false,
          }),
          { status: 200 },
        ),
      );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.listBoampObservations()).resolves.toEqual({ observations: [] });
    await expect(
      client.qualifyBoampObservation("obs/1", {
        decision: "QUALIFIED",
        reason_code: "RELEVANT_PUBLIC_SIGNAL",
      }),
    ).resolves.toMatchObject({ replayed: false });

    expect(fetchMock).toHaveBeenNthCalledWith(
      1,
      "https://app.example.test/api/v1/patron/boamp-opportunities",
      expect.objectContaining({ credentials: "include" }),
    );
    const request = fetchMock.mock.calls[1]?.[1] as RequestInit;
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/boamp-opportunities/obs%2F1/qualification",
    );
    const body = JSON.parse(String(request.body)) as Record<string, unknown>;
    expect(body).toMatchObject({
      decision: "QUALIFIED",
      reason_code: "RELEVANT_PUBLIC_SIGNAL",
    });
    expect(body.command_id).toEqual(expect.any(String));
    expect(body.idempotency_key).toEqual(expect.any(String));
  });

  it("posts a conversion command with caller-supplied idempotency identifiers", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({
        status: "SUCCEEDED",
        command_id: "command-1",
        idempotency_key: "idempotency-1",
        result_code: "CASE_CREATED",
        case_id: "case-1",
        version: 1,
        event_ids: ["event-1"],
        replayed: false,
      }), { status: 201 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.createCaseFromBoampObservation("obs/1", {
      command_id: "command-1",
      idempotency_key: "idempotency-1",
      correlation_id: "correlation-1",
    })).resolves.toMatchObject({ case_id: "case-1", replayed: false });

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/boamp-opportunities/obs%2F1/case",
    );
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(JSON.parse(String(request.body))).toEqual({
      command_id: "command-1",
      idempotency_key: "idempotency-1",
      correlation_id: "correlation-1",
    });
  });

  it("reads DCE metadata and searches knowledge with encoded query parameters", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ case_id: "case-1", availability: "AVAILABLE" }), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ case_id: "case-1", query: "délai", results: [] }), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            case_id: "case-1",
            work_label: "Affaire test",
            coverage: "PARTIAL",
            items: [],
            economic_coverage: null,
          }),
          { status: 200 },
        ),
      );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.getCaseDceReading("case/1")).resolves.toMatchObject({ availability: "AVAILABLE" });
    await expect(client.searchCaseKnowledge("case/1", "délai d’exécution", 5)).resolves.toMatchObject({ results: [] });
    await expect(client.getCaseResolution("case/1")).resolves.toMatchObject({
      coverage: "PARTIAL",
      economic_coverage: null,
    });

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/cases/case%2F1/dce-reading",
    );
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      "https://app.example.test/api/v1/cases/case%2F1/knowledge/search?q=d%C3%A9lai+d%E2%80%99ex%C3%A9cution&top_k=5",
    );
    expect(fetchMock.mock.calls[2]?.[0]).toBe(
      "https://app.example.test/api/v1/cases/case%2F1/resolution",
    );
  });
});

describe("Decision lifecycle transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("posts create, freeze and resolve commands with encoded paths", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "DECISION_DRAFT_CREATED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "DECISION_CONTEXT_FROZEN" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "DECISION_CONDITION_RESOLVED" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "DECISION_FINALIZED" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ risk_id: "risk/1", treatment: "OPEN", revision: 1 }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "DECISION_RISK_TREATMENT_TRANSITIONED", treatment: "MITIGATED" }), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await client.createDecision("case/1", {});
    await client.freezeDecisionContext("case/1", "decision/1", {
      context_id: "context-1",
      expected_revision: 0,
      rationale: "Contexte contrôlé",
      references: [{ aggregate_type: "CASE", aggregate_id: "case-1", aggregate_revision: 1, reference_role: "CASE" }],
    });
    await client.resolveDecisionCondition("case/1", "decision/1", "condition/1", {
      expected_revision: 2,
      target_status: "SATISFIED",
      evidence_reference: "proof-1",
    });
    await client.finalizeDecision("case/1", "decision/1", {
      expected_revision: 3,
      displayed_fingerprint: "a".repeat(64),
      outcome: "GO",
      justification: "Décision patronale motivée",
    });
    await client.getDecisionRisk("case/1", "risk/1");
    await client.transitionDecisionRiskTreatment("case/1", "risk/1", {
      expected_revision: 1,
      to_treatment: "MITIGATED",
      evidence_excerpt: "CCAP page 8",
      evidence_locator: { page: 8 },
      evidence_start_byte_offset: 100,
      evidence_end_byte_offset: 120,
      rationale: "Mesure de réduction validée",
    });

    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/decisions");
    expect(fetchMock.mock.calls[1]?.[0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/decisions/decision%2F1/context");
    expect(fetchMock.mock.calls[2]?.[0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/decisions/decision%2F1/conditions/condition%2F1/resolve");
    expect(fetchMock.mock.calls[3]?.[0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/decisions/decision%2F1/go-no-go");
    expect(fetchMock.mock.calls[4]?.[0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/risks/risk%2F1");
    expect(fetchMock.mock.calls[5]?.[0]).toBe("https://app.example.test/api/v1/patron/cases/case%2F1/risks/risk%2F1/treatment");
    const finalizeBody = JSON.parse(String((fetchMock.mock.calls[3]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(finalizeBody).toMatchObject({
      displayed_fingerprint: "a".repeat(64),
      outcome: "GO",
      conditions: [],
      command_id: expect.any(String),
      idempotency_key: expect.any(String),
    });
    const createBody = JSON.parse(String((fetchMock.mock.calls[0]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(createBody).toMatchObject({ command_id: expect.any(String), idempotency_key: expect.any(String) });
    const transitionBody = JSON.parse(String((fetchMock.mock.calls[5]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(transitionBody).toMatchObject({
      risk_id: "risk/1",
      expected_revision: 1,
      to_treatment: "MITIGATED",
      evidence_locator: { page: 8 },
      command_id: expect.any(String),
      idempotency_key: expect.any(String),
    });
  });
});


describe("Preparation review transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("reads reviews and sends revision-checked patron decisions", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ package_id: "package-1", reviews: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ package_id: "package-1", drafts: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ package_id: "package-1", deliveries: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "PREPARATION_REVIEW_REQUESTED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "PREPARATION_REVIEW_DECIDED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "PREPARATION_CORRECTION_ADDED" }), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await client.listPreparationReviews("package/1");
    await client.listPreparationResponseDrafts("package/1");
    await client.listPreparationTransmissions("package/1");
    await client.requestPreparationReview("package/1", {
      expected_package_revision: 3,
      target_document_id: "document-1",
      target_version: 2,
    });
    await client.decidePreparationReview("package/1", {
      expected_review_revision: 1,
      review_id: "review/1",
      target_document_id: "document-1",
      decision_code: "ACCEPTED",
      decision_note: "Validé.",
    });
    await client.addPreparationCorrection("package/1", {
      review_id: "review/1",
      target_document_id: "document-1",
      correction_code: "WORDING_UNCLEAR",
      instruction: "Préciser la source.",
    });

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/preparation/package%2F1/reviews",
      "https://app.example.test/api/v1/preparation/package%2F1/response-drafts",
      "https://app.example.test/api/v1/preparation/package%2F1/transmissions",
      "https://app.example.test/api/v1/preparation/package%2F1/reviews",
      "https://app.example.test/api/v1/preparation/package%2F1/reviews/review%2F1/decision",
      "https://app.example.test/api/v1/preparation/package%2F1/reviews/review%2F1/corrections",
    ]);
    const decisionBody = JSON.parse(String((fetchMock.mock.calls[4]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(decisionBody).toMatchObject({ expected_review_revision: 1, decision_code: "ACCEPTED", command_id: expect.any(String) });
  });
});

describe("MFA TOTP transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = "smart_ao_csrf=; Max-Age=0; path=/";
  });

  it("sends CSRF-protected enrollment, confirmation, step-up and disable requests", async () => {
    document.cookie = "smart_ao_csrf=csrf-1; path=/";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ factor_id: "factor-1", otpauth_uri: "otpauth://totp/x", recovery_codes: ["r1"], expires_at: "2026-08-27T00:00:00Z" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ access_token: "token-2", token_type: "Bearer", expires_in: 900, used_recovery_code: false }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ access_token: "token-3", token_type: "Bearer", expires_in: 900, used_recovery_code: false }), { status: 200 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await client.beginTotpEnrollment();
    await client.confirmTotpEnrollment("factor-1", "123456");
    await client.stepUpTotp("654321");
    await client.disableTotp("111111");

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/auth/mfa/totp/enroll",
      "https://app.example.test/api/v1/auth/mfa/totp/confirm",
      "https://app.example.test/api/v1/auth/mfa/totp/step-up",
      "https://app.example.test/api/v1/auth/mfa/totp/disable",
    ]);
    for (const [, init] of fetchMock.mock.calls) {
      expect(((init as RequestInit).headers as Headers).get("X-CSRF-Token")).toBe("csrf-1");
    }
  });
});

describe("Preparation snapshot transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("reuses caller-owned command IDs for snapshot and transmission retries", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "PREPARATION_SNAPSHOT_CREATED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "PREPARATION_TRANSMITTED_TO_PATRON" }), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    await client.createPreparationSnapshot("package/1", {
      snapshot_id: "snapshot-1",
      expected_package_revision: 4,
      command_id: "snapshot-command",
      idempotency_key: "snapshot-key",
      correlation_id: "snapshot-correlation",
    });
    await client.transmitPreparationSnapshot("package/1", {
      snapshot_id: "snapshot-1",
      transmission_id: "transmission-1",
      expected_package_revision: 5,
      command_id: "transmission-command",
      idempotency_key: "transmission-key",
      correlation_id: "transmission-correlation",
    });

    const snapshotBody = JSON.parse(String((fetchMock.mock.calls[0]?.[1] as RequestInit).body)) as Record<string, unknown>;
    const transmissionBody = JSON.parse(String((fetchMock.mock.calls[1]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(snapshotBody).toMatchObject({
      command_id: "snapshot-command",
      idempotency_key: "snapshot-key",
      correlation_id: "snapshot-correlation",
      snapshot_id: "snapshot-1",
      expected_package_revision: 4,
    });
    expect(transmissionBody).toMatchObject({
      command_id: "transmission-command",
      idempotency_key: "transmission-key",
      correlation_id: "transmission-correlation",
      snapshot_id: "snapshot-1",
      transmission_id: "transmission-1",
      expected_package_revision: 5,
    });
  });
});

describe("Collaborator task workflow transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("reads and mutates information requests and blockers with encoded ids", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ task_id: "task-1", state: "OPEN", aggregate_revision: 2, information_requests: [], blockers: [] }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "INFORMATION_REQUEST_CREATED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "INFORMATION_REQUEST_ANSWERED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "TASK_BLOCKED" }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ result_code: "TASK_UNBLOCKED" }), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await client.getCollaboratorTaskWorkflow("task/1");
    await client.createInformationRequest("task/1", {
      expected_task_revision: 2,
      request_kind: "CLARIFICATION",
      subject: "Objet",
      question: "Question",
      requested_object: "Pièce",
      reason: "Motif",
      priority: "HIGH",
    });
    await client.recordInformationResponse("request/1", {
      expected_revision: 1,
      response_text: "Réponse",
      outcome: "ANSWERED",
    });
    await client.declareTaskBlocker("task/1", {
      expected_revision: 2,
      blocker_kind: "MISSING_INFORMATION",
      description: "Il manque une preuve",
      resolution_owner: "COLLABORATEUR",
    });
    await client.resolveTaskBlocker("task/1", "blocker/1", {
      expected_revision: 3,
      resolution_note: "Preuve ajoutée",
    });

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/collaborator/tasks/task%2F1/workflow",
      "https://app.example.test/api/v1/collaborator/tasks/task%2F1/information-requests",
      "https://app.example.test/api/v1/collaborator/information-requests/request%2F1/responses",
      "https://app.example.test/api/v1/collaborator/tasks/task%2F1/blockers",
      "https://app.example.test/api/v1/collaborator/tasks/task%2F1/blockers/blocker%2F1/resolve",
    ]);
    const createBody = JSON.parse(String((fetchMock.mock.calls[1]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(createBody).toMatchObject({ expected_task_revision: 2, command_id: expect.any(String), idempotency_key: expect.any(String) });
  });
});

describe("Preparation generated document transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("reads preview and download content with encoded package/document ids", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response("# Document contrôlé", { status: 200, headers: { "Content-Type": "text/markdown" } }))
      .mockResolvedValueOnce(new Response("# Document contrôlé", { status: 200, headers: { "Content-Type": "text/markdown" } }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.getGeneratedDocumentContent("package/1", "document/1").then((blob) => blob.text())).resolves.toBe("# Document contrôlé");
    await expect(client.getGeneratedDocumentContent("package/1", "document/1", true).then((blob) => blob.text())).resolves.toBe("# Document contrôlé");

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/collaborator/preparation/package%2F1/documents/document%2F1/content",
    );
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      "https://app.example.test/api/v1/collaborator/preparation/package%2F1/documents/document%2F1/content?download=true",
    );
    expect((fetchMock.mock.calls[0]?.[1] as RequestInit).credentials).toBe("include");
    expect(((fetchMock.mock.calls[0]?.[1] as RequestInit).headers as Headers).get("Accept")).toBe("text/markdown");
  });

  it("creates a response draft with generated command and draft identifiers", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ result_code: "TECHNICAL_RESPONSE_DRAFT_CREATED" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await client.createTechnicalResponseDraft("package/1", {
      expected_package_revision: 3,
      source_document_id: "document-1",
      section_codes: ["METHOD"],
      source_refs: ["requirement-1"],
    });

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/preparation/package%2F1/response-drafts",
    );
    const body = JSON.parse(String((fetchMock.mock.calls[0]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(body).toMatchObject({
      expected_package_revision: 3,
      source_document_id: "document-1",
      section_codes: ["METHOD"],
      source_refs: ["requirement-1"],
    });
    expect(body.command_id).toEqual(expect.any(String));
    expect(body.idempotency_key).toEqual(expect.any(String));
    expect(body.draft_id).toEqual(expect.any(String));
  });
});

describe("Decision risk requirement transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("lists paginated links and searches pricing reconciliation candidates", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ items: [], next_cursor: "cursor-1" }), { status: 200 }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ link_id: "link-1", search: "protection", items: [] }), { status: 200 }),
      );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.listDecisionRiskRequirementLinks("case/1", 20, "cursor/1")).resolves.toMatchObject({
      next_cursor: "cursor-1",
    });
    await expect(
      client.reconcileDecisionPricing("case/1", "link/1", "protection collective", 10),
    ).resolves.toMatchObject({ link_id: "link-1" });

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/cases/case%2F1/risk-requirement-links?limit=20&cursor=cursor%2F1",
    );
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/cases/case%2F1/risk-requirement-links/link%2F1/pricing-reconciliation?search=protection+collective&limit=10",
    );
  });
});


describe("browser authentication transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    document.cookie = "smart_ao_csrf=; Max-Age=0; path=/";
  });

  it("logs in with credentials and includes cookies without persisting the access token", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ access_token: "access-1", token_type: "Bearer", expires_in: 900 }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "");
    await expect(
      client.login({ email: "patron@example.test", password: "x", tenant_id: "tenant-1" }),
    ).resolves.toMatchObject({ access_token: "access-1" });

    expect(fetchMock).toHaveBeenCalledWith(
      "https://app.example.test/api/v1/auth/login",
      expect.objectContaining({ method: "POST", credentials: "include" }),
    );
    expect(window.localStorage.getItem("smart-ao-token")).toBeNull();
  });

  it("refreshes once on a protected GET returning 401 and retries with the new token", async () => {
    document.cookie = "smart_ao_csrf=csrf-1; path=/";
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "UNAUTHENTICATED" }), { status: 401 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ access_token: "access-2", token_type: "Bearer", expires_in: 900 }), {
          status: 200,
        }),
      )
      .mockResolvedValueOnce(new Response(JSON.stringify([]), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "access-1");
    await expect(client.listAssignedCases()).resolves.toEqual([]);

    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "https://app.example.test/api/v1/auth/refresh",
      expect.objectContaining({ method: "POST", credentials: "include", headers: expect.anything() }),
    );
    expect(fetchMock).toHaveBeenNthCalledWith(
      3,
      "https://app.example.test/api/v1/cases/assigned",
      expect.objectContaining({ headers: expect.anything(), credentials: "include" }),
    );
  });

  it.each(["csrf-2", null])("rereads the CSRF cookie after refresh before replaying MFA (%s)", async (nextCsrf) => {
    document.cookie = "smart_ao_csrf=csrf-1; path=/";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "UNAUTHENTICATED" }), { status: 401 }))
      .mockImplementationOnce(async () => {
        document.cookie = nextCsrf ? `smart_ao_csrf=${nextCsrf}; path=/` : "smart_ao_csrf=; Max-Age=0; path=/";
        return new Response(JSON.stringify({ access_token: "access-2", token_type: "Bearer", expires_in: 900 }), { status: 200 });
      })
      .mockImplementationOnce(async (_url, init: RequestInit) => {
        const csrf = new Headers(init.headers).get("X-CSRF-Token");
        return new Response(JSON.stringify(nextCsrf && csrf === nextCsrf ? { verified: true } : { detail: "CSRF_REJECTED" }), { status: nextCsrf && csrf === nextCsrf ? 200 : 403 });
      });
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const result = client.stepUpTotp("123456");
    if (nextCsrf) await expect(result).resolves.toMatchObject({ verified: true });
    else await expect(result).rejects.toMatchObject({ status: 403, detail: "CSRF_REJECTED" });
    expect(fetchMock).toHaveBeenCalledTimes(3);
    const initial = fetchMock.mock.calls[0][1] as RequestInit;
    const retry = fetchMock.mock.calls[2][1] as RequestInit;
    expect(new Headers(initial.headers).get("X-CSRF-Token")).toBe("csrf-1");
    expect(new Headers(retry.headers).get("X-CSRF-Token")).toBe(nextCsrf);
    expect(new Headers(retry.headers).get("Authorization")).toBe("Bearer access-2");
    expect(retry.body).toBe(initial.body);
  });

  it("refreshes and retries a multipart pricing preview after a 401", async () => {
    document.cookie = "smart_ao_csrf=csrf-1; path=/";
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "UNAUTHENTICATED" }), { status: 401 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ access_token: "access-2", token_type: "Bearer", expires_in: 900 }), {
          status: 200,
        }),
      )
      .mockResolvedValueOnce(new Response(JSON.stringify({ batch_id: "batch-1" }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "access-1");
    await expect(
      client.createPricingImportPreview(
        "case-1",
        new File(["xlsx"], "pricing.xlsx", { type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" }),
      ),
    ).resolves.toMatchObject({ batch_id: "batch-1" });

    expect(fetchMock).toHaveBeenCalledTimes(3);
    const retryRequest = fetchMock.mock.calls[2]?.[1] as RequestInit;
    expect(retryRequest.body).toBeInstanceOf(FormData);
    expect(new Headers(retryRequest.headers).get("Authorization")).toBe("Bearer access-2");
  });

  it("refreshes and retries a binary submission export after a 401", async () => {
    document.cookie = "smart_ao_csrf=csrf-1; path=/";
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "UNAUTHENTICATED" }), { status: 401 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ access_token: "access-2", token_type: "Bearer", expires_in: 900 }), {
          status: 200,
        }),
      )
      .mockResolvedValueOnce(new Response("zip-bytes", { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "access-1");
    const archive = await client.downloadSubmissionPackage("package-1");
    await expect(archive.text()).resolves.toBe("zip-bytes");
    expect(fetchMock).toHaveBeenCalledTimes(3);
  });

  it("posts a P5 authorization with stable caller-supplied identifiers", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "SUCCEEDED",
          command_id: "command-authorization-1",
          idempotency_key: "idempotency-authorization-1",
          result_code: "SUBMISSION_PACKAGE_AUTHORIZED",
          aggregate_refs: [],
          event_ids: [],
          replayed: false,
        }),
        { status: 201 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "access-1");
    await expect(
      client.authorizeSubmissionPackage(
        "package/1",
        3,
        "Contrôle P5 validé.",
        {
          command_id: "command-authorization-1",
          idempotency_key: "idempotency-authorization-1",
          authorization_id: "authorization-1",
          correlation_id: "correlation-1",
        },
        "c".repeat(64),
      ),
    ).resolves.toMatchObject({ result_code: "SUBMISSION_PACKAGE_AUTHORIZED" });

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/submission-packages/package%2F1/authorize",
    );
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(JSON.parse(String(request.body))).toEqual({
      command_id: "command-authorization-1",
      idempotency_key: "idempotency-authorization-1",
      authorization_id: "authorization-1",
      correlation_id: "correlation-1",
      expected_package_version: 3,
      expected_manifest_sha256: "c".repeat(64),
      rationale: "Contrôle P5 validé.",
    });
  });

  it("reads the bounded submission manifest projection", async () => {
    const projection = {
      submission_package_id: "package-1",
      package_version: 3,
      state: "PRET_CONTROLE",
      manifest_sha256: "c".repeat(64),
      manifest: { entries: [{ path: "dce/index.pdf" }] },
      authorization_status: "NOT_AUTHORIZED",
      external_submission: "NOT_PERFORMED",
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(projection), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "access-1");
    await expect(client.getSubmissionPackageManifest("package/1")).resolves.toEqual(projection);

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/submission-packages/package%2F1/manifest",
    );
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(request.method).toBeUndefined();
  });

  it("reads package-bound manual receipt evidence", async () => {
    const projection = [{
      evidence_id: "evidence-1",
      submission_package_id: "package-1",
      package_version: 3,
      manifest_sha256: "c".repeat(64),
      evidence_type: "MANUAL_RECEIPT",
      status: "RECEIVED",
      reconciliation_status: "PARTIAL",
      external_submission: "NOT_PERFORMED",
    }];
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(projection), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const client = createApiClient("https://app.example.test", "access-1");
    await expect(client.getSubmissionEvidence("package/1")).resolves.toEqual(projection);
    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/patron/submission-packages/package%2F1/evidence",
    );
  });

  it("logs out with the double-submit CSRF header", async () => {
    document.cookie = "smart_ao_csrf=csrf-logout; path=/";
    const fetchMock = vi.fn().mockResolvedValue(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(createApiClient("https://app.example.test", "access-1").logout()).resolves.toBeUndefined();
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(request.credentials).toBe("include");
    expect(new Headers(request.headers).get("Authorization")).toBe("Bearer access-1");
    expect(new Headers(request.headers).get("X-CSRF-Token")).toBe("csrf-logout");
  });
});


describe("Case creation transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("posts a complete idempotent case command", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({
          status: "SUCCEEDED",
          result_code: "CASE_CREATED",
          command_id: "command-1",
          idempotency_key: "idempotency-1",
          case_id: "case-1",
          version: 1,
          event_ids: ["event-1"],
          navigation: "CASE_OVERVIEW",
          replayed: false,
        }),
        { status: 201 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(
      client.createCase({
        title: "Réhabilitation énergétique",
        object_description: "Travaux sur le groupe scolaire.",
        scope_kind: "MULTI_LOT",
        lot_numbers: ["01", "02A"],
        scope_justification: "Périmètre initial à confirmer après lecture DCE.",
        origin_kind: "MANUAL",
      }),
    ).resolves.toMatchObject({ case_id: "case-1", navigation: "CASE_OVERVIEW" });

    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://app.example.test/api/v1/cases");
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    const body = JSON.parse(String(request.body)) as Record<string, unknown>;
    expect(body).toMatchObject({
      title: "Réhabilitation énergétique",
      object_description: "Travaux sur le groupe scolaire.",
      scope_kind: "MULTI_LOT",
      lot_numbers: ["01", "02A"],
      origin_kind: "MANUAL",
    });
    expect(body.command_id).toEqual(expect.any(String));
    expect(body.idempotency_key).toEqual(expect.any(String));
    expect(body.correlation_id).toEqual(expect.any(String));
    expect(new Headers(request.headers).get("Authorization")).toBe("Bearer access-1");
  });
});

describe("nominative handover transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("sends a bounded handover and accepts it without browser identity fields", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ record_id: "handover-1", state: "REQUESTED", replayed: false }), { status: 201 }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ record_id: "handover-1", state: "ACCEPTED", replayed: false }), { status: 201 }),
      );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.requestHandover({
      handover_id: "handover-1",
      successor_membership_id: "member-2",
      assignment_ids: ["assignment-1"],
      command_id: "command-1",
      idempotency_key: "idempotency-1",
      rationale: "Relève nominative.",
      correlation_id: "correlation-1",
    })).resolves.toMatchObject({ state: "REQUESTED" });
    await expect(client.acceptHandover("handover-1", "Je prends la relève.")).resolves.toMatchObject({ state: "ACCEPTED" });

    const requestBody = JSON.parse(String((fetchMock.mock.calls[0]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(requestBody).toMatchObject({
      handover_id: "handover-1",
      successor_membership_id: "member-2",
      assignment_ids: ["assignment-1"],
      idempotency_key: "idempotency-1",
    });
    expect(requestBody).not.toHaveProperty("actor_kind");
    expect(fetchMock.mock.calls[1]?.[0]).toBe(
      "https://app.example.test/api/v1/continuity/handovers/handover-1/acceptance",
    );
  });
});

describe("DCE opening transport", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("reads the consultation projection and the applicable DCE version documents", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ id: "consultation-1" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ id: "dce-1" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ dce_version_id: "dce-1", items: [] }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.getConsultation("consultation/1")).resolves.toMatchObject({ id: "consultation-1" });
    await expect(client.getDceVersion("dce/1")).resolves.toMatchObject({ id: "dce-1" });
    await expect(client.listDceVersionDocuments("dce/1")).resolves.toMatchObject({ items: [] });

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/consultations/consultation%2F1",
      "https://app.example.test/api/v1/dce-versions/dce%2F1",
      "https://app.example.test/api/v1/dce-versions/dce%2F1/documents",
    ]);
  });

  it("posts the staging preparation and version registration commands with generated identifiers", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({
        status: "SUCCEEDED",
        command_id: "command-1",
        idempotency_key: "idempotency-1",
        result_code: "DCE_STAGING_PREPARED",
        aggregate_refs: [],
        event_ids: [],
        staging: { storage_object_id: "storage-1", state: "AWAITING_UPLOAD", expires_at: "2026-09-20T14:00:00Z" },
        replayed: false,
      }), { status: 201 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        status: "SUCCEEDED",
        command_id: "command-2",
        idempotency_key: "idempotency-2",
        result_code: "DCE_VERSION_REGISTERED",
        aggregate_refs: [],
        event_ids: [],
        replayed: false,
      }), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");

    await expect(client.prepareDceStaging({
      consultation_id: "consultation-1",
      consultation_revision: 3,
      original_filename: "cce.pdf",
      expected_byte_size: 1024,
      source_channel: "MANUAL_UPLOAD",
      expires_at: "2026-09-20T14:00:00Z",
    })).resolves.toMatchObject({ result_code: "DCE_STAGING_PREPARED" });
    await expect(client.registerDceVersion({
      dce_version_id: "dce-2",
      consultation_id: "consultation-1",
      consultation_revision: 3,
      corpus_hash: "a".repeat(64),
      provenance_channel: "MANUAL_UPLOAD",
      source_received_at: "2026-09-20T12:00:00Z",
      documents: [{ document_id: "doc-1", storage_object_id: "storage-1" }],
    })).resolves.toMatchObject({ result_code: "DCE_VERSION_REGISTERED" });

    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://app.example.test/api/v1/dce-staged-objects");
    expect(fetchMock.mock.calls[1]?.[0]).toBe("https://app.example.test/api/v1/dce-versions");
    const prepareBody = JSON.parse(String((fetchMock.mock.calls[0]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(prepareBody).toMatchObject({
      consultation_id: "consultation-1",
      consultation_revision: 3,
      original_filename: "cce.pdf",
      expected_byte_size: 1024,
      source_channel: "MANUAL_UPLOAD",
      command_id: expect.any(String),
      idempotency_key: expect.any(String),
    });
    const registerBody = JSON.parse(String((fetchMock.mock.calls[1]?.[1] as RequestInit).body)) as Record<string, unknown>;
    expect(registerBody).toMatchObject({
      dce_version_id: "dce-2",
      corpus_hash: "a".repeat(64),
      documents: [{ document_id: "doc-1", storage_object_id: "storage-1" }],
      command_id: expect.any(String),
      idempotency_key: expect.any(String),
    });
  });

  it("puts the raw binary file with the preparation idempotency key and no JSON content type", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ storage_object_id: "storage-1", state: "CLEAN" }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const client = createApiClient("https://app.example.test", "access-1");
    const file = new File(["pdf-bytes"], "cce.pdf", { type: "application/pdf" });

    await expect(
      client.uploadDceStagedObjectContent("storage/1", "idempotency-prepare-1", file),
    ).resolves.toMatchObject({ state: "CLEAN" });

    expect(fetchMock.mock.calls[0]?.[0]).toBe(
      "https://app.example.test/api/v1/dce-staged-objects/storage%2F1/content",
    );
    const request = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(request.method).toBe("PUT");
    expect(request.body).toBe(file);
    const headers = new Headers(request.headers);
    expect(headers.get("Idempotency-Key")).toBe("idempotency-prepare-1");
    expect(headers.get("Content-Type")).not.toBe("application/json");
  });
});


describe("Collaborator documentary assessments", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("reads the encoded Case without choosing an assignment or sending a write", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({proposals: [], gaps: []}), {status: 200}));
    vi.stubGlobal("fetch", fetchMock);
    expect(await createApiClient("https://app.example.test", "token").getCapabilityAssessments("case/1")).toEqual({proposals: [], gaps: []});
    expect(fetchMock.mock.calls[0][0]).toBe("https://app.example.test/api/v1/collaborator/cases/case%2F1/capability-assessments");
    expect(fetchMock.mock.calls[0][1].body).toBeUndefined();
  });
});

describe("Collaborator capability candidate transport", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("reads the case-scoped allowlisted candidate list without adding client scope", async () => {
    const candidates = [{
      capability_id: "capability-id", capability_kind: "EQUIPMENT", name: "Synthetic equipment",
      version_id: "version-id", version_number: 2, title: "Synthetic version",
      valid_from: "2026-10-01T00:00:00Z", valid_until: null, validity_state: "CURRENT",
      source_evidence_state: "UNKNOWN", evaluated_at: "2026-10-08T09:00:00Z",
    }];
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(candidates), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token");
    expect(await api.getCapabilityCandidates("case/1")).toEqual(candidates);
    expect(fetchMock.mock.calls[0][0]).toBe("https://app.example.test/api/v1/collaborator/cases/case%2F1/capability-candidates");
    expect(fetchMock.mock.calls[0][1].body).toBeUndefined();
  });
});

describe("C10 response-plan transport", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("reads the plan projection from the package-scoped route", async () => {
    const projection = {
      package_id: "package-1",
      plans: [{
        plan_id: "plan-1",
        version: 2,
        package_id: "package-1",
        dce_version_id: "dce-1",
        state: "UNKNOWN",
        plan_sha256: "a".repeat(64),
        content: {
          schema_version: 1,
          case_id: "case-1",
          package_id: "package-1",
          dce_version_id: "dce-1",
          items: [{ requirement_id: "requirement-1", requirement_state: "CONFIRMED", section_code: "METHOD", source_proposal_id: null, source_capability_version_id: null, source_validity_state: "UNKNOWN", source_evidence_state: "UNKNOWN" }],
        },
      }],
    };
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(projection), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token");

    await expect(api.getPreparationResponsePlans("package/1")).resolves.toEqual(projection);

    expect(fetchMock.mock.calls[0]?.[0]).toBe("https://app.example.test/api/v1/preparation/package%2F1/response-plans");
    expect(fetchMock.mock.calls[0]?.[1].body).toBeUndefined();
  });

  it("replays a response-plan command with the exact same identity and item mapping", async () => {
    const input = {
      command_id: "command-1",
      idempotency_key: "retry-1",
      correlation_id: "correlation-1",
      plan_id: "plan-1",
      expected_package_revision: 7,
      items: [{ requirement_id: "requirement-1", section_code: "METHOD" as const, source_proposal_id: "proposal-1" }],
    };
    const receipt = { status: "SUCCEEDED", command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "PREPARATION_RESPONSE_PLAN_CREATED", aggregate_refs: [], event_ids: [], replayed: false };
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response(JSON.stringify(receipt), { status: 201 })));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token");

    await expect(api.createPreparationResponsePlan("package/1", input)).resolves.toEqual(receipt);
    await expect(api.createPreparationResponsePlan("package/1", input)).resolves.toEqual(receipt);

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      "https://app.example.test/api/v1/preparation/package%2F1/response-plans",
      "https://app.example.test/api/v1/preparation/package%2F1/response-plans",
    ]);
    expect(fetchMock.mock.calls[0]?.[1].body).toBe(fetchMock.mock.calls[1]?.[1].body);
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1].body))).toEqual(input);
  });

  it("preserves caller-supplied draft identities across an unknown-result retry", async () => {
    const input = {
      command_id: "draft-command-1",
      idempotency_key: "draft-retry-1",
      correlation_id: "draft-correlation-1",
      draft_id: "draft-1",
      expected_package_revision: 8,
      source_document_id: "document-1",
      section_codes: ["METHOD"],
      source_refs: ["proposal-1"],
    };
    const receipt = { status: "SUCCEEDED", command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "TECHNICAL_RESPONSE_DRAFT_CREATED", aggregate_refs: [], event_ids: [], replayed: false };
    const fetchMock = vi.fn().mockImplementation(() => Promise.resolve(new Response(JSON.stringify(receipt), { status: 201 })));
    vi.stubGlobal("fetch", fetchMock);
    const api = createApiClient("https://app.example.test", "token");

    await expect(api.createTechnicalResponseDraft("package-1", input)).resolves.toEqual(receipt);
    await expect(api.createTechnicalResponseDraft("package-1", input)).resolves.toEqual(receipt);

    expect(fetchMock.mock.calls[0]?.[1].body).toBe(fetchMock.mock.calls[1]?.[1].body);
    expect(JSON.parse(String(fetchMock.mock.calls[0]?.[1].body))).toMatchObject(input);
  });
});

it.each([
  [422,{detail:[{loc:['body','fields',0,'content'],type:'value_error',msg:'Value error'}]},true],
  [422,{detail:'command failed before commit'},false],
  [500,{detail:[{loc:['body'],type:'value_error'}]},false],
])('distinguishes request validation refusal from an uncertain command (%s)',async(status,body,expected)=>{
 vi.stubGlobal('fetch',vi.fn().mockResolvedValue(new Response(JSON.stringify(body),{status})));
 const api=createApiClient('http://local.test','synthetic-token');
 try{
  await api.writeWorkingBuyerResponse('pkg','CREATE',{command_id:'command',idempotency_key:'intent',package_id:'pkg',expected_package_revision:0,draft_id:'draft',expected_source_context_sha256:'a'.repeat(64),template:{document_id:'doc',dce_version_id:'dce',sha256:'b'.repeat(64)},fields:[]});
  throw Error('Expected rejection');
 }catch(error){expect((error as {validationRejected?:boolean}).validationRejected===true).toBe(expected);}
 vi.unstubAllGlobals();
});
