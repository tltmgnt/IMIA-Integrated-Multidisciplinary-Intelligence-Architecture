import Lean
open Lean Elab Command Meta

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

def declarationModule (env : Environment) (name : Name) : Name :=
  match env.getModuleIdxFor? name with
  | some modIdx => env.allImportedModuleNames[modIdx.toNat]?.getD env.header.mainModule
  | none => env.header.mainModule

def makeRecord (env : Environment) (name : Name) (info : ConstantInfo)
    (moduleName : Name) (ranges : Lean.DeclarationRanges) (typeText : String) : Json := Id.run do
  let deps := declarationDependencies info
  let (closure, axioms, unresolved) := transitiveDependencies env name deps
  let sourceRange := Json.mkObj [
    ("start", toJson ranges.range.pos),
    ("end", toJson ranges.range.endPos),
    ("selection_start", toJson ranges.selectionRange.pos),
    ("selection_end", toJson ranges.selectionRange.endPos)]
  return Json.mkObj [
    ("schema", toJson "imia.lean.dependency-closure.v2"),
    ("declaration", toJson name.toString),
    ("type", toJson typeText),
    ("module", toJson moduleName.toString),
    ("source_range", sourceRange),
    ("value_available", toJson (info.value? (allowOpaque := true)).isSome),
    ("declaration_is_axiom", toJson (isAxiom info)),
    ("dependencies", toJson (deps.map Name.toString)),
    ("transitive_dependencies", toJson (closure.map Name.toString)),
    ("axioms", toJson (axioms.map Name.toString)),
    ("unresolved_dependencies", toJson (unresolved.map Name.toString))]

elab "#imia_deps " n:ident : command => do
  let name := n.getId
  let env ← getEnv
  let some info := env.find? name | throwError "unknown declaration {name}"
  let moduleName := declarationModule env name
  let some ranges ← Lean.findDeclarationRanges? name
    | throwError "declaration source range unavailable for {name}"
  let declarationType ← liftTermElabM do ppExpr info.type
  let json := makeRecord env name info moduleName ranges declarationType.pretty
  logInfo m!"IMIA_DEPS {json.compress}"

/--
Export every source-located declaration from the IMIA aggregate import graph.
The scope summary makes declarations without Lean source-range metadata
explicit; they are not silently treated as audited declarations.
-/
elab "#imia_deps_all" : command => do
  let env ← getEnv
  let mut modules : Array String := #[]
  let mut records : Array Json := #[]
  let mut skippedDeclarations : Array Json := #[]
  let mut candidateCount := 0
  for (name, info) in env.constants.toList do
    let moduleName := declarationModule env name
    let moduleText := moduleName.toString
    let inImiaScope := moduleText == "IMIA" || "IMIA.".isPrefixOf moduleText
    let isExporter := moduleText == "IMIA.DependencyExport"
    let isAuditDriver := moduleText == "IMIA.E14RepositoryAudit"
    if inImiaScope && !isExporter && !isAuditDriver then
      candidateCount := candidateCount + 1
      if !modules.contains moduleText then
        modules := modules.push moduleText
      match ← Lean.findDeclarationRanges? name with
      | none =>
          skippedDeclarations := skippedDeclarations.push (Json.mkObj [
            ("declaration", toJson name.toString),
            ("module", toJson moduleText),
            ("exclusion_reason", toJson "LEAN_SOURCE_RANGE_UNAVAILABLE")])
      | some ranges =>
          let declarationType ← liftTermElabM do ppExpr info.type
          records := records.push (makeRecord env name info moduleName ranges declarationType.pretty)
  let sortedModules := modules.toList.mergeSort (· ≤ ·)
  let importedModules := env.allImportedModuleNames.toList.map Name.toString
    |>.filter (fun moduleText => moduleText == "IMIA" || "IMIA.".isPrefixOf moduleText)
    |>.mergeSort (· ≤ ·)
  for record in records do
    logInfo m!"IMIA_DEPS {record.compress}"
  let summary := Json.mkObj [
    ("schema", toJson "imia.lean.declaration-scope.v1"),
    ("scope", toJson "IMIA aggregate import graph"),
    ("candidate_declarations", toJson candidateCount),
    ("exported_declarations", toJson records.size),
    ("skipped_without_source_range", toJson skippedDeclarations.size),
    ("skipped_declarations", toJson skippedDeclarations),
    ("modules", toJson sortedModules),
    ("imported_modules", toJson importedModules)]
  logInfo m!"IMIA_SCOPE {summary.compress}"

end IMIA.DependencyExport
