import BoundsProof

def main : IO Unit := do
  let inputs : List Int := [-1, 0, 1, 2, 3, 2147483647]
  for n in inputs do
    for i in inputs do
      let out := if BoundsProof.contains n i then "True" else "False"
      IO.println s!"contains {n} {i}\t{out}"
