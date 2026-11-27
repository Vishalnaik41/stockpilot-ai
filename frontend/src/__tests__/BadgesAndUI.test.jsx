import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { StockStatusBadge, SeverityBadge, TransactionBadge } from "../components/Badges";
import ConfirmModal from "../components/ConfirmModal";

describe("StockStatusBadge", () => {
  it.each([
    ["in_stock", /in stock/i],
    ["low_stock", /low stock/i],
    ["out_of_stock", /out of stock/i],
    ["overstock", /overstock/i],
  ])('renders correct label for status "%s"', (status, regex) => {
    render(<StockStatusBadge status={status} />);
    expect(screen.getByText(regex)).toBeInTheDocument();
  });

  it("renders unknown status gracefully", () => {
    const { container } = render(<StockStatusBadge status="unknown_status" />);
    expect(container.firstChild).toBeTruthy();
  });
});

describe("SeverityBadge", () => {
  it.each([
    ["critical", /critical/i],
    ["warning", /warning/i],
    ["info", /info/i],
  ])('renders correct label for severity "%s"', (severity, regex) => {
    render(<SeverityBadge severity={severity} />);
    expect(screen.getByText(regex)).toBeInTheDocument();
  });
});

describe("TransactionBadge", () => {
  it.each([
    ["stock_in", /stock.?in/i],
    ["stock_out", /stock.?out/i],
    ["adjustment", /adjustment/i],
    ["sale", /sale/i],
    ["purchase", /purchase/i],
  ])('renders correct label for type "%s"', (type, regex) => {
    render(<TransactionBadge type={type} />);
    expect(screen.getByText(regex)).toBeInTheDocument();
  });
});

describe("ConfirmModal", () => {
  // ConfirmModal uses prop `open` (not isOpen) and `confirmText` for button label
  it("renders content when open=true", () => {
    render(
      <ConfirmModal
        open={true}
        title="Delete Product"
        message="Are you sure you want to delete this?"
        onConfirm={vi.fn()}
        onCancel={vi.fn()}
        confirmText="Delete"
      />
    );
    expect(screen.getByText(/delete product/i)).toBeInTheDocument();
    expect(screen.getByText(/are you sure/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /delete/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /cancel/i })).toBeInTheDocument();
  });

  it("does NOT render when open=false", () => {
    render(
      <ConfirmModal
        open={false}
        title="Delete Product"
        message="Are you sure?"
        onConfirm={vi.fn()}
        onCancel={vi.fn()}
      />
    );
    expect(screen.queryByText(/delete product/i)).not.toBeInTheDocument();
  });

  it("calls onConfirm when confirm button clicked", () => {
    const onConfirm = vi.fn();
    render(
      <ConfirmModal
        open={true}
        title="Delete"
        message="Confirm?"
        onConfirm={onConfirm}
        onCancel={vi.fn()}
        confirmText="Yes, Delete"
      />
    );
    fireEvent.click(screen.getByRole("button", { name: /yes, delete/i }));
    expect(onConfirm).toHaveBeenCalledOnce();
  });

  it("calls onCancel when cancel button clicked", () => {
    const onCancel = vi.fn();
    render(
      <ConfirmModal
        open={true}
        title="Delete"
        message="Confirm?"
        onConfirm={vi.fn()}
        onCancel={onCancel}
        confirmText="OK"
      />
    );
    fireEvent.click(screen.getByRole("button", { name: /cancel/i }));
    expect(onCancel).toHaveBeenCalledOnce();
  });
});
