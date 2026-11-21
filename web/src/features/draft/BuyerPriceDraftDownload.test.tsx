import {act, fireEvent, render, screen} from "@testing-library/react";
import {afterEach, beforeEach, describe, expect, it, vi} from "vitest";
import {BuyerPriceDraftDownload} from "./BuyerPriceDraftDownload";

const reference = {document_id: "price-1", version: 1, report_id: "report-1", report_revision: 2, content_sha256: "a".repeat(64), created_at: "2026-11-16T10:00:00Z"};
const bytes = new TextEncoder().encode('{"state":"PRIVATE_PREVIEW"}');
const blob = {size: bytes.length, arrayBuffer: async () => bytes.buffer} as Blob;
const digest = async () => Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), value => value.toString(16).padStart(2, "0")).join("");
let create = vi.fn((_blob: Blob | MediaSource) => "blob:private-price");
let clicked: ReturnType<typeof vi.spyOn>;
beforeEach(() => {
  create = vi.fn((_blob: Blob | MediaSource) => "blob:private-price");
  class TestURL extends URL {static createObjectURL = create; static revokeObjectURL = vi.fn();}
  vi.stubGlobal("URL", TestURL);
  clicked = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
});
afterEach(() => {vi.restoreAllMocks(); vi.unstubAllGlobals();});

describe("private exact price file", () => {
  it("refuses bytes whose SHA does not match the selected saved version", async () => {
    render(<BuyerPriceDraftDownload api={{downloadBuyerPriceDraft: vi.fn().mockResolvedValue(blob)}} ownerKey="owner-1" caseId="case-1" reference={reference}/>);
    fireEvent.click(screen.getByRole("button"));
    expect(await screen.findByRole("status")).toHaveTextContent("refusé");
    expect(create).not.toHaveBeenCalled(); expect(clicked).not.toHaveBeenCalled();
  });
  it("requests only the verified private JSON file without a release claim", async () => {
    const api = {downloadBuyerPriceDraft: vi.fn().mockResolvedValue(blob)};
    render(<BuyerPriceDraftDownload api={api} ownerKey="owner-1" caseId="case-1" reference={{...reference, content_sha256: await digest()}}/>);
    fireEvent.click(screen.getByRole("button"));
    expect(await screen.findByRole("status")).toHaveTextContent("Aucune publication");
    expect(api.downloadBuyerPriceDraft).toHaveBeenCalledWith("case-1", "price-1", 1);
    expect(create).toHaveBeenCalledOnce(); expect(clicked).toHaveBeenCalledOnce();
  });
  it("does not download a late file after changing identity and case", async () => {
    let resolve!: (value: Blob) => void;
    const api = {downloadBuyerPriceDraft: vi.fn().mockReturnValue(new Promise<Blob>(r => {resolve = r;}))};
    const exact = {...reference, content_sha256: await digest()};
    const view = render(<BuyerPriceDraftDownload api={api} ownerKey="owner-1" caseId="case-1" reference={exact}/>);
    fireEvent.click(screen.getByRole("button"));
    view.rerender(<BuyerPriceDraftDownload api={api} ownerKey="owner-2" caseId="case-2" reference={exact}/>);
    await act(async () => resolve(blob));
    expect(create).not.toHaveBeenCalled(); expect(clicked).not.toHaveBeenCalled();
  });
  it("refuses an oversized file before reading its bytes", async () => {
    const read = vi.fn();
    render(<BuyerPriceDraftDownload api={{downloadBuyerPriceDraft: vi.fn().mockResolvedValue({size: 131073, arrayBuffer: read})}} ownerKey="owner-1" caseId="case-1" reference={reference}/>);
    fireEvent.click(screen.getByRole("button"));
    await screen.findByRole("status"); expect(read).not.toHaveBeenCalled(); expect(create).not.toHaveBeenCalled();
  });
});
