import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { PromoPage } from "./PromoPage";

describe("PromoPage", () => {
  it("explains the product, evidence boundary, and privacy before opening the sample", () => {
    render(<PromoPage onEnter={vi.fn()} />);

    expect(screen.getByRole("heading", { level: 1, name: /your health data, made useful today/i })).toBeVisible();
    expect(screen.getByText(/observed sequence, not proof of cause/i)).toBeVisible();
    expect(screen.getByText(/not causal or diagnostic/i)).toBeVisible();
    expect(screen.getByText(/cloud uploads required/i)).toBeVisible();
    expect(screen.getByText(/sample data\. no account\. nothing uploaded/i)).toBeVisible();
  });

  it("opens the real sample brief from every repeated entry point", () => {
    const onEnter = vi.fn();
    render(<PromoPage onEnter={onEnter} />);

    fireEvent.click(screen.getByRole("button", { name: /open the sample brief/i }));
    fireEvent.click(screen.getByRole("button", { name: /^sample brief$/i }));
    fireEvent.click(screen.getByRole("button", { name: /inspect the sample brief/i }));

    expect(onEnter).toHaveBeenCalledTimes(3);
  });

  it("uses native details for accessible questions", () => {
    render(<PromoPage onEnter={vi.fn()} />);

    const firstQuestion = screen.getByText(/does vitaside diagnose health conditions/i).closest("details");
    const secondQuestion = screen.getByText(/where does my health data go/i).closest("details");

    expect(firstQuestion).toHaveAttribute("open");
    expect(secondQuestion).not.toHaveAttribute("open");
  });
});
