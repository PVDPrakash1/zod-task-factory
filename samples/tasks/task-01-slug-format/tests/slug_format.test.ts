import { describe, expect, test } from "vitest";
import * as z from "zod/v4";

describe("z.string().slug()", () => {
  test("accepts valid lowercase hyphenated slugs", () => {
    const schema = z.string().slug();
    expect(schema.parse("hello-world-2026")).toBe("hello-world-2026");
    expect(schema.parse("single")).toBe("single");
  });

  test("rejects leading, trailing, consecutive separators and uppercase by default", () => {
    const schema = z.string().slug();
    expect(schema.safeParse("-leading").success).toBe(false);
    expect(schema.safeParse("trailing-").success).toBe(false);
    expect(schema.safeParse("double--dash").success).toBe(false);
    expect(schema.safeParse("Upper-Case").success).toBe(false);
    expect(schema.safeParse("").success).toBe(false);
  });

  test("supports underscore separator and allowUppercase option", () => {
    const schema = z.string().slug({ separator: "_", allowUppercase: true });
    expect(schema.parse("Valid_Slug_1")).toBe("Valid_Slug_1");
    expect(schema.safeParse("invalid-hyphen").success).toBe(false);
  });
});
