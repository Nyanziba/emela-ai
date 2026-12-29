import Emela.LayoutCache

open Emela Emela.LayoutRules Emela.Extracted

abbrev Part := String × List Token

def leftSides : List Part :=
  [("v", [.other]), ("v +", [.other, .op .PLUS]), ("(", [.round]), ("[", [.square]),
   ("( { v", [.round,.brace,.other]), ("{ [", [.brace,.square]),
   ("( { }", [.round,.brace,.close]), ("[ ( ) ]", [.square,.round,.close,.close]),
   ("fails A", [.fails,.upper]), ("fails Ab.Cd", [.fails,.typeName,.dot,.typeName]),
   ("fails A | Xy.Zz", [.fails,.upper,.bar,.typeName,.dot,.typeName]),
   ("fails A |", [.fails,.upper,.bar]), ("fails X.Yy", [.fails,.upper,.dot,.typeName]),
   ("fails A\nother", [.fails,.upper,.newline,.other]),
   ("v\nfails Error\n| Missing", [.other,.newline,.fails,.typeName,.newline,.bar,.typeName]),
   ("v\nfails X\n|", [.other,.newline,.fails,.upper,.newline,.bar]),
   ("uses A", [.uses,.upper]), ("fails Error x", [.fails,.typeName,.other])]

def rightSides (ensureOn : Bool) : List Part :=
  let iw : Token := if ensureOn then .insteadKw else .insteadName
  (infixOps.map (fun op => (spelling op ++ " b", [.op op, .other]))) ++
  [("", []), ("foo", [.other]), ("| B", [.bar,.upper]), ("|x| x", [.bar,.other,.bar,.other]),
   ("(x)", [.round,.other,.close]), ("[0]", [.square,.other,.close]),
   (".f", [.dot,.other]), ("escape {", [.escapeKw,.brace]), ("else {", [.otherwise,.brace]),
   ("-> T", [.arrow,.upper]), ("match {", [.matchKw,.brace]),
   ("match # c\n {", [.matchKw,.trivia,.newline,.brace]), ("match abc", [.matchKw,.other]),
   ("instead {", [iw,.brace]), ("instead", [iw]), ("instead\n{", [iw,.newline,.brace]),
   ("uses Ab", [.uses,.typeName]), ("uses\nAb", [.uses,.newline,.typeName]),
   ("uses {", [.uses,.brace]), ("uses E", [.uses,.upper]), ("uses x", [.uses,.other]),
   ("fails Ab", [.fails,.typeName]), ("fails A", [.fails,.upper]), ("fails {", [.fails,.brace]),
   ("fails\nA", [.fails,.newline,.upper]), ("fails # t\nA", [.fails,.trivia,.newline,.upper]),
   ("fails a", [.fails,.other]), ("fails", [.fails])]

def gaps : List Part :=
  [("\n", [.newline]), ("\r\n", [.newline]),
   (" # note\r\n ## doc\r\n\t", [.trivia,.newline,.trivia,.newline,.trivia]),
   (String.join (List.replicate 16 "# line\r\n\n") ++ "\t",
      (List.replicate 16 [.trivia,.newline,.newline]).flatten ++ [.trivia]),
   ("\n\n# 注釈\n", [.newline,.newline,.trivia,.newline])]

def output (onOff : Bool) (src : String) (tokens : List Token) : IO Unit := do
  let answer := Layout.reference [] [] tokens
  unless answer == Layout.scan [] .out tokens do throw <| IO.userError "layout mismatch"
  unless answer == LayoutCache.cached [] .out 0 0 tokens do throw <| IO.userError "cached layout mismatch"
  unless LayoutCache.skipped [] 0 0 tokens ≤ tokens.length do throw <| IO.userError "repeated skip"
  let code := (((src.replace "\n" "\\n").replace "\r" "\\r").replace "\t" "\\t")
  let mask := String.join (answer.map (fun x => if x then "1" else "0"))
  IO.println s!"{if onOff then 1 else 0}\t{code}\t{mask}"

def main : IO Unit := do
  for enabled in [false, true] do
    for (x, a) in leftSides do
      for (y, b) in rightSides enabled do
        for (gap, c) in gaps do
          output enabled (x ++ gap ++ y) (a ++ c ++ b)
    for (gap, c) in gaps do
      output enabled ("\"#{x" ++ gap ++ "-1}\"") ([.other,.interp,.other] ++ c ++ [.op .MINUS,.other,.close,.other])
      output enabled ("\"#{{x" ++ gap ++ "y}}\"") ([.other,.interp,.brace,.other] ++ c ++ [.other,.close,.close,.other])
