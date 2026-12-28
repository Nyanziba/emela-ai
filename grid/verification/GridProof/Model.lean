import Std

namespace GridProof

abbrev limit : Int := 2147483647
abbrev Valid (h w : Int) := 0 ≤ h ∧ 0 ≤ w ∧ h * w ≤ limit
abbrev Inside (h w r c : Int) := 0 ≤ r ∧ r < h ∧ 0 ≤ c ∧ c < w
abbrev Linear (h w i : Int) := 0 ≤ i ∧ i < h * w

inductive Error where
  | shape (h w : Int)
  | cell (r c : Int)
  | index (i : Int)
  | row (r : Int)
  | storage (expected actual : Int)
  deriving Repr, DecidableEq

-- Machine-width arithmetic is justified separately for all reachable operations.
def size (h w : Int) : Except Error Int :=
  if h < 0 ∨ w < 0 then .error (.shape h w)
  else if h * w > limit then .error (.shape h w)
  else .ok (h * w)

def checkedOffset (h w r c : Int) : Except Error Int :=
  if r < 0 ∨ r ≥ h ∨ c < 0 ∨ c ≥ w then .error (.cell r c)
  else .ok (r * w + c)

def offset (h w r c : Int) : Except Error Int :=
  match size h w with
  | .error e => .error e
  | .ok _ => checkedOffset h w r c

def position (h w i : Int) : Except Error (Int × Int) :=
  match size h w with
  | .error e => .error e
  | .ok total =>
    if i < 0 ∨ i ≥ total then .error (.index i)
    else .ok (i / w, i % w)

def transposeIndex (h w i : Int) : Except Error Int :=
  match position h w i with
  | .error e => .error e
  | .ok (r, c) => .ok (c * h + r)

def rowRange (h w r : Int) : Except Error (Int × Int) :=
  match size h w with
  | .error e => .error e
  | .ok _ =>
    if r < 0 ∨ r ≥ h then .error (.row r)
    else .ok (r * w, r * w + w)

def get {α : Type} (xs : Array α) (h w r c : Int) : Except Error α :=
  match size h w with
  | .error e => .error e
  | .ok n =>
    if xs.size ≠ n then .error (.storage n xs.size)
    else match checkedOffset h w r c with
    | .error e => .error e
    | .ok i => match xs[i.toNat]? with
      | none => .error (.cell r c)
      | some x => .ok x

end GridProof
