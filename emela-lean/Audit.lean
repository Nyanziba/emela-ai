import Lean
import Emela

/-! Check all theorem declarations in the library, including generated
ones. The registry must point to actual theorem declarations. -/
open Lean Elab Command

def projectDecl (env : Environment) (n : Name) : Bool :=
  if (`Emela).isPrefixOf n then true else
  match env.getModuleIdxFor? n with
  | some mod => (`Emela).isPrefixOf env.header.moduleNames[mod.toNat]!
  | none => false

run_cmd do
  let env ← getEnv
  let mut edges : Array Json := #[]
  let permitted : List Name := [`propext, `Classical.choice, `Quot.sound]
  let mut used : List Name := []
  let mut checked : Nat := 0
  for (name, ci) in env.constants.toList do
    unless projectDecl env name do continue
    let refs := ci.getUsedConstantsAsSet.toList.filter (projectDecl env)
    edges := edges.push (toJson (name.toString, refs.map Name.toString))
    if let .axiomInfo _ := ci then
      throwError m!"Declared axiom {name}"
    unless ci.isTheorem do continue
    checked := checked + 1
    for dep in ← Lean.collectAxioms name do
      unless permitted.contains dep do
        throwError m!"Unexpected dependency {dep} in {name}"
      unless used.contains dep do used := dep :: used
  let registered := (← IO.FS.readFile "docs/theorems.txt").splitOn "\n"
  let mut found : Nat := 0
  for line in registered do
    if line.isEmpty then continue
    let n := line.toName
    let some decl := env.find? n | throwError m!"Unknown theorem {n}"
    unless (`Emela).isPrefixOf n && decl.isTheorem do
      throwError m!"Not a project theorem {n}"
    found := found + 1
  if checked == 0 || found == 0 then throwError "Empty theorem audit"
  if let some path ← IO.getEnv "EMELA_LEAN_GRAPH" then
    IO.FS.writeFile path (Json.arr edges).compress
  logInfo m!"Audit passed for {found} registered theorems ({checked} including generated). Dependencies {used}"

#print axioms Emela.Folding.signed_pipeline
#print axioms Emela.Rows.sound
#print axioms Emela.Search.safe_iff
#print axioms Emela.SearchLimit.clamp
#print axioms Emela.SearchLimit.missed_family
#print axioms Emela.SearchLimit.safe_iff
#print axioms Emela.SearchRun.logarithmic
#print axioms Emela.SearchRun.all_targets
#print axioms Emela.Search.overflow_counterexample
#print axioms Emela.Search.candidate_correct
#print axioms Emela.Queue.fifo
#print axioms Emela.StableSort.stable_sort
#print axioms Emela.Tail.loop_correct
#print axioms Emela.Pratt.accepted_iff
#print axioms Emela.Pipeline.from_syntax
#print axioms Emela.Pipeline.to_syntax
#print axioms Emela.Rounding.truncation
#print axioms Emela.Versions.finite_iff
#print axioms Emela.Ranges.optimized_sound
#print axioms Emela.Bounds.pipeline
#print axioms Emela.Counters.iterations
#print axioms Emela.Counters.guarded_load
#print axioms Emela.Matching.redundant_iff
#print axioms Emela.Matrix.total
#print axioms Emela.ListPatterns.all_lists
#print axioms Emela.Scalars.byte_gap
#print axioms Emela.Features.stable_or_missing
#print axioms Emela.Features.markup_unavailable
#print axioms Emela.LayoutCache.bounds
#print axioms Emela.LayoutCache.newlines
#print axioms Emela.LayoutCache.skipped_bound
#print axioms Emela.DiagnosticCodes.markup_codes
#print axioms Emela.Numerals.accepts
#print axioms Emela.IndexExpr.array_match
#print axioms Emela.IntegerVars.order_sensitive
#print axioms Emela.IntegerVars.no_duplicates
#print axioms Emela.Unions.decision
#print axioms Emela.Layout.correct
#print axioms Emela.Checked.agrees
#print axioms Emela.CheckedIndex.safe_value
#print axioms Emela.Source.extract_bytes
#print axioms Emela.TextExpr.array_match
#print axioms Emela.Positions.token_location
#print axioms Emela.Positions.offset_roundtrip
#print axioms Emela.DiagnosticCodes.difference
#print axioms Emela.ManifestCheck.code_matches
#print axioms Emela.ManifestCheck.changed_exactly_on_duplicates
#print axioms Emela.HiddenExamples.preserves_empty
#print axioms Emela.BindingCheck.changed_iff
#print axioms Emela.IntSpelling.exact_range
#print axioms Emela.BindingCheck.all_occurrences
#print axioms Emela.OrderedPredicates.first_stop
#print axioms Emela.Structural.typed_self
#print axioms Emela.Structural.omitted_flag_iff
#print axioms Emela.Transitions.no_single_minor
