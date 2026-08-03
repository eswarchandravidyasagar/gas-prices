import { useState } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import SubmitSheet from "@/components/SubmitSheet";
import type { StationNearby } from "@/lib/api";
import { submitPrice } from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, submitPrice: vi.fn() };
});

const station: StationNearby = {
  id: 1,
  osm_id: 1,
  name: "Test Fuel",
  brand: null,
  city: "Kitchener",
  region: "ON",
  country_code: "CA",
  address: "1 King St",
  lat: 43.45,
  lon: -80.49,
  distance_km: 1,
  price: 1.529,
  fuel_type: "regular",
  observed_at: new Date().toISOString(),
  currency: "CAD",
  unit: "litre",
  freshness: "fresh",
  age_hours: 1,
};

function Harness() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" onClick={() => setOpen(true)}>
        Report
      </button>
      {open && (
        <SubmitSheet
          station={station}
          defaultFuel="regular"
          areaAverage={1.6}
          onClose={() => setOpen(false)}
          onSubmitted={vi.fn()}
        />
      )}
    </>
  );
}

describe("SubmitSheet", () => {
  beforeEach(() => {
    vi.mocked(submitPrice).mockReset();
  });

  it("opens as a labelled modal, closes with Escape, and restores focus", async () => {
    const user = userEvent.setup();
    render(<Harness />);
    const trigger = screen.getByRole("button", { name: "Report" });

    await user.click(trigger);
    expect(screen.getByRole("dialog", { name: "Test Fuel" })).toBeInTheDocument();
    expect(screen.getByRole("textbox")).toHaveFocus();

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });

  it("exposes fuel selection state", async () => {
    const user = userEvent.setup();
    render(
      <SubmitSheet
        station={station}
        defaultFuel="regular"
        areaAverage={null}
        onClose={vi.fn()}
        onSubmitted={vi.fn()}
      />
    );

    const diesel = screen.getByRole("button", { name: "Diesel" });
    expect(screen.getByRole("button", { name: "Regular" })).toHaveAttribute(
      "aria-pressed",
      "true"
    );
    await user.click(diesel);
    expect(diesel).toHaveAttribute("aria-pressed", "true");

    const submit = screen.getByRole("button", { name: "Submit price" });
    submit.focus();
    await user.tab();
    expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
  });

  it("announces validation and submission results", async () => {
    const user = userEvent.setup();
    vi.mocked(submitPrice).mockResolvedValue();
    render(
      <SubmitSheet
        station={station}
        defaultFuel="regular"
        areaAverage={null}
        onClose={vi.fn()}
        onSubmitted={vi.fn()}
      />
    );

    const input = screen.getByRole("textbox");
    fireEvent.change(input, { target: { value: "not-a-price" } });
    await user.click(screen.getByRole("button", { name: "Submit price" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Enter a valid price");

    await user.clear(input);
    await user.type(input, "1.599");
    await user.click(screen.getByRole("button", { name: "Submit price" }));
    await waitFor(() => expect(submitPrice).toHaveBeenCalled());
    expect(screen.getByRole("status")).toHaveTextContent("price posted");
  });

  it("announces API failures", async () => {
    const user = userEvent.setup();
    vi.mocked(submitPrice).mockRejectedValue(new Error("Service unavailable"));
    render(
      <SubmitSheet
        station={station}
        defaultFuel="regular"
        areaAverage={null}
        onClose={vi.fn()}
        onSubmitted={vi.fn()}
      />
    );

    await user.click(screen.getByRole("button", { name: "Submit price" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Service unavailable");
  });
});
