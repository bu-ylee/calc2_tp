# Solution-Validation-Pipeline
## Q34.tex
The older version of the solution steps for Q34
## Q34.pdf
The visual for Q34.tex
## Q34_Version3.tex
The most up-to-date version of the solution steps for Q34
## SympyParserTest.py
Produces an output.json file that tests whether or not a LaTeX math expression can be parsed. Used to test the can's and can'ts of the SymPy parser.
Example of function use:
  latexToSympy(r"\left(\sqrt{4\cos^2\theta}\right) ^3\n")
Insert the LaTeX expression into latexToSympy function
## extract_math.py
Used to extract the math expressions from tex files. It is thoroughly tested on Q34.tex, but not as tested on Q34_Version3.tex. I suspect that the accuracy of successful parses will decrease when used on Q34_Version3.tex
The output goes into the extracted_file folder in a json file titled "tex_name"_mathonly.json

The json is organized like so:
"id": 1,
      "original_latex": "\n    \\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx.\n    ",
      "latex": "\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx.",
      "normalized": "\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx.",
      "equations": [
         "\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx."
      ],
      "parsed": [
        {
          "original": "\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx.",
          "sympy": {
            "error": "I expected one of these: <INVALID>\n\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx.\n~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^",
            "original": "\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx."
          }
        }
id: symbolizes the order in which that equation was extracted from the tex file
original_latex: is the original input into the extract pipeline from the tex file
latex: is the stripped latex using regex of any unnecessary latex functions
normalized: converts some latex into a more readable version for the python, for example, it will convert sin^-1 to asin
equations: there is logic to split an equation into lhs and rhs and puts it into a list
parsed: contains the parsed data
  original: is the tex from the equations list
  sympy: checks the sympy parser, if the parse is successful it will output the sympy expression if it isn't it outputs an error message like above.
        - Note: if the latex equation is a simple equality the sympy parser likes to automatically check if the equality is true, and will sometimes output "True" or "False" instead of the sympy expression, this is something that has to be fixed in the future.

To use extract_math.py, in the terminal run "py extract_math.py <tex_name>.tex".
## validation.py
Used to validate SymPy math expressions from the json file from extracted_file folder produced by extract_math.py
The output goes into the validated folder in a json file labelled validation_"date".json
The validation pipeline is still not fully working, further tests need to be run. It does validate the correct equations correctly.

The json is organized like so:
"summary": {
    "validated_relations": 80,
    "valid_relations": 58,
    "invalid_relations": 22,
    "score": 0.725
  },
  "steps": [
    {
      "id": 1,
      "results": [
        {
          "valid": null,
          "classification": "invalid",
          "error": "null_expression",
          "lhs": "\\int \\frac{x^2}{(4-x^2)^{3/2}}\\, dx.",
          "rhs": null
        },
        {
          "valid": true,
          "method": "symbolic",
          "classification": "trig_identity",
          "lhs": "sqrt(a*b)",
          "rhs": "sqrt(a)*sqrt(b)"
        },
        {
          "valid": true,
          "classification": "substitution",
          "error": null,
          "lhs": "a",
          "rhs": "2"
        },
summary: a summary of all solution steps that were validated
  validated_relations: the number of solution steps
  valid_relations: the number of solution steps that were correct
  invalid_relations: the number of solution steps that were incorrect
  score: the percentage of solution steps that were correct / total number of solution steps
steps: where all the solution expressions are stored
  valid:
    - "true": means the solution step was correct
    - "false": means the solution step was incorrect
    - "null": means the validation pipeline could not validate
  classification: classifies the solution step as either a derivative, integral, trig_identity, algebraic, a variable substitution, or invalid
    - substitution: it is classified as a substitution if the lhs is a variable and the rhs is a mathematical expression or value
  method: displays if the solution step is a symbolic equality, able to validate using symbolic math, or is numerical, validate using a heuristic check
  lhs: is the left hand side of the inputted sympy expression
  rhs: is the right hand side of the inputted sympy expression

To use validation.py, in the terminal run "py validation.py <extracted_file>.json".
