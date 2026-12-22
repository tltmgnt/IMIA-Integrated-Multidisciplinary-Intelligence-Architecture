import Lean
open Lean Elab Command

namespace IMIA.DependencyExport

-- Collect constants in a declaration's type and (when available) value.
partial def constants : Expr → List Name
  | .const n _ => [n]
  | .app f a => constants f ++ constants a
  | .lam _ t b _ => constants t ++ constants b
  | .forallE _ t b _ => constants t ++ constants b
  | .letE _ t v b _ => constants t ++ constants v ++ constants b
  | .mdata _ e => constants e
  | .proj n _ e => n :: constants e
  | _ => []

-- The caller supplies an exact fully qualified declaration name.
elab "#imia_deps " n:ident : command => do
  let name := n.getId
  let env ← getEnv
  let some info := env.find? name | throwError "unknown declaration {name}"
  let typeDeps := (constants info.type).eraseDups
  let value := info.value? (allowOpaque := true)
  let valueDeps := (value.map constants).getD []
  let deps := (typeDeps ++ valueDeps).eraseDups
  let json := Json.mkObj [
    ("schema", toJson "imia.lean.direct-dependencies.v1"),
    ("declaration", toJson name.toString),
    ("value_available", toJson value.isSome),
    ("dependencies", toJson (deps.map Name.toString))]
  logInfo m!"IMIA_DEPS {json.compress}"

end IMIA.DependencyExport
