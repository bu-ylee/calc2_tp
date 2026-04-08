import re
import json
from sympy.parsing.latex import parse_latex


# ==========================================
# 1. Extract solutionStep (3rd argument)
# ==========================================
def extract_solution_steps(text):
    steps = []

    pattern = r'\\solutionStep\{.*?\}\{.*?\}\{'
    matches = list(re.finditer(pattern, text, re.DOTALL))

    for m in matches:
        start = m.end()
        brace_count = 1
        i = start
        content = ""

        while i < len(text):
            if text[i] == "{":
                brace_count += 1
            elif text[i] == "}":
                brace_count -= 1
                if brace_count == 0:
                    break
            content += text[i]
            i += 1

        steps.append(content.strip())

    return steps


# ==========================================
# 2. Extract ONLY math blocks
# ==========================================
def extract_math(expr):
    math_blocks = []

    # Inline math
    math_blocks += re.findall(r'\$(.*?)\$', expr, re.DOTALL)

    # Display math
    math_blocks += re.findall(r'\\\[(.*?)\\\]', expr, re.DOTALL)

    return math_blocks


# ==========================================
# 3. Remove \colorbox (brace-aware)
# ==========================================
def remove_colorbox(expr):
    pattern = r'\\colorbox\{[^{}]*\}\{'

    while True:
        match = re.search(pattern, expr)
        if not match:
            break

        start = match.end()
        brace_count = 1
        i = start
        content = ""

        while i < len(expr):
            if expr[i] == "{":
                brace_count += 1
            elif expr[i] == "}":
                brace_count -= 1
                if brace_count == 0:
                    break
            content += expr[i]
            i += 1

        expr = expr[:match.start()] + content + expr[i+1:]

    return expr


# ==========================================
# 4. Remove environments
# ==========================================
def remove_environments(expr):
    expr = re.sub(r'\\begin\{.*?\}', '', expr)
    expr = re.sub(r'\\end\{.*?\}', '', expr)
    return expr


# ==========================================
# 5. Clean LaTeX (CRITICAL ORDER)
# ==========================================
def clean_latex(expr):
    expr = expr.strip()

    # 🔥 Remove wrappers FIRST
    expr = remove_colorbox(expr)
    expr = remove_environments(expr)

    # Remove commands that break parsing
    expr = re.sub(r'\\Arrow\{.*?\}', '', expr)
    expr = re.sub(r'\\text\{.*?\}', '', expr)
    expr = re.sub(r'\\deflink\{.*?\}\{.*?\}', '', expr)

    # Remove spacing commands
    expr = expr.replace('\\,', ' ')
    expr = expr.replace('\\quad', ' ')
    expr = expr.replace('\\!', '')

    # Fix sqrt
    expr = re.sub(r'\\sqrt(\w)', r'\\sqrt{\1}', expr)

    # Fix exponent braces
    expr = re.sub(r'\{(\^\d+)\}', r'\1', expr)

    # Fix dx issue
    expr = re.sub(r'(\))\s*(d[a-zA-Z]+)', r'\1 * \2', expr)

    # Remove leftover braces
    expr = re.sub(r'[{}]', '', expr)

    # Normalize whitespace
    expr = re.sub(r'\s+', ' ', expr)

    return expr.strip()


# ==========================================
# 6. Split equations (AFTER cleaning)
# ==========================================
def split_equations(expr):
    parts = re.split(r'\\\\|\\qquad|\n', expr)

    return [
        p.strip() for p in parts
        if p.strip() and len(p.strip()) > 2
    ]


# ==========================================
# 7. Split equalities
# ==========================================
def split_equalities(expr):
    return [e.strip() for e in re.split(r'&?=', expr) if e.strip()]


# ==========================================
# 8. Filter junk
# ==========================================
def is_valid_math(expr):
    if any(x in expr for x in ["begin", "end", "colorbox"]):
        return False
    if len(expr) < 2:
        return False
    return True


# ==========================================
# 9. Safe SymPy parsing
# ==========================================
def safe_parse(expr):
    try:
        parsed = parse_latex(expr)
        return str(parsed)
    except Exception:
        return f"ERROR: {expr}"


# ==========================================
# 10. MAIN PIPELINE
# ==========================================
def process_latex(input_file, output_file):
    with open(input_file, "r", encoding="utf-8") as f:
        text = f.read()

    steps = extract_solution_steps(text)

    result = {}

    for i, step in enumerate(steps, 1):
        step_results = []

        math_blocks = extract_math(step)

        for block in math_blocks:
            cleaned_block = clean_latex(block)

            equations = split_equations(cleaned_block)

            for eq in equations:
                if not is_valid_math(eq):
                    continue

                parts = split_equalities(eq)

                parsed_parts = [safe_parse(p) for p in parts]

                step_results.append({
                    "original": eq,
                    "parsed": parsed_parts
                })

        result[f"step_{i}"] = step_results

    with open(output_file, "w") as f:
        json.dump(result, f, indent=4)

    return result

# ==========================================
# RUN
# ==========================================
if __name__ == "__main__":
    input_file = r"C:\Users\tobia\OneDrive\Desktop\CSCI 480 Internship\Parser\Q34.tex"
    output_file = r"C:\Users\tobia\OneDrive\Desktop\CSCI 480 Internship\Parser\parsed.json"

    data = process_latex(input_file, output_file)

    print(json.dumps(data, indent=2))