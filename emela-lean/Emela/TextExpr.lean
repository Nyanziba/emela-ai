import Emela.Source
import Emela.IndexExpr

/-! The raw source of the second argument in Array.get(arr, ...).
Words x and y are reads 1 and 2. All other word runs must denote positive
or zero integer literals. We stop at the observable value of a match. -/
namespace Emela.TextExpr
open Source Pratt Pipeline IndexExpr Folding

abbrev Part := Sum Raw Extracted.Op

def leaf : List Char → Raw
  | ['x'] => .load 1
  | ['y'] => .load 2
  | cs => .text cs

def part (cs : List Char) : Kind → Option Part
  | .word => some (.inl (leaf cs))
  | .op op => some (.inr op)
  | _ => none

def visible (ts : List Piece) :=
  ts.filterMap fun t => part t.chars (category t.first)

def collect (ts : List Piece) :=
  ts.filterMap fun t => part t.chars (classify t.first)

theorem relevant (ts : List Piece) : collect ts = visible ts := by
  simp only [collect, visible, classify_exact]

def unpack : List Part → Option (Rest Raw)
  | [] => some []
  | .inr op :: .inl a :: rest => (unpack rest).map ((op, a) :: ·)
  | _ => none

theorem unpack_iff (parts : List Part) (xs : Rest Raw) :
    unpack parts = some xs ↔ parts = tokens xs := by
  induction parts using unpack.induct generalizing xs with
  | case1 => cases xs <;> simp [unpack, tokens]
  | case2 op a rest ih =>
    cases xs with
    | nil => simp [unpack, tokens]
    | cons p xs =>
      obtain ⟨op', a'⟩ := p
      simp [unpack, Option.map_eq_some_iff, ih, tokens, and_assoc, and_comm]
  | case3 parts nonempty malformed =>
    have rejected : unpack parts = none := by
      unfold unpack
      split <;> grind
    cases xs with
    | nil => simpa [rejected, tokens] using (show parts ≠ [] from nonempty)
    | cons p xs =>
      obtain ⟨op, a⟩ := p
      simp [rejected, tokens]
      exact malformed op a (tokens xs)

def chain : List Part → Option (Raw × Rest Raw)
  | .inl a :: ps => (unpack ps).map (a, ·)
  | _ => none

theorem chain_iff (ps : List Part) (a : Raw) (xs : Rest Raw) :
    chain ps = some (a, xs) ↔ ps = .inl a :: tokens xs := by
  cases ps with
  | nil => simp [chain]
  | cons p ps =>
    cases p <;> simp [chain, Option.map_eq_some_iff, unpack_iff, and_assoc, and_comm] <;> grind

def read (cs : List Char) : Option (Raw × Rest Raw) := do
  let ts ← scan cs
  chain (collect ts)

def Spells (cs : List Char) (a : Raw) (xs : Rest Raw) :=
  ∃ ts, cs = source ts ∧ Valid ts ∧ visible ts = .inl a :: tokens xs

theorem read_iff (cs : List Char) (a : Raw) (xs : Rest Raw) :
    read cs = some (a, xs) ↔ Spells cs a xs := by
  simp [read, Option.bind_eq_some_iff, scan_iff, relevant, chain_iff, Spells, and_assoc]

variable {wide : Bool}

def Denotes (cs : List Char) (t : Tree (Atom wide)) : Prop :=
  ∃ a xs, Spells cs a xs ∧ Meaning a xs t

theorem unique (cs : List Char) (t u : Tree (Atom wide))
    (ht : Denotes cs t) (hu : Denotes cs u) : t = u := by
  obtain ⟨a, xs, spelled, mt⟩ := ht
  obtain ⟨b, ys, spelled', mu⟩ := hu
  have eq := ((read_iff _ _ _).mpr spelled).symm.trans ((read_iff _ _ _).mpr spelled')
  cases eq
  exact unique_tree a xs t u mt mu

def compile (wide : Bool) (cs : List Char) : Option (Term wide) :=
  (read cs).bind fun args => translate wide args.1 args.2

theorem compile_iff (cs : List Char) (code : Term wide) :
    compile wide cs = some code ↔
    ∃ t e, Denotes (wide := wide) cs t ∧ lower t = some e ∧ code = optimize (law wide).fold e := by
  rw [compile, Option.bind_eq_some_iff]
  constructor
  · rintro ⟨⟨a, xs⟩, input, ok⟩
    obtain ⟨t, e, mt, low, opt⟩ := (IndexExpr.compile_iff _ _ _).mp ok
    exact ⟨t, e, ⟨a, xs, (read_iff _ _ _).mp input, mt⟩, low, opt⟩
  · rintro ⟨t, e, ⟨a, xs, sp, mt⟩, low, rfl⟩
    exact ⟨(a, xs), (read_iff _ _ _).mpr sp, compile_tree a xs t e mt low⟩

theorem evaluation (cs : List Char) (code : Term wide) (accepted : compile wide cs = some code)
    (t : Tree (Atom wide)) (mt : Denotes cs t) (e : Term wide) (low : lower t = some e)
    (target : Extracted.Backend) (host : Host wide) :
    observeResult (run target host code) =
      eval (law wide) (fun i => Pipeline.decode (host i)) e := by
  obtain ⟨tree, initial, valid, typed, rfl⟩ := (compile_iff _ _).mp accepted
  rw [unique cs tree t valid mt] at typed
  cases (typed.symm.trans low)
  exact optimized_target _ _ _

variable {α β : Type}

theorem array_match (cs : List Char) (code : Term false)
    (accepted : compile false cs = some code)
    (target : Extracted.Backend) (host : Host false)
    (env : Nat → RangeRules.Interval)
    (sound : Ranges.Sound env (fun i => Pipeline.decode (host i)))
    (len : Option Nat) (arr : Result (List α)) (hit : α → Result β) (miss : Result β)
    (known : ∀ as n, arr.2 = .ok as → len = some n → as.length = n) :
    ∃ tree e, Denotes (wide := false) cs tree ∧ lower tree = some e ∧
      (∀ other, Denotes cs other → other = tree) ∧
      execute target host env len code arr hit miss =
      Bounds.matchGet arr (eval (law false) (fun i => Pipeline.decode (host i)) e) hit miss := by
  obtain ⟨⟨a, xs⟩, input, ok⟩ := Option.bind_eq_some_iff.mp accepted
  obtain ⟨tree, e, mt, low, _, obs⟩ :=
    IndexExpr.array_match a xs code ok target host env sound len arr hit miss known
  have den : Denotes cs tree := ⟨a, xs, (read_iff _ _ _).mp input, mt⟩
  exact ⟨tree, e, den, low, fun u h => unique cs u tree h den, obs⟩

/-- Separators can change only when both maximal decompositions remain
valid. Otherwise removing a space can join two distinct words. -/
theorem trivia_congr (ts us : List Piece) (t : Valid ts) (u : Valid us)
    (equal : visible ts = visible us) :
    compile wide (source ts) = compile wide (source us) := by
  have a := (scan_iff _ _).mpr (And.intro rfl t)
  have b := (scan_iff _ _).mpr (And.intro rfl u)
  simp [compile, read, a, b, relevant, equal]

theorem literal_or_read (a : Raw) (v : Atom wide) (h : Represents a v) :
    match a with
    | .text cs => Numerals.Grammar cs
    | .load _ => True := by
  cases a with
  | load _ => trivial
  | text cs =>
    cases v with
    | read _ => contradiction
    | literal _ =>
      obtain ⟨b, ds, eq, valid, _⟩ := h
      exact ⟨b, ds, eq, valid⟩

def Allowed : Part → Prop
  | .inl (.text cs) => Numerals.Grammar cs
  | _ => True

theorem tail_valid (xs : Rest Raw) (ys : Rest (Atom wide)) (h : Aligned xs ys) :
    ∀ tok ∈ tokens xs, Allowed tok := by
  induction xs generalizing ys with
  | nil => simp [tokens]
  | cons x xs ih =>
    obtain ⟨op, a⟩ := x
    cases ys with
    | nil => contradiction
    | cons y ys =>
      obtain ⟨op', b⟩ := y
      obtain ⟨_, good, rest⟩ := h
      intro tok hm
      simp only [tokens, List.mem_cons] at hm
      rcases hm with rfl | rfl | more
      · trivial
      · cases a <;> exact literal_or_read _ b good
      · exact ih ys rest tok more

theorem accepted_words (cs : List Char) (code : Term wide)
    (ok : compile wide cs = some code) (ts : List Piece) (lexed : scan cs = some ts) :
    ∀ tok ∈ visible ts, Allowed tok := by
  obtain ⟨t, _, ⟨a, xs, ⟨us, unchanged, valid, sequence⟩, _, first, rest⟩, _⟩ :=
    (compile_iff cs code).mp ok
  have eq := (scan_iff cs us).mpr ⟨unchanged, valid⟩
  cases lexed.symm.trans eq
  rw [sequence]
  intro tok hm
  rcases List.mem_cons.mp hm with rfl | more
  · cases a <;> exact literal_or_read _ (head t) first
  · exact tail_valid xs _ rest tok more

end Emela.TextExpr
