import { fireEvent, render, screen } from "@testing-library/react";
import { AxiosError, AxiosHeaders } from "axios";
import { afterEach, expect, it, vi } from "vitest";
import client from "@/lib/api/client";
import RegisterScreen from "./RegisterScreen";

afterEach(() => vi.restoreAllMocks());

it("submits credentials in the body, shows a rejected invite, and allows retry", async () => {
  const post = vi.spyOn(client, "post")
    .mockRejectedValueOnce(new AxiosError("Forbidden", "403", undefined, null, {
      data: { detail: "Enter a valid demo invite code." },
      status: 403, statusText: "Forbidden", headers: {},
      config: { headers: new AxiosHeaders() },
    }))
    .mockResolvedValueOnce({ data: { username: "demo", role: "admin" } });
  render(<RegisterScreen />);
  fireEvent.change(screen.getByLabelText("Username"), { target: { value: "demo" } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "test +&=?# password" } });
  const submit = screen.getByRole("button", { name: "Create Account" });
  fireEvent.click(submit);
  expect(await screen.findByRole("alert")).toHaveTextContent("Enter a valid demo invite code.");
  fireEvent.change(screen.getByLabelText("Demo invite code"), { target: { value: "test-invite" } });
  fireEvent.click(submit);
  expect(await screen.findByText("Account Created!")).toBeVisible();
  expect(screen.getByRole("link", { name: "Go to Login" })).toHaveAttribute("href", "/login");
  const [url, body] = post.mock.calls[1];
  expect(url).toBe("/api/register");
  expect(Object.fromEntries((body as FormData).entries())).toEqual({
    username: "demo", password: "test +&=?# password", invite: "test-invite",
  });
});
