import { describe, expect, test } from "vitest";
import * as z from "zod/v4";

describe("ZodError.flattenByPath()", () => {
  test("groups nested object and array errors by dot-separated path", () => {
    const schema = z.object({
      users: z.array(z.object({ email: z.string().email() })),
    });
    const res = schema.safeParse({ users: [{ email: "bad" }] });
    expect(res.success).toBe(false);
    if (!res.success) {
      const flat = res.error.flattenByPath();
      expect(flat["users.0.email"]).toBeDefined();
      expect(flat["users.0.email"].length).toBeGreaterThan(0);
    }
  });

  test("places root-level errors under _root and supports custom separator", () => {
    const schema = z.string().min(5);
    const res = schema.safeParse("hi");
    expect(res.success).toBe(false);
    if (!res.success) {
      expect(res.error.flattenByPath("/")._root.length).toBe(1);
    }
  });
});
