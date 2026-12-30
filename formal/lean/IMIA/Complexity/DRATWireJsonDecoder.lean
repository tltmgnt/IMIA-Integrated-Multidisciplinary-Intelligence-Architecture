import Lean
import IMIA.Complexity.DRATWireRecordBridge

open Lean
namespace IMIA.Complexity.DRAT

/-!
# R25-23 executable JSON-byte to bounded Lean record adapter

This executable consumes the exact shared JSON bytes emitted by the Rust
Serde fixture test. It strictly decodes the versioned three-field record
shape, then applies the existing signed-i64 and DIMACS-bounded Lean adapter.
It is a parser/representation conformance slice, not a proof that every Rust
parser execution refines the abstract DRAT transition system.
-/

/-- The Rust wire contract serializes usize source lines. The CI target is
64-bit; reject values that cannot be represented by that wire field. -/
def maxWireSourceLine : Nat := 18446744073709551615

/-- Decode the exact Rust enum spelling. Unknown tags fail closed. -/
def decodeJsonWireKind (json : Json) : Except String WireRecordKind := do
  let tag ← json.getStr?
  match tag with
  | "Add" => pure .Add
  | "Delete" => pure .Delete
  | _ => throw s!"unsupported DRAT record kind: {tag}"

/-- Decode one JSON object with exactly the Rust Serde fields:
kind, clause, and line. Unknown/missing fields, non-integral literals,
non-natural source lines, and zero source lines are rejected. -/
def decodeJsonWireRecord (json : Json) : Except String WireDRATRecord := do
  let fields ← json.getObj?
  if fields.size != 3 then
    throw "DRAT record must contain exactly kind, clause, and line"
  let kindJson ← json.getObjVal? "kind"
  let clauseJson ← json.getObjVal? "clause"
  let lineJson ← json.getObjVal? "line"
  let kind ← decodeJsonWireKind kindJson
  let clauseValues ← clauseJson.getArr?
  let clause ← clauseValues.toList.mapM (fun value => value.getInt?)
  let line ← lineJson.getNat?
  if line == 0 then
    throw "DRAT source line must be positive"
  if line > maxWireSourceLine then
    throw "DRAT source line exceeds the 64-bit Rust usize wire range"
  pure { kind := kind, clause := clause, line := line }

/-- Decode an ordered JSON array; a single malformed record rejects all. -/
def decodeJsonWireRecords (json : Json) : Except String (List WireDRATRecord) := do
  let records ← json.getArr?
  records.toList.mapM decodeJsonWireRecord

/-- JSON integer tokens must use the integer lexical form. Lean's JsonNumber
normalizes positive exponents (for example, 1e1) into integral mantissas;
the Rust Serde i64/usize contract distinguishes those tokens from integer
syntax. Scan outside JSON strings before parsing so exponent/fraction syntax
cannot be normalized into an accepted integer. -/
def isJsonDigit (character : Char) : Bool :=
  '0' <= character && character <= '9'

def isJsonNumberTokenChar (character : Char) : Bool :=
  isJsonDigit character || character == '-' || character == '+' ||
    character == '.' || character == 'e' || character == 'E'

partial def hasNonIntegerJsonNumberSyntax : List Char → Bool → Bool → Bool
  | [], _, _ => false
  | character :: rest, true, escaped =>
      if escaped then
        hasNonIntegerJsonNumberSyntax rest true false
      else if character == Char.ofNat 92 then
        hasNonIntegerJsonNumberSyntax rest true true
      else if character == '"' then
        hasNonIntegerJsonNumberSyntax rest false false
      else
        hasNonIntegerJsonNumberSyntax rest true false
  | character :: rest, false, _ =>
      if character == '"' then
        hasNonIntegerJsonNumberSyntax rest true false
      else if character == '-' || isJsonDigit character then
        let token := (character :: rest).takeWhile isJsonNumberTokenChar
        let remaining := (character :: rest).drop token.length
        token.any (fun digit => digit == '.' || digit == 'e' || digit == 'E') ||
          hasNonIntegerJsonNumberSyntax remaining false false
      else
        hasNonIntegerJsonNumberSyntax rest false false

/-- Lean's Json object representation normalizes duplicate keys. The
versioned DRAT wire profile must instead reject duplicate occurrences before
that information is lost. This conservative lexical guard is safe for this
schema: accepted record values contain no field-name string tokens. -/
def hasDuplicateKnownWireField (input : String) (field : String) : Bool :=
  (input.splitOn "}").any fun objectText =>
    (objectText.splitOn ("\"" ++ field ++ "\"")).length > 2

def hasDuplicateWireFieldKeys (input : String) : Bool :=
  hasDuplicateKnownWireField input "kind" ||
  hasDuplicateKnownWireField input "clause" ||
  hasDuplicateKnownWireField input "line"

/-- Parse JSON bytes and then apply the existing bounded Lean record decoder.
The DIMACS variable count is explicit and cannot be inferred from the payload. -/
def decodeJsonWireRecordsWithin (variableCount : Nat) (input : String) :
    Except String (List ConcreteDRATRecord) := do
  if hasDuplicateWireFieldKeys input then
    throw "DRAT record contains a duplicate field key"
  if hasNonIntegerJsonNumberSyntax input.toList false false then
    throw "DRAT integer fields must use integer JSON number syntax"
  let json ← Json.parse input
  let records ← decodeJsonWireRecords json
  match decodeWireRecordsWithin variableCount records with
  | some decoded => pure decoded
  | none => throw "DRAT record sequence violates the signed-i64 or DIMACS variable bound"

/-- True only when the entire JSON-byte input fails the strict bounded adapter. -/
def rejectsJsonAtBound (input : String) : Bool :=
  match decodeJsonWireRecordsWithin 3 input with
  | .error _ => true
  | .ok _ => false

/-- Malformed and adversarial cases for the JSON-byte boundary. -/
def invalidJsonCases : List String :=
  [ "{}"
  , "null"
  , "{"
  , "[{\"kind\":\"Add\",\"clause\":[1]}]"
  , "[{\"kind\":\"Add\",\"clause\":[1],\"line\":1,\"extra\":true}]"
  , "[{\"kind\":\"add\",\"clause\":[1],\"line\":1}]"
  , "[{\"kind\":\"Unknown\",\"clause\":[1],\"line\":1}]"
  , "[{\"kind\":1,\"clause\":[1],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":\"1\",\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[1.0],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[1e0],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[1e1],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[1e-1],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[0],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[4],\"line\":1}]"
  , "[{\"kind\":\"Delete\",\"clause\":[-4],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[-9223372036854775808],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[9223372036854775808],\"line\":1}]"
  , "[{\"kind\":\"Add\",\"clause\":[1],\"line\":0}]"
  , "[{\"kind\":\"Add\",\"clause\":[1],\"line\":-1}]"
  , "[{\"kind\":\"Add\",\"clause\":[1],\"line\":1.0}]"
  , "[{\"kind\":\"Add\",\"clause\":[1],\"line\":18446744073709551616}]"
  , "[{\"kind\":\"Add\",\"kind\":\"Delete\",\"clause\":[1],\"line\":1}]"
  ]

/-- The shared positive fixture must preserve all fields and order after
actual JSON parsing and DIMACS-bounded Lean conversion. -/
def matchesSharedFixture (records : List ConcreteDRATRecord) : Bool :=
  decide (records.map ConcreteDRATRecord.kind =
    [.add, .removeActive, .add, .removeActive, .add, .add]) &&
  decide (records.map ConcreteDRATRecord.sourceLine = [2, 3, 4, 5, 6, 7]) &&
  decide (records.map ConcreteDRATRecord.clause =
    [ [ { varId := 0, positive := true }, { varId := 1, positive := false } ]
    , [ { varId := 1, positive := true } ]
    , []
    , []
    , [ { varId := 2, positive := false }, { varId := 0, positive := true } ]
    , [ { varId := 1, positive := true } ]
    ])

/-- Validate one R25-24 case against the bounded JSON-byte decoder. -/
def checkDifferentialCase (entry : Json) : Except String Unit := do
  let idJson ← entry.getObjVal? "id"
  let id ← idJson.getStr?
  let inputJson ← entry.getObjVal? "input"
  let input ← inputJson.getStr?
  let expectedJson ← entry.getObjVal? "expected"
  let expected ← expectedJson.getStr?
  let variablesJson ← entry.getObjVal? "variable_count"
  let variableCount ← variablesJson.getNat?
  let accepted ←
    match decodeJsonWireRecordsWithin variableCount input with
    | .ok _ => pure true
    | .error _ => pure false
  let shouldAccept := expected == "accept"
  if expected != "accept" && expected != "reject" then
    throw s!"{id}: invalid expected verdict {expected}"
  if accepted != shouldAccept then
    throw s!"{id}: Lean disagrees with shared expected verdict (expected {expected})"

/-- Identify the corpus envelope without confusing it with the positive record
fixture, whose objects have kind/clause/line fields rather than id/input. -/
def isDifferentialCorpus (json : Json) : Bool :=
  match json.getArr? with
  | .error _ => false
  | .ok entries =>
      match entries[0]? with
      | none => false
      | some entry =>
          match entry.getObjVal? "id" with
          | .ok _ => true
          | .error _ => false

/-- Execute every shared differential case and fail closed on a mismatch. -/
def runDifferentialCorpus (json : Json) : IO Unit := do
  let entries ←
    match json.getArr? with
    | .ok values => pure values
    | .error error => throw <| IO.userError s!"differential corpus must be an array: {error}"
  for entry in entries do
    match checkDifferentialCase entry with
    | .ok () => pure ()
    | .error error => throw <| IO.userError error
  IO.println s!"R25-24 PASS: {entries.size} Lean differential cases"

end IMIA.Complexity.DRAT

/-- Executable entry point used by the cross-language CI bridge. -/
def main : IO Unit := do
  let stdin ← IO.getStdin
  let input ← stdin.readToEnd
  let parsed ←
    match Json.parse input with
    | .ok value => pure value
    | .error error => throw <| IO.userError s!"invalid JSON input: {error}"
  if IMIA.Complexity.DRAT.isDifferentialCorpus parsed then
    IMIA.Complexity.DRAT.runDifferentialCorpus parsed
  else
    match IMIA.Complexity.DRAT.decodeJsonWireRecordsWithin 3 input with
    | .error error =>
        throw <| IO.userError s!"shared DRAT JSON fixture rejected: {error}"
    | .ok records =>
        if !IMIA.Complexity.DRAT.matchesSharedFixture records then
          throw <| IO.userError "shared DRAT JSON fixture changed operation, literal, or line order"
        if !IMIA.Complexity.DRAT.invalidJsonCases.all IMIA.Complexity.DRAT.rejectsJsonAtBound then
          throw <| IO.userError "one or more malformed JSON boundary cases were accepted"
        match IMIA.Complexity.DRAT.decodeJsonWireRecordsWithin 0 "[]" with
        | .ok [] => pure ()
        | _ => throw <| IO.userError "empty record array must decode at variable bound zero"
        IO.println "R25-23 PASS: shared JSON bytes parsed; six bounded records and 23 rejection cases checked"
