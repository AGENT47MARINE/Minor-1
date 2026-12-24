import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { PeopleTable } from "@/pages/watchr/components/Panels";
import { useDashboardStore } from "@/store/dashboardStore";

const person = { confidence: 0.9, zone: null, dwell: 0, score: 0, flagged: false };

it("shows what the action model decided for each person", () => {
  useDashboardStore.setState((s) => ({
    data: { ...s.data, people: [
      { ...person, id: 1, actions: { hiding: 0.89, eating: 0.2 } }, { ...person, id: 2, actions: { hiding: 0.1, eating: 0.2 } },
      { ...person, id: 3, actions: null }, { ...person, id: 4, actions: { eating: 0.7, throwing: 0.6 } },
      { ...person, id: 5, actions: { hiding: 0.1, eating: 0.8 } },
    ] },
  }));
  render(<PeopleTable />);
  expect(screen.getByText("hiding? 89%")).toBeInTheDocument();
  expect(screen.getByText("eating? 70% (experimental), throwing? 60%")).toBeInTheDocument();
  expect(screen.getByText("eating? 80% (experimental)")).not.toHaveStyle({ color: "var(--negative)" });
  expect(screen.getByText("normal")).toBeInTheDocument();
  expect(screen.getByText("not judged yet")).toBeInTheDocument();
});
