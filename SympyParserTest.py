import json, os
from sympy.parsing.latex import parse_latex

def latexToSympy(latex_str, output_file=r"C:\Users\tobia\OneDrive\Desktop\CSCI 480 Internship\Parser\output.json"):
    if not os.path.exists(output_file):
        with open(output_file, "w") as f:
            json.dump({}, f)

    with open(output_file, "r") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            data = {}

    existing_steps = [
        int(key.split("_")[1]) for key in data.keys() if key.startswith("step_")
    ]
    next_step = max(existing_steps, default=0) + 1
    step_key = f"step_{next_step}"

    try:
        # 🔥 Split chained equations
        parts = [p.strip() for p in latex_str.split("=")]

        parsed_parts = []
        for p in parts:
            expr = parse_latex(p)
            parsed_parts.append(str(expr))

        data[step_key] = {
            "original_latex": latex_str,
            "sympy_expression": parsed_parts
        }

    except Exception as e:
        data[step_key] = {
            "original_latex": latex_str,
            "sympy_expression": None,
            "error": str(e)
        }

    with open(output_file, "w") as f:
        json.dump(data, f, indent=4)

    return data

latexToSympy(r" \int \frac{x^2}{(4-x^2)^{\frac{3}{2}}}\,dx = \tan\theta-\theta + C = {\frac{x}{\sqrt{4-x^2}}} - {\sin^{-1}\!\left(\frac{x}{2}\right)} + C")
