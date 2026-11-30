(* Driver for tools/check_mathematica.py. Do not run directly.

   Usage: WolframKernel -script check_mathematica.wl <dir>
   <dir> holds b00.wl, b01.wl, ... (one file per code block, in page order).
   Every block runs in this one kernel, in order, so definitions carry from
   block to block the way they do for a student. Writes <dir>/results.json
   with one record per top-level expression.

   Driver symbols live in the drv` context, so page code such as
   `f = ...` cannot overwrite them. *)

SetOptions[$Output, PageWidth -> Infinity];
drv`dir = Last[$CommandLine];
drv`timeout = ToExpression[$CommandLine[[-2]]];
drv`trunc[s_String, n_] := If[StringLength[s] > n, StringTake[s, n] <> "...", s];
drv`out = {};
Do[
  drv`held = Quiet@Import[drv`f, "HeldExpressions"];
  If[drv`held === $Failed || !ListQ[drv`held],
    AppendTo[drv`out, <|"block" -> FileBaseName[drv`f], "i" -> 0, "input" -> "",
      "result" -> "$Failed", "head" -> "$Failed", "msgs" -> {"Syntax::parse"}|>];
    Continue[]];
  Do[
    drv`ed = Block[{$Messages = {}},
      drv`held[[drv`i]] /. HoldComplete[e_] :> EvaluationData[TimeConstrained[e, drv`timeout, $TimedOut]]];
    drv`r = drv`ed["Result"];
    (* Record the output so % and %% work as they do in a notebook. *)
    Unprotect[Out]; Out[$Line] = drv`r; $Line = $Line + 1; Protect[Out];
    drv`hd = ToString[Head[drv`r]];
    drv`rs = If[MatchQ[Head[drv`r], Graphics | Graphics3D | Legended | Manipulate | Image],
      "<" <> drv`hd <> ">", drv`trunc[ToString[drv`r, InputForm], 600]];
    drv`msgs = Cases[drv`ed["MessagesExpressions"],
      Hold[Message[m_, ___]] :> ToString[Unevaluated[m], InputForm]];
    AppendTo[drv`out, <|"block" -> FileBaseName[drv`f], "i" -> drv`i,
      "input" -> drv`trunc[ToString[drv`held[[drv`i]], InputForm], 400],
      "result" -> drv`rs, "head" -> drv`hd, "msgs" -> DeleteDuplicates[drv`msgs]|>],
    {drv`i, Length[drv`held]}],
  {drv`f, Sort[FileNames["b*.wl", drv`dir]]}];
Export[FileNameJoin[{drv`dir, "results.json"}], drv`out, "RawJSON"];
