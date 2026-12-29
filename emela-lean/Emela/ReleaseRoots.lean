import Emela.Suspension

/-! [dyn.with], [task.interrupt]. Requests made by the release sites of a single
    With expression. Nested walks and other callers can add further roots. -/
namespace Emela.ReleaseRoots
open Checker Suspension

structure Binding where
  ends : Bool
  inhabited : Bool
  release : Option Tree

def walk : Bool → List Binding → List ReleaseRoot
  | _, [] => []
  | runs, b :: rest =>
    let next := nextInit runs b.ends b.inhabited
    let here := b.release.toList.flatMap fun t => releaseRoots next (scan t)
    here ++ walk next rest

-- The first binding that cannot initialize cuts off itself and every later release.
def active (bs : List Binding) : List Tree :=
  (bs.takeWhile fun b => b.ends && b.inhabited).filterMap Binding.release

theorem stopped (bs : List Binding) : walk false bs = [] := by
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    cases h : b.release <;> simp [walk, nextInit, releaseRoots, h, ih]

theorem prefix_only (bs : List Binding) :
    walk true bs = (active bs).flatMap (fun t => releaseRoots true (scan t)) := by
  unfold active
  induction bs with
  | nil => rfl
  | cons b bs ih =>
    cases h : b.release <;> cases e : b.ends <;> cases i : b.inhabited <;>
      simp [walk, nextInit, h, e, i, stopped, releaseRoots, ih]

theorem failure_iff (bs : List Binding) :
    .release_failed ∈ walk true bs ↔ ∃ t, t ∈ active bs := by
  rw [prefix_only]
  simp [releaseRoots]

theorem hold_iff (bs : List Binding) :
    .hold ∈ walk true bs ↔ ∃ t ∈ active bs, visible t := by
  rw [prefix_only, List.mem_flatMap]
  apply exists_congr
  intro t
  cases h : scan t <;> simp [releaseRoots, ← scan_iff, h]

theorem paired (bs : List Binding) :
    .released ∈ walk true bs ↔ .hold ∈ walk true bs := by
  rw [hold_iff, prefix_only, List.mem_flatMap]
  apply exists_congr
  intro t
  cases h : scan t <;> simp [releaseRoots, ← scan_iff, h]

theorem held_has_release (bs : List Binding) (h : .hold ∈ walk true bs) :
    .release_failed ∈ walk true bs := by
  obtain ⟨t, ht, _⟩ := (hold_iff bs).mp h
  exact (failure_iff bs).mpr ⟨t, ht⟩

end Emela.ReleaseRoots
