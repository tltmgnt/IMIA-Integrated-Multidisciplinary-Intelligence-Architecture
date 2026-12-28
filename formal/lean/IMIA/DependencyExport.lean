import Lean
open Lean Elab Command

namespace IMIA.DependencyExport

-- Collect constants in an expression. This is a syntactic dependency scan;
-- the closure below follows the resulting environment declarations.
partial def constants : Expr → List Name
  | .const n _ => [n]
  | .app f a => constants f ++ constants a
  | .lam _ t b _ => constants t ++ constants b
  | .forallE _ t b _ => constants t ++ constants b
  | .letE _ t v b _ => constants t ++ constants v ++ constants b
  | .mdata _ e => constants e
  | .proj n _ e => n :: constants e
  | _ => []

def declarationDependencies (info : ConstantInfo) : List Name :=
  let typeDeps := constants info.type
  let valueDeps := (info.value? (allowOpaque := true)).map constants |>.getD []
  (typeDeps ++ valueDeps).eraseDups

def isAxiom : ConstantInfo → Bool
  | .axiomInfo _ => true
  | _ => false

-- Walk the environment graph, terminating on recursive definitions by keeping
-- an explicit visited set. Missing environment entries are not silently
-- interpreted as an empty proof: they are retained in the dependency list.
partial def walkClosure (env : Environment) :
    List Name → List Name → List Name → List Name × List Name
  | [], seen, axioms => (seen, axioms)
  | name :: pending, seen, axioms =>
      if name ∈ seen then
        walkClosure env pending seen axioms
      else
        let seen := seen ++ [name]
        match env.find? name with
        | none => walkClosure env pending seen axioms
        | some info =>
            let axioms := if isAxiom info then axioms ++ [name] else axioms
            walkClosure env (pending ++ declarationDependencies info) seen axioms

def transitiveDependencies (env : Environment) (root : Name) (direct : List Name) :
    List Name × List Name :=
  let (visited, axioms) := walkClosure env direct [root] []
  (visited.filter (· != root), axioms)

-- The caller supplies an exact fully qualified declaration name.
elab "#imia_deps " n:ident : command => do
  let name := n.getId
  let env ← getEnv
  let some info := env.find? name | throwError "unknown declaration {name}"
  let deps := declarationDependencies info
  let (closure, axioms) := transitiveDependencies env name deps
  let json := Json.mkObj [
    ("schema", toJson "imia.lean.dependency-closure.v1"),
    ("declaration", toJson name.toString),
    ("value_available", toJson (info.value? (allowOpaque := true)).isSome),
    ("declaration_is_axiom", toJson (isAxiom info)),
    ("dependencies", toJson (deps.map Name.toString)),
    ("transitive_dependencies", toJson (closure.map Name.toString)),
    ("axioms", toJson (axioms.map Name.toString))]
  logInfo m!"IMIA_DEPS {json.compress}"

end IMIA.DependencyExport
