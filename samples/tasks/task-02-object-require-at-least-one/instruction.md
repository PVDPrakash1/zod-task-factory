# Feature: `z.object(...).requireAtLeastOne(keys, message?)`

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
