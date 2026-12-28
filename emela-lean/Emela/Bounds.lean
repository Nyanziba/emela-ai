import Emela.Arrays
import Emela.Ranges

/-! [api.std.array], [fn.match], [dyn.order]. From Array.get followed by
the two unguarded Option arms to an if, then optionally to a direct load.
Fresh binders are modeled by supplying the value to a continuation.
An invalid unchecked load is marked as a compiler fault. -/
namespace Emela.Bounds
open RangeRules Ranges Folding

theorem guard_iff (i : Int) (n : Nat) :
    fusedGuard i n = true ↔ Arrays.Valid i n := by
  simp [fusedGuard, Arrays.Valid]

theorem provable (n : Nat) (r : Interval) (test : inBounds n r = true)
    (i : Int) (inside : Contains r i) : Arrays.Valid i n := by
  cases r <;> simp [inBounds, Contains, Arrays.Valid] at * <;> omega

theorem exact_for_range (n : Nat) (lo hi : Int) (nonempty : lo ≤ hi) :
    inBounds n (.range lo hi) = true ↔
      ∀ i, lo ≤ i → i ≤ hi → Arrays.Valid i n := by
  constructor
  · intro ok i l h
    exact provable n (.range lo hi) ok i ⟨l, h⟩
  · intro h
    have a := h lo (Int.le_refl _) nonempty
    have b := h hi nonempty (Int.le_refl _)
    simp [inBounds, a.1, b.2]

theorem agree_with_hosts (n : Nat) (small : n ≤ 2147483647) (r : Interval)
    (test : inBounds n r = true) (idx : BitVec 32) (inside : Contains r idx.toInt) :
    Extracted.jsGetValid idx.toInt n ∧ ¬Extracted.cGetReject idx.toInt n ∧
      ¬Extracted.wasmGetReject idx n := by
  obtain ⟨js, native, wasm⟩ := Arrays.get_agreement idx n small
  have valid := provable n r test idx.toInt inside
  exact ⟨js.mpr valid, native.mpr valid, wasm.mpr valid⟩

variable {α β : Type}

def bind (r : Result α) (k : α → Result β) : Result β :=
  match r.2 with
  | .error e => (r.1, .error e)
  | .ok x => let next := k x; (r.1 ++ next.1, next.2)

def original (xs : List α) (i : Int) (hit : α → Result β) (miss : Result β) : Result β :=
  match Arrays.get xs i with
  | none => miss
  | some x => hit x

def unchecked (xs : List α) (i : Int) (hit : α → Result β) : Result β :=
  match xs[i.toNat]? with
  | some x => if 0 ≤ i then hit x else ([], .error .compiler)
  | none => ([], .error .compiler)

def eliminated (len : Option Nat) (r : Interval) : Bool :=
  len.any (fun n => inBounds n r)

def replacement (len : Option Nat) (r : Interval)
    (xs : List α) (i : Int) (hit : α → Result β) (miss : Result β) : Result β :=
  if eliminated len r || fusedGuard i xs.length then unchecked xs i hit else miss

theorem unchecked_defined (xs : List α) (i : Int) (hit : α → Result β)
    (valid : Arrays.Valid i xs.length) :
    ∃ x, Arrays.get xs i = some x ∧ unchecked xs i hit = hit x := by
  have nonneg := valid.1
  have index : i.toNat < xs.length := by unfold Arrays.Valid at valid; omega
  exact ⟨xs[i.toNat], by simp [Arrays.get, show ¬ i < 0 by omega, index],
    by simp [unchecked, nonneg, index]⟩

theorem fusion (xs : List α) (i : Int) (hit : α → Result β) (miss : Result β) :
    (if fusedGuard i xs.length then unchecked xs i hit else miss) = original xs i hit miss := by
  by_cases h : Arrays.Valid i xs.length
  · have h' := (guard_iff i xs.length).mpr h
    obtain ⟨x, a, b⟩ := unchecked_defined xs i hit h
    simp [original, h', a, b]
  · have absent := (Arrays.get_none_iff xs i).mpr h
    simp [guard_iff, h, original, absent]

theorem removable (len : Option Nat) (r : Interval) (xs : List α) (i : Int)
    (lengthOK : ∀ n, len = some n → xs.length = n)
    (rangeOK : Contains r i) (remove : eliminated len r = true) :
    fusedGuard i xs.length = true := by
  cases len with
  | none => contradiction
  | some n =>
    rw [guard_iff, lengthOK n rfl]
    exact provable n r remove i rangeOK

theorem reduce_bounds (len : Option Nat) (r : Interval)
    (xs : List α) (i : Int) (hit : α → Result β) (miss : Result β)
    (lengthOK : ∀ n, len = some n → xs.length = n) (rangeOK : Contains r i) :
    replacement len r xs i hit miss = original xs i hit miss := by
  rw [← fusion]
  unfold replacement
  cases h : eliminated len r with
  | false => simp
  | true => simp [removable len r xs i lengthOK rangeOK h]

def matchGet (arr : Result (List α)) (idx : Result Int)
    (hit : α → Result β) (miss : Result β) : Result β :=
  bind arr fun xs => bind idx fun i => original xs i hit miss

def optimized (len : Option Nat) (r : Interval) (arr : Result (List α)) (idx : Result Int)
    (hit : α → Result β) (miss : Result β) : Result β :=
  bind arr fun xs => bind idx fun i => replacement len r xs i hit miss

theorem ordered (len : Option Nat) (r : Interval) (arr : Result (List α)) (idx : Result Int)
    (hit : α → Result β) (miss : Result β)
    (lengthOK : ∀ xs n, arr.2 = .ok xs → len = some n → xs.length = n)
    (rangeOK : ∀ i, idx.2 = .ok i → Contains r i) :
    optimized len r arr idx hit miss = matchGet arr idx hit miss := by
  cases a : arr.2 with
  | error => simp [optimized, matchGet, bind, a]
  | ok xs =>
    cases b : idx.2 with
    | error => simp [optimized, matchGet, bind, a, b]
    | ok i =>
      have h := reduce_bounds len r xs i hit miss (fun n => lengthOK xs n a) (rangeOK i b)
      simp [optimized, matchGet, bind, a, b, h]

/-- The host supplies word-sized leaves. The theorem covers an arbitrary
index expression, including faults, and both continuations with their traces. -/
theorem pipeline (target : Extracted.Backend) (env : Nat → Interval)
    (host : Pipeline.Host false) (consistent : Sound env (fun i => Pipeline.decode (host i)))
    (e : Pipeline.Term false) (len : Option Nat) (arr : Result (List α))
    (hit : α → Result β) (miss : Result β)
    (lengthOK : ∀ xs n, arr.2 = .ok xs → len = some n → xs.length = n) :
    optimized len (analyze env e) arr (Pipeline.observeResult (Pipeline.run target host
      (optimize (Pipeline.law false).fold e))) hit miss =
    matchGet arr (eval (Pipeline.law false) (fun i => Pipeline.decode (host i)) e) hit miss := by
  rw [Pipeline.optimized_target]
  exact ordered len _ arr _ hit miss lengthOK (expression_sound env _ consistent e)

end Emela.Bounds
