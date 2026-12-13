// Unit tests for the admin login state (src/stores/auth.js).
// The real API is replaced by a fake ("mock"): no network, no backend needed.
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createPinia, setActivePinia } from "pinia";

vi.mock("@/api", () => ({ default: { post: vi.fn() } }));
import api from "@/api";
import { useAuth } from "../auth";

beforeEach(() => {
  localStorage.clear();
  api.post.mockReset();
  setActivePinia(createPinia());
});

describe("auth store", () => {
  it("is logged out by default", () => {
    expect(useAuth().isAuthenticated).toBe(false);
  });

  it("login stores the token and user, in memory and in localStorage", async () => {
    api.post.mockResolvedValue({ data: { token: "abc123", user: { id: 1, username: "admin" } } });
    const auth = useAuth();

    await auth.login("admin", "secret");

    expect(api.post).toHaveBeenCalledWith("/auth/login/", { username: "admin", password: "secret" });
    expect(auth.isAuthenticated).toBe(true);
    expect(localStorage.getItem("token")).toBe("abc123");
    expect(JSON.parse(localStorage.getItem("user")).username).toBe("admin");
  });

  it("a failed login leaves you logged out", async () => {
    api.post.mockRejectedValue({ response: { status: 401 } });
    const auth = useAuth();

    await expect(auth.login("admin", "wrong")).rejects.toBeTruthy();
    expect(auth.isAuthenticated).toBe(false);
    expect(localStorage.getItem("token")).toBeNull();
  });

  it("stays logged in after a page reload", () => {
    localStorage.setItem("token", "abc123");
    expect(useAuth().isAuthenticated).toBe(true);
  });

  it("logout clears everything, even if the server is unreachable", async () => {
    localStorage.setItem("token", "abc123");
    localStorage.setItem("user", JSON.stringify({ id: 1 }));
    api.post.mockRejectedValue(new Error("network down"));
    const auth = useAuth();

    await auth.logout();

    expect(auth.isAuthenticated).toBe(false);
    expect(auth.user).toBeNull();
    expect(localStorage.getItem("token")).toBeNull();
    expect(localStorage.getItem("user")).toBeNull();
  });
});
