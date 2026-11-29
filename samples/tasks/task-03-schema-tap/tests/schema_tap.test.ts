import { describe, expect, test, vi } from "vitest";
import * as z from "zod/v4";

describe("ZodType.tap()", () => {
  test("invokes observer on valid parse and preserves value", () => {
    const spy = vi.fn();
    const schema = z.number().tap(spy);
    expect(schema.parse(42)).toBe(42);
    expect(spy).toHaveBeenCalledWith(42);
  });

  test("does not invoke observer on validation failure", () => {
    const spy = vi.fn();
    const schema = z.number().tap(spy);
    expect(schema.safeParse("bad").success).toBe(false);
    expect(spy).not.toHaveBeenCalled();
  });

  test("awaits async observer in parseAsync", async () => {
    const events: string[] = [];
    const schema = z.string().tap(async (val) => {
      await Promise.resolve();
      events.push(val);
    });
    await expect(schema.parseAsync("ok")).resolves.toBe("ok");
    expect(events).toEqual(["ok"]);
  });
});
