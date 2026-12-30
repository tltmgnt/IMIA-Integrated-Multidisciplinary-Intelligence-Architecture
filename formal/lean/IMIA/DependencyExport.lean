import Lean
open Lean Elab Command

namespace IMIA.DependencyExport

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

-- Return visited declarations, axiom declarations, and unresolved names.
-- Unresolved entries are explicit so downstream auditors can fail closed.
partial def walkClosure (env : Environment) :
    List Name → List Name → List Name → List Name → List Name × List Name × List Name
  | [], seen, axioms, unresolved => (seen, axioms, unresolved)
  | name :: pending, seen, axioms, unresolved =>
      if name ∈ seen then
        walkClosure env pending seen axioms unresolved
      else
        let seen := seen ++ [name]
        match env.find? name with
        | none => walkClosure env pending seen axioms (unresolved ++ [name])
        | some info =>
            let axioms := if isAxiom info then axioms ++ [name] else axioms
            walkClosure env (pending ++ declarationDependencies info) seen axioms unresolved

def transitiveDependencies (env : Environment) (root : Name) (direct : List Name) :
    List Name × List Name × List Name :=
  let (visited, axioms, unresolved) := walkClosure env direct [root] [] []
  (visited.filter (· != root), axioms, unresolved)

elab "#imia_deps " n:ident : command => do
  let name := n.getId
  let env ← getEnv
  let some info := env.find? name | throwError "unknown declaration {name}"
  let deps := declarationDependencies info
  let (closure, axioms, unresolved) := transitiveDependencies env name deps
  -- Lean records the originating module for imported declarations. For a
  -- declaration in the module currently being compiled, use mainModule.
  let moduleName := match env.getModuleIdxFor? name with
    | some modIdx => env.allImportedModuleNames[modIdx.toNat]?.getD env.header.mainModule
    | none => env.header.mainModule
  let some ranges ← Lean.findDeclarationRanges? name
    | throwError "declaration source range unavailable for {name}"
  let sourceRange := Json.mkObj [
    ("start", toJson ranges.range.pos),
    ("end", toJson ranges.range.endPos),
    ("selection_start", toJson ranges.selectionRange.pos),
    ("selection_end", toJson ranges.selectionRange.endPos)]
  let declarationType ← liftTermElabM none do
    ppExpr info.type
  let json := Json.mkObj [
    ("schema", toJson "imia.lean.dependency-closure.v2"),
    ("declaration", toJson name.toString),
    ("type", toJson declarationType.toString),
    ("module", toJson moduleName.toString),
    ("source_range", sourceRange),
    ("value_available", toJson (info.value? (allowOpaque := true)).isSome),
    ("declaration_is_axiom", toJson (isAxiom info)),
    ("dependencies", toJson (deps.map Name.toString)),
    ("transitive_dependencies", toJson (closure.map Name.toString)),
    ("axioms", toJson (axioms.map Name.toString)),
    ("unresolved_dependencies", toJson (unresolved.map Name.toString))]
  logInfo m!"IMIA_DEPS {json.compress}"

end IMIA.DependencyExport
