# Feature: `z.string().slug(options?)` Format Validator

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
