# Feature: `z.coerce.finiteNumber(params?)`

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
