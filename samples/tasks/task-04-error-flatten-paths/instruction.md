# Feature: `ZodError.flattenByPath(separator?)`

Add a `.flattenByPath(separator = ".")` method to `ZodError` in `colinhacks/zod`.

## Requirements
1. **Signature**: `error.flattenByPath(separator?: string): Record<string, string[]>`
2. **Path Formatting**:
   - Joins each issue's `path` array (strings and numbers) using `separator` (default `"."`), e.g. `["users", 0, "email"]` -> `"users.0.email"`.
   - Issues with an empty `path` (`[]`) are grouped under the `"_root"` key.
3. **Preservation**:
   - Preserves issue ordering within each path's message array.
   - Does not alter existing `error.flatten()` or `error.format()` behavior.
