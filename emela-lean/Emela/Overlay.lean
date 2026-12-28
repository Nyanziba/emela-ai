import Std

/-! [lsp.project]. Full document updates over already normalized paths.
The disk is an arbitrary partial map, including paths that do not exist. -/

namespace Emela.Overlay

abbrev Contents := String → Option String

structure Change where
  path : String
  text : Option String
  deriving Repr, DecidableEq

def read (disk buffers : Contents) (path : String) : Option String :=
  match buffers path with
  | some s => some s
  | none => disk path

def applyChange (buffers : Contents) (c : Change) : Contents :=
  fun path => if path = c.path then c.text else buffers path

def run (buffers : Contents) (events : List Change) :=
  events.foldl applyChange buffers

theorem update_wins (disk buffers : Contents) (path text : String) :
    read disk (applyChange buffers ⟨path, some text⟩) path = some text := by
  simp [read, applyChange]

theorem close_falls_back (disk buffers : Contents) (path : String) :
    read disk (applyChange buffers ⟨path, none⟩) path = disk path := by
  simp [read, applyChange]

theorem independent (buffers : Contents) (a b : Change) (h : a.path ≠ b.path) :
    applyChange (applyChange buffers a) b = applyChange (applyChange buffers b) a := by
  funext p
  by_cases ha : p = a.path
  · subst p
    simp [applyChange, h]
  · simp [applyChange, ha]

theorem latest (buffers : Contents) (events : List Change) (p : String) :
    run buffers events p =
    match events.reverse.find? (fun c => c.path == p) with
    | none => buffers p
    | some last => last.text := by
  induction events generalizing buffers with
  | nil => rfl
  | cons c es ih =>
    change run (applyChange buffers c) es p = _
    rw [ih, List.reverse_cons, List.find?_append]
    cases h : es.reverse.find? (fun x => x.path == p) with
    | some last => rfl
    | none =>
      by_cases e : c.path = p
      · simp [applyChange, e]
      · simp [applyChange, e, Ne.symm e]

end Emela.Overlay
