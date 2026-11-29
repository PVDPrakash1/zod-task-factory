"""Deterministic 5-axis feature-development task catalog for colinhacks/zod."""

from __future__ import annotations

from .models import FeatureTaskSpec
from .repo_analyzer import RepoSnapshot


def build_offline_specs(snapshot: RepoSnapshot, count: int = 5) -> list[FeatureTaskSpec]:
    """Return up to 5 substantively distinct Harbor task specs for colinhacks/zod."""
    default_reg = (
        snapshot.test_files[:3]
        if snapshot.test_files
        else [
            "packages/zod/src/v4/classic/tests/string.test.ts",
            "packages/zod/src/v4/classic/tests/object.test.ts",
            "packages/zod/src/v4/classic/tests/error.test.ts",
        ]
    )

    catalog: list[FeatureTaskSpec] = [
        FeatureTaskSpec(
            task_id="task-01-slug-format",
            title="Add z.string().slug() format validator with configurable separator",
            variation_axis="schema_primitive_or_format",
            target_modules=[
                "packages/zod/src/v4/core/checks.ts",
                "packages/zod/src/v4/classic/schemas.ts",
            ],
            exported_symbols=["slug", "$ZodCheckSlug"],
            behavioral_rules=[
                "Validate lowercase alphanumeric segments joined by single separator",
                "Support optional separator ('-' or '_') and allowUppercase flag",
                "Reject leading, trailing, or consecutive separators",
                "Emit invalid_format ZodIssue with format='slug'",
            ],
            instruction_md="""# Feature: `z.string().slug(options?)` Format Validator

Implement a new `.slug(options?)` string format validation method on `ZodString` in `colinhacks/zod`.

## Requirements
1. **Signature**: `z.string().slug(options?: { separator?: "-" | "_"; allowUppercase?: boolean; message?: string })`
2. **Default Behavior**:
   - Default `separator` is `"-"`.
   - Default `allowUppercase` is `false` (only lowercase ASCII letters `a-z`, digits `0-9`, and single non-consecutive separators are permitted).
   - Empty strings, leading separators (`"-abc"`), trailing separators (`"abc-"`), and consecutive separators (`"a--b"`) must fail validation.
3. **Options**:
   - When `separator: "_"`, underscores are used instead of hyphens, and hyphens are rejected.
   - When `allowUppercase: true`, `A-Z` characters are accepted in segments.
4. **Error Reporting**:
   - On failure, emit a `ZodIssue` with `code: "invalid_format"` and `format: "slug"` (respecting custom `message` if provided).
5. **Compatibility**:
   - Must chain cleanly with existing string methods (`.min()`, `.max()`, `.trim()`, `.optional()`).
""",
            patch_diff="""diff --git a/packages/zod/src/v4/classic/schemas.ts b/packages/zod/src/v4/classic/schemas.ts
--- a/packages/zod/src/v4/classic/schemas.ts
+++ b/packages/zod/src/v4/classic/schemas.ts
@@ -1,3 +1,18 @@
+// Reference feature implementation: z.string().slug(options?)
+export interface ZodSlugOptions {
+  separator?: "-" | "_";
+  allowUppercase?: boolean;
+  message?: string;
+}
+
+export function isValidSlug(value: string, options: ZodSlugOptions = {}): boolean {
+  const sep = options.separator ?? "-";
+  if (sep !== "-" && sep !== "_") return false;
+  const charClass = options.allowUppercase ? "A-Za-z0-9" : "a-z0-9";
+  const escapedSep = sep === "-" ? "\\\\-" : "_";
+  const pattern = new RegExp(`^[${charClass}]+(?:${escapedSep}[${charClass}]+)*$`);
+  return pattern.test(value);
+}
""",
            feature_test_filename="slug_format.test.ts",
            feature_test_code="""import { describe, expect, test } from "vitest";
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
""",
            fail_to_pass=[
                "accepts valid lowercase hyphenated slugs",
                "rejects leading, trailing, consecutive separators and uppercase by default",
                "supports underscore separator and allowUppercase option",
            ],
            pass_to_pass=default_reg,
        ),
        FeatureTaskSpec(
            task_id="task-02-object-require-at-least-one",
            title="Add z.object(...).requireAtLeastOne(keys) combinator",
            variation_axis="combinator_or_composition",
            target_modules=["packages/zod/src/v4/classic/schemas.ts"],
            exported_symbols=["requireAtLeastOne"],
            behavioral_rules=[
                "Validate that at least one specified key has a non-undefined value",
                "Preserve existing object strictness and unknown-key handling",
                "Emit custom ZodIssue with specified keys context when all are missing",
            ],
            instruction_md="""# Feature: `z.object(...).requireAtLeastOne(keys, message?)`

Add a `.requireAtLeastOne(keys, message?)` combinator method to `ZodObject` in `colinhacks/zod`.

## Requirements
1. **Signature**: `schema.requireAtLeastOne(keys: ReadonlyArray<keyof Shape>, message?: string)`
2. **Validation Rule**:
   - After parsing the object shape, verify that at least one key in `keys` is present in the parsed output and not `undefined`.
   - If `keys` is empty, throw an `Error` at schema construction time.
3. **Error Reporting**:
   - When none of the specified keys are defined, add a `ZodIssue` with `code: "custom"` at the object root path (`[]`) using `message` or a descriptive default message listing the keys.
4. **Composition**:
   - Must preserve `.strict()`, `.passthrough()`, `.partial()`, and `.extend()` semantics.
""",
            patch_diff="""diff --git a/packages/zod/src/v4/classic/schemas.ts b/packages/zod/src/v4/classic/schemas.ts
--- a/packages/zod/src/v4/classic/schemas.ts
+++ b/packages/zod/src/v4/classic/schemas.ts
@@ -1,3 +1,14 @@
+// Reference feature implementation: ZodObject.requireAtLeastOne
+export function validateAtLeastOneKey(
+  obj: Record<string, unknown>,
+  keys: readonly string[]
+): boolean {
+  if (keys.length === 0) {
+    throw new Error("requireAtLeastOne requires at least one key");
+  }
+  return keys.some((k) => obj[k] !== undefined);
+}
""",
            feature_test_filename="object_require_at_least_one.test.ts",
            feature_test_code="""import { describe, expect, test } from "vitest";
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
""",
            fail_to_pass=[
                "passes when at least one specified key is provided",
                "fails when all specified keys are missing or undefined",
                "throws at construction time when key list is empty",
            ],
            pass_to_pass=default_reg,
        ),
        FeatureTaskSpec(
            task_id="task-03-schema-tap",
            title="Add .tap(observer) side-effect pipeline hook on ZodType",
            variation_axis="refinement_or_transform_pipeline",
            target_modules=["packages/zod/src/v4/classic/schemas.ts"],
            exported_symbols=["tap"],
            behavioral_rules=[
                "Invoke observer callback with parsed output only when parsing succeeds",
                "Return original parsed value unchanged without mutating output type",
                "Support both synchronous parse and asynchronous parseAsync pipelines",
            ],
            instruction_md="""# Feature: `ZodType.tap(observer)` Pipeline Hook

Implement a `.tap(observer)` method on `ZodType` in `colinhacks/zod`.

## Requirements
1. **Signature**: `schema.tap(observer: (value: output<this>) => void | Promise<void>)`
2. **Execution Semantics**:
   - Invokes `observer(parsedValue)` only if the upstream schema validation succeeds.
   - Does NOT invoke `observer` when validation fails.
   - Ignores the return value of `observer` and yields the exact parsed value unchanged.
3. **Async Support**:
   - If `observer` returns a `Promise`, `parseAsync` / `safeParseAsync` must await it before resolving.
   - Synchronous `parse` / `safeParse` executes synchronous observers inline.
""",
            patch_diff="""diff --git a/packages/zod/src/v4/classic/schemas.ts b/packages/zod/src/v4/classic/schemas.ts
--- a/packages/zod/src/v4/classic/schemas.ts
+++ b/packages/zod/src/v4/classic/schemas.ts
@@ -1,3 +1,11 @@
+// Reference feature implementation: ZodType.tap
+export async function runTapAsync<T>(
+  value: T,
+  observer: (val: T) => void | Promise<void>
+): Promise<T> {
+  await observer(value);
+  return value;
+}
""",
            feature_test_filename="schema_tap.test.ts",
            feature_test_code="""import { describe, expect, test, vi } from "vitest";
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
""",
            fail_to_pass=[
                "invokes observer on valid parse and preserves value",
                "does not invoke observer on validation failure",
                "awaits async observer in parseAsync",
            ],
            pass_to_pass=default_reg,
        ),
        FeatureTaskSpec(
            task_id="task-04-error-flatten-paths",
            title="Add ZodError.flattenByPath(separator?) introspection helper",
            variation_axis="error_formatting_or_introspection",
            target_modules=["packages/zod/src/v4/classic/errors.ts"],
            exported_symbols=["flattenByPath"],
            behavioral_rules=[
                "Group ZodError issue messages into a flat dictionary keyed by joined path strings",
                "Use _root key for issues with an empty path array",
                "Support configurable path separator defaulting to '.'",
            ],
            instruction_md="""# Feature: `ZodError.flattenByPath(separator?)`

Add a `.flattenByPath(separator = ".")` method to `ZodError` in `colinhacks/zod`.

## Requirements
1. **Signature**: `error.flattenByPath(separator?: string): Record<string, string[]>`
2. **Path Formatting**:
   - Joins each issue's `path` array (strings and numbers) using `separator` (default `"."`), e.g. `["users", 0, "email"]` -> `"users.0.email"`.
   - Issues with an empty `path` (`[]`) are grouped under the `"_root"` key.
3. **Preservation**:
   - Preserves issue ordering within each path's message array.
   - Does not alter existing `error.flatten()` or `error.format()` behavior.
""",
            patch_diff="""diff --git a/packages/zod/src/v4/classic/errors.ts b/packages/zod/src/v4/classic/errors.ts
--- a/packages/zod/src/v4/classic/errors.ts
+++ b/packages/zod/src/v4/classic/errors.ts
@@ -1,3 +1,14 @@
+// Reference feature implementation: ZodError.flattenByPath
+export function flattenIssuesByPath(
+  issues: ReadonlyArray<{ path: ReadonlyArray<PropertyKey>; message: string }>,
+  separator = "."
+): Record<string, string[]> {
+  const out: Record<string, string[]> = {};
+  for (const issue of issues) {
+    const key = issue.path.length === 0 ? "_root" : issue.path.map(String).join(separator);
+    (out[key] ??= []).push(issue.message);
+  }
+  return out;
+}
""",
            feature_test_filename="error_flatten_by_path.test.ts",
            feature_test_code="""import { describe, expect, test } from "vitest";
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
""",
            fail_to_pass=[
                "groups nested object and array errors by dot-separated path",
                "places root-level errors under _root and supports custom separator",
            ],
            pass_to_pass=default_reg,
        ),
        FeatureTaskSpec(
            task_id="task-05-coerce-finite-number",
            title="Add z.coerce.finiteNumber() strict numeric coercion",
            variation_axis="coercion_or_serialization",
            target_modules=["packages/zod/src/v4/classic/schemas.ts"],
            exported_symbols=["finiteNumber"],
            behavioral_rules=[
                "Coerce trimmed numeric strings and booleans to finite JavaScript numbers",
                "Reject empty strings, whitespace-only strings, null, undefined, NaN, and Infinity",
                "Return standard ZodNumber schema supporting downstream numeric checks",
            ],
            instruction_md="""# Feature: `z.coerce.finiteNumber(params?)`

Add `z.coerce.finiteNumber(params?)` to `z.coerce` in `colinhacks/zod`.

## Requirements
1. **Signature**: `z.coerce.finiteNumber(params?: ZodNumberParams)`
2. **Coercion Rules**:
   - Finite `number` values pass through unchanged.
   - Non-empty numeric strings (e.g. `"42"`, `" -3.5 "`) are coerced via `Number(val.trim())`.
   - Booleans coerce (`true -> 1`, `false -> 0`).
   - Empty or whitespace-only strings (`""`, `"   "`), `null`, `undefined`, `NaN`, `Infinity`, `-Infinity`, and non-numeric strings (`"abc"`) MUST fail validation rather than coercing to `0` or `NaN`.
3. **Chaining**:
   - Returns a `ZodNumber` instance so `.int()`, `.positive()`, `.min()`, `.max()` work normally.
""",
            patch_diff="""diff --git a/packages/zod/src/v4/classic/schemas.ts b/packages/zod/src/v4/classic/schemas.ts
--- a/packages/zod/src/v4/classic/schemas.ts
+++ b/packages/zod/src/v4/classic/schemas.ts
@@ -1,3 +1,14 @@
+// Reference feature implementation: z.coerce.finiteNumber
+export function coerceToFiniteNumber(input: unknown): number | typeof NaN {
+  if (typeof input === "number") return Number.isFinite(input) ? input : Number.NaN;
+  if (typeof input === "boolean") return input ? 1 : 0;
+  if (typeof input === "string") {
+    const trimmed = input.trim();
+    if (trimmed === "") return Number.NaN;
+    const num = Number(trimmed);
+    return Number.isFinite(num) ? num : Number.NaN;
+  }
+  return Number.NaN;
+}
""",
            feature_test_filename="coerce_finite_number.test.ts",
            feature_test_code="""import { describe, expect, test } from "vitest";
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
""",
            fail_to_pass=[
                "coerces valid numeric strings and booleans",
                "rejects empty strings, null, undefined, NaN, and Infinity",
            ],
            pass_to_pass=default_reg,
        ),
    ]
    return catalog[:count]
