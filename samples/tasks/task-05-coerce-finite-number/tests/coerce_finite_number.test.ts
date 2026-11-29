import { describe, expect, test } from "vitest";
import * as z from "zod/v4";

describe("z.coerce.finiteNumber()", () => {
  test("coerces valid numeric strings and booleans", () => {
    const schema = z.coerce.finiteNumber();
    expect(schema.parse(" 42.5 ")).toBe(42.5);
    expect(schema.parse(true)).toBe(1);
    expect(schema.parse(false)).toBe(0);
  });

  test("rejects empty strings, null, undefined, NaN, and Infinity", () => {
    const schema = z.coerce.finiteNumber();
    expect(schema.safeParse("").success).toBe(false);
    expect(schema.safeParse("   ").success).toBe(false);
    expect(schema.safeParse(null).success).toBe(false);
    expect(schema.safeParse(undefined).success).toBe(false);
    expect(schema.safeParse(Number.NaN).success).toBe(false);
    expect(schema.safeParse(Number.POSITIVE_INFINITY).success).toBe(false);
  });
});
