import Lean
import IMIA.Complexity.DRATWireJsonDecoder

open Lean

namespace IMIA.Complexity.DRAT

def checkDifferentialCase (entry : Json) : Except String Unit := do
  let fields ← entry.getObj?
  let idJson ← fields.get? "id"
  let id ← idJson.getStr?
  let inputJson ← fields.get? "input"
  let input ← inputJson.getStr?
  let expectedJson ← fields.get? "expected"
  let expected ← expectedJson.getStr?
  let variablesJson ← fields.get? "variable_count"
  let variables ← variablesJson.getNat?
  let accepted ←
    match decodeJsonWireRecordsWithin variables input with
    | .ok _ => pure true
    | .error _ => pure false
  let shouldAccept := expected == "accept"
  if expected != "accept" && expected != "reject" then
    throw s!"{id}: invalid expected verdict {expected}"
  if accepted != shouldAccept then
    throw s!"{id}: Lean disagrees with shared expected verdict (expected {expected})"

end IMIA.Complexity.DRAT

def main : IO Unit := do
  let stdin ← IO.getStdin
  let input ← stdin.readToEnd
  let json ←
    match Json.parse input with
    | .ok value => pure value
    | .error error => throw <| IO.userError s!"invalid differential corpus JSON: {error}"
  let entries ←
    match json.getArr? with
    | .ok values => pure values
    | .error error => throw <| IO.userError s!"differential corpus must be an array: {error}"
  for entry in entries do
    match IMIA.Complexity.DRAT.checkDifferentialCase entry with
    | .ok () => pure ()
    | .error error => throw <| IO.userError error
  IO.println s!"R25-24 PASS: {entries.size} shared Rust/Lean differential cases"
