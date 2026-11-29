import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import StaffModeration from "./StaffModeration";
import { fetchReportAudit, fetchStaffReports } from "../services/reportApi";

vi.mock("../services/staffAuth", () => ({
  staffAuthConfigured: true,
  signInStaff: vi.fn().mockResolvedValue({ access_token: "a", refresh_token: "r", expires_in: 3600, user: { email: "staff@example.com" } }),
  refreshStaff: vi.fn(),
  signOutStaff: vi.fn().mockResolvedValue({}),
}));
vi.mock("../services/reportApi", () => ({
  fetchStaffReports: vi.fn(),
  fetchReportAudit: vi.fn(),
  moderatePublicReport: vi.fn(),
}));

afterEach(() => { cleanup(); vi.clearAllMocks(); });

const PAYLOAD = '<img src=x onerror="window.__xss = true"><script>window.__xss = true</script>';

async function signIn(user) {
  await user.type(screen.getByLabelText("Staff email"), "staff@example.com");
  await user.type(screen.getByLabelText("Staff password"), "pw");
  await user.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("Staff moderation escapes report text (Sprint 7, #59)", () => {
  it("shows a description containing markup as plain text, never as elements", async () => {
    fetchStaffReports.mockResolvedValue([{
      id: 1, review_status: "unverified", observed_type: "smoke", description: PAYLOAD,
      latitude: 49.25, longitude: -123.1, observed_at: "2026-11-20T10:00:00Z",
    }]);
    const user = userEvent.setup();
    const { container } = render(<StaffModeration />);
    await signIn(user);
    await screen.findByText(/Report #1/);

    expect(container.textContent).toContain(PAYLOAD);          // visible as text
    expect(container.querySelector("img")).toBeNull();           // not turned into an element
    expect(container.querySelector("script")).toBeNull();
    expect(window.__xss).toBeUndefined();
  });

  it("shows audit entries, including a staff id with markup, as plain text", async () => {
    fetchStaffReports.mockResolvedValue([{
      id: 2, review_status: "verified", observed_type: "flames", description: null,
      latitude: 49.25, longitude: -123.1, observed_at: "2026-11-20T10:00:00Z",
    }]);
    fetchReportAudit.mockResolvedValue([{ old_status: "unverified", new_status: "verified", staff_id: "<b>x</b>", changed_at: "2026-11-20T11:00:00Z" }]);
    const user = userEvent.setup();
    const { container } = render(<StaffModeration />);
    await signIn(user);
    await screen.findByText(/Report #2/);
    await user.click(screen.getByRole("button", { name: "View audit history" }));
    await waitFor(() => expect(container.textContent).toContain("<b>x</b>"));
    expect(container.querySelector("b")).toBeNull();
  });

  it("drops the staff session and every loaded report on sign out", async () => {
    fetchStaffReports.mockResolvedValue([{ id: 3, review_status: "unverified", observed_type: "smoke", description: "private text", latitude: 1, longitude: 2, observed_at: "2026-11-20T10:00:00Z" }]);
    const user = userEvent.setup();
    render(<StaffModeration />);
    await signIn(user);
    await screen.findByText(/private text/);
    await user.click(screen.getByRole("button", { name: "Sign out" }));
    expect(screen.queryByText(/private text/)).toBeNull();
    expect(screen.getByLabelText("Staff password")).toHaveValue("");
  });
});
