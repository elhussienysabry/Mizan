import { render, screen } from "@testing-library/react";
import { WorkflowStepper } from "@/components/ui/workflow-stepper";

describe("workflow stepper", () => {
  it("marks the current and completed steps", () => {
    render(
      <WorkflowStepper
        steps={["Select rules", "Select batch", "Review and create"]}
        current={1}
      />,
    );
    expect(screen.getByText("Select rules")).toBeInTheDocument();
    expect(screen.getByText("Select batch")).toBeInTheDocument();
    expect(screen.getByText("Step 2")).toBeInTheDocument();
  });
});
