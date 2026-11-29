# Feature: `ZodType.tap(observer)` Pipeline Hook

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
