import { describe, expect, test } from "vitest";
import * as z from "zod/v4";

describe("z.object().requireAtLeastOne()", () => {
  test("passes when at least one specified key is provided", () => {
    const Contact = z
      .object({ email: z.string().optional(), phone: z.string().optional() })
      .requireAtLeastOne(["email", "phone"]);
    expect(Contact.parse({ email: "a@b.com" })).toEqual({ email: "a@b.com" });
    expect(Contact.parse({ phone: "12345" })).toEqual({ phone: "12345" });
  });

  test("fails when all specified keys are missing or undefined", () => {
    const Contact = z
      .object({ email: z.string().optional(), phone: z.string().optional() })
      .requireAtLeastOne(["email", "phone"], "Provide email or phone");
    const res = Contact.safeParse({});
    expect(res.success).toBe(false);
  });

  test("throws at construction time when key list is empty", () => {
    expect(() => z.object({ a: z.string().optional() }).requireAtLeastOne([])).toThrow();
  });
});
