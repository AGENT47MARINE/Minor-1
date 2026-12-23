import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { PeopleTable } from "@/pages/watchr/components/Panels";
import { useDashboardStore } from "@/store/dashboardStore";

const person = { confidence: 0.9, zone: null, dwell: 0, score: 0, flagged: false };

it("shows what the action model decided for each person", () => {
  useDashboardStore.setState((s) => ({
    data: { ...s.data, people: [
      { ...person, id: 1, hiding: 0.89 }, { ...person, id: 2, hiding: 0.1 }, { ...person, id: 3, hiding: null },
    ] },
  }));
  render(<PeopleTable />);
  expect(screen.getByText("hiding? 89%")).toBeInTheDocument();
  expect(screen.getByText("normal")).toBeInTheDocument();
  expect(screen.getByText("not judged yet")).toBeInTheDocument();
});
