// A component test: mount a real .vue file and check what it renders.
import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import StatusBadge from "../StatusBadge.vue";

describe("StatusBadge", () => {
  it.each([
    ["pending", "Pending", "badge-gray"],
    ["payment_uploaded", "Payment Uploaded", "badge-amber"],
    ["confirmed", "Confirmed", "badge-blue"],
    ["satisfied", "Satisfied", "badge-green"],
    ["cancelled", "Cancelled", "badge-red"],
    ["refunded", "Refunded", "badge-red"],
  ])("%s shows '%s' in %s", (status, label, cls) => {
    const wrapper = mount(StatusBadge, { props: { status } });
    expect(wrapper.text()).toBe(label);
    expect(wrapper.classes()).toContain("badge");
    expect(wrapper.classes()).toContain(cls);
  });

  it("shows an unknown status as-is, in grey", () => {
    const wrapper = mount(StatusBadge, { props: { status: "on_hold" } });
    expect(wrapper.text()).toBe("on_hold");
    expect(wrapper.classes()).toContain("badge-gray");
  });
});
