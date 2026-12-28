import Emela.Positions
open Emela.Positions

def render (s : String) (i : Nat) : IO String := do
  let before := s.toList.take i
  let rest := s.toList.drop i
  let byte := octets before
  let row := before.count '\n'
  let col := byteColumn before
  let some (line, column) := cli s row byte col | throw <| IO.userError "invalid slice"
  let (editorRow, character) := lsp before
  let some original := narrow (current before ++ rest) 0 character
    | throw <| IO.userError "invalid UTF-16 column"
  unless original == col && editorRow == row do throw <| IO.userError "position roundtrip"
  return s!"{byte},{row},{col},{character},{line},{column}"

def main : IO Unit := do
  let input ← IO.getStdin
  repeat
    let raw ← input.getLine
    if raw.isEmpty then break
    let text := raw.dropEnd 1 |>.toString
    let s := ((text.replace "\\t" "\t").replace "\\n" "\n").replace "\\r" "\r"
    let rows ← (List.range (s.length + 1)).mapM (render s)
    IO.println (String.intercalate " " rows)
