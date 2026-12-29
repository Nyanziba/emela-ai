import Emela.DiagnosticRules

/-! [diag], [diag.bands] and [diag.list]. The registry is the union of
emela_syntax::DiagnosticCode and emela_driver::code. It describes the
names exported by those modules, not the reachability of the diagnostics. -/
namespace Emela.DiagnosticCodes
open DiagnosticRules
set_option maxRecDepth 6000
set_option maxHeartbeats 1200000

def warning (n : Nat) := decide (10000 ≤ n)

def allowed (n : Nat) : Bool :=
  decide (n < 20000 ∧ 0 < n % 100) && subjects.contains ((n % 10000) / 100)

def rising : Nat → List Nat → Bool
  | _, [] => true
  | low, x :: xs => decide (low < x) && rising x xs

theorem rising_iff (low : Nat) (ns : List Nat) :
    rising low ns = true ↔ (∀ n ∈ ns, low < n) ∧ ns.Pairwise (· < ·) := by
  induction ns generalizing low with
  | nil => simp [rising]
  | cons x xs ih =>
    simp only [rising, Bool.and_eq_true, decide_eq_true_eq, ih, List.pairwise_cons,
      List.forall_mem_cons]
    grind

theorem no_repeats : official.Nodup := by
  have sorted := ((rising_iff 0 official).mp (by decide)).2
  exact List.Pairwise.imp (fun lt => Nat.ne_of_lt lt) sorted

theorem number_ranges (c : Nat) (h : c ∈ official) :
    c < 20000 ∧ 0 < c % 100 ∧ (c % 10000) / 100 ∈ subjects := by
  have valid : official.all allowed = true := by decide
  have := List.all_eq_true.mp valid c h
  simpa [allowed, and_assoc] using this

theorem stage (c : Nat) (h : c ∈ official) :
    let d := (c % 10000) / 1000
    (1 ≤ d ∧ d ≤ 5) ∨ d = 9 := by
  have all : subjects.all (fun n => decide ((10 ≤ n ∧ n < 60) ∨ 90 ≤ n ∧ n < 100)) = true := by decide
  have part := List.all_eq_true.mp all _ (number_ranges c h).2.2
  simp only [decide_eq_true_eq] at part
  omega

def absent : List Nat := [1406, 1501, 1502, 1503, 3206, 3207, 4004, 4305, 14101, 19001]

def reused : List Nat := [1101, 1109, 1111, 1213]

theorem cardinalities :
    official.length = 214 ∧ registry.length = 204 ∧ bindings.length = 208 ∧
      (bindings.filter (·.2.isSome)).length = 50 := by decide

def put (c : Nat) : List Nat → List Nat
  | [] => [c]
  | x :: tail => if c ≤ x then c :: x :: tail else x :: put c tail

theorem put_perm (c : Nat) (ns : List Nat) : (put c ns).Perm (c :: ns) := by
  induction ns with
  | nil => exact .refl _
  | cons x tail ih =>
    rw [put]
    split
    · exact .refl _
    · exact (ih.cons x).trans (.swap c x tail)

theorem combined (xs ys : List Nat) : (ys.foldr put xs).Perm (xs ++ ys) := by
  apply List.Perm.trans _ List.perm_append_comm
  induction ys with
  | nil => exact .refl _
  | cons y ys ih =>
    exact (put_perm y _).trans (ih.cons y)

theorem mem_combined {xs ys : List Nat} {n : Nat} :
    n ∈ ys.foldr put xs ↔ n ∈ xs ∨ n ∈ ys :=
  (combined xs ys).mem_iff.trans List.mem_append

theorem union_table : official = absent.foldr put registry := by decide

theorem alias_table :
    bindings.map Prod.fst = reused.foldr put registry := by decide

theorem syntax_warning (n : Nat) (w : Bool) (member : (n, some w) ∈ bindings) :
    w = warning n := by
  let correct := fun p : Nat × Option Bool => p.2.all (· == warning p.1)
  have good : bindings.all correct = true := by decide
  simpa [correct] using List.all_eq_true.mp good _ member

theorem separated : (registry ++ absent).Nodup := by
  have all := no_repeats
  rw [union_table] at all
  exact (combined _ _).nodup_iff.mp all

theorem entry_iff (n : Nat) : n ∈ registry ↔ ∃ w, (n, w) ∈ bindings := by
  have eq : n ∈ bindings.map Prod.fst ↔ n ∈ registry ∨ n ∈ reused := by
    rw [alias_table, mem_combined]
  have included : reused.all (fun code => registry.contains code) = true := by decide
  have subset : n ∈ reused → n ∈ registry := fun h => by
    simpa using List.all_eq_true.mp included _ h
  rw [← or_iff_left_of_imp subset, ← eq, List.mem_map]
  constructor
  · rintro ⟨⟨c, w⟩, mem, rfl⟩; exact ⟨w, mem⟩
  · rintro ⟨w, mem⟩; exact ⟨(n,w), mem, rfl⟩

theorem registered (n : Nat) (entry : n ∈ registry) : n ∈ official := by
  rw [union_table, mem_combined]
  exact Or.inl entry

theorem difference (n : Nat) : (n ∈ official ∧ n ∉ registry) ↔ n ∈ absent := by
  have different := (List.nodup_append.mp separated).2.2
  rw [union_table, mem_combined]
  constructor
  · exact fun h => h.1.resolve_left h.2
  · exact fun h => ⟨.inr h, fun mem => different n mem n h rfl⟩

theorem retired_codes (n : Nat) (gone : n ∈ retired) :
    n ∈ official ∧ ((∃ w, (n,w) ∈ bindings) ↔ n = 4202) := by
  rw [← entry_iff]
  simp [retired] at gone
  rcases gone with rfl | rfl | rfl | rfl | rfl <;> decide

theorem retired_still_bound : 4202 ∈ retired ∧ (4202, none) ∈ bindings := by decide

theorem lint_registered : 13003 ∈ official ∧ 13003 ∈ registry ∧ (13003, none) ∈ bindings := by
  decide

theorem markup_codes (n : Nat) (lo : 1501 ≤ n) (hi : n ≤ 1503) :
    n ∈ official ∧ ¬ ∃ w, (n, w) ∈ bindings := by
  rw [← entry_iff, difference]
  simp [absent]
  omega

end Emela.DiagnosticCodes
