import sympy as sp
from sympy.parsing.sympy_parser import parse_expr
from sympy import simplify, trigsimp
import random
import json

# -----------------------------
# SAFE PARSER
# -----------------------------
def safe_parse(expr_str):
    if expr_str is None:
        return None
    
    if isinstance(expr_str, str):
        expr_str = expr_str.strip().strip('"')
        if expr_str.lower() == "null" or expr_str == "":
            return None
    
    try:
        return parse_expr(expr_str, evaluate=True)
    except Exception:
        return None


# -----------------------------
# AST VALIDATION
# -----------------------------
def ast_compatible(e1, e2):
    if e1 is None or e2 is None:
        return False

    calculus_types = (sp.Integral, sp.Derivative)

    if isinstance(e1, calculus_types) or isinstance(e2, calculus_types):
        return type(e1) == type(e2)

    return True


# -----------------------------
# NORMALIZATION
# -----------------------------
def normalize(expr):
    if expr is None:
        return None

    try:
        if isinstance(expr, sp.Derivative):
            expr = expr.doit()

        if isinstance(expr, sp.Integral):
            try:
                expr = expr.doit()
            except:
                pass

        expr = simplify(trigsimp(expr))
        return expr

    except Exception:
        return expr


# -----------------------------
# SYMBOLIC CHECK
# -----------------------------
def symbolic_equal(e1, e2):
    try:
        return simplify(trigsimp(e1 - e2)) == 0
    except:
        return False


# -----------------------------
# NUMERICAL CHECK
# -----------------------------
def numerical_equal(e1, e2, trials=5):
    vars_ = list(e1.free_symbols.union(e2.free_symbols))

    if not vars_:
        try:
            return float(e1) == float(e2)
        except:
            return False

    for _ in range(trials):
        subs = {v: random.uniform(1, 5) for v in vars_}

        try:
            v1 = float(e1.evalf(subs=subs))
            v2 = float(e2.evalf(subs=subs))
            if abs(v1 - v2) > 1e-6:
                return False
        except:
            return False

    return True


# -----------------------------
# STEP CLASSIFICATION
# -----------------------------
def classify_step(e1_raw, e2_raw, e1, e2):
    if isinstance(e1_raw, sp.Derivative) or isinstance(e2_raw, sp.Derivative):
        return "derivative"

    if isinstance(e1_raw, sp.Integral) or isinstance(e2_raw, sp.Integral):
        return "integral"

    # trig identity detection
    trig_funcs = (sp.sin, sp.cos, sp.tan, sp.sec)
    if any(e1.has(f) or e2.has(f) for f in trig_funcs):
        return "trig_identity"

    # substitution detection (variable change)
    if len(e1.free_symbols) != len(e2.free_symbols):
        return "substitution"

    # power manipulation
    if any(isinstance(arg, sp.Pow) for arg in e1.atoms(sp.Pow).union(e2.atoms(sp.Pow))):
        return "power_rule"

    return "algebraic"


# -----------------------------
# ERROR DIAGNOSIS
# -----------------------------
def diagnose_error(e1_raw, e2_raw, e1, e2):
    if e1_raw is None or e2_raw is None:
        return "null_expression"

    if not ast_compatible(e1_raw, e2_raw):
        return "type_mismatch"

    # calculus mismatch
    if isinstance(e1_raw, sp.Derivative) != isinstance(e2_raw, sp.Derivative):
        return "invalid_derivative_step"

    if isinstance(e1_raw, sp.Integral) != isinstance(e2_raw, sp.Integral):
        return "invalid_integral_step"

    # trig mismatch
    if (e1.has(sp.sin) or e1.has(sp.cos)) and (e2.has(sp.sin) or e2.has(sp.cos)):
        return "incorrect_trig_identity"

    # structure mismatch
    if simplify(e1) != simplify(e2):
        return "algebraic_mismatch"

    return "unknown_error"


# -----------------------------
# VALIDATE STEP
# -----------------------------
def validate_step(expr1_str, expr2_str):
    e1_raw = safe_parse(expr1_str)
    e2_raw = safe_parse(expr2_str)

    if e1_raw is None or e2_raw is None:
        return {
            "valid": None,
            "classification": "invalid",
            "error": "null_expression"
        }

    # Normalize
    e1 = normalize(e1_raw)
    e2 = normalize(e2_raw)

    classification = classify_step(e1_raw, e2_raw, e1, e2)

    # Symbolic check
    if symbolic_equal(e1, e2):
        return {
            "valid": True,
            "method": "symbolic",
            "classification": classification
        }

    # Numerical fallback
    if numerical_equal(e1, e2):
        return {
            "valid": True,
            "method": "numerical",
            "classification": classification
        }

    # Diagnose failure
    error = diagnose_error(e1_raw, e2_raw, e1, e2)

    return {
        "valid": False,
        "classification": classification,
        "error": error
    }


# -----------------------------
# FULL DERIVATION VALIDATION
# -----------------------------
def validate_derivation(expressions):
    steps = []
    valid_count = 0
    total = 0

    for i in range(len(expressions) - 1):
        result = validate_step(expressions[i], expressions[i + 1])

        step = {
            "from": expressions[i],
            "to": expressions[i + 1],
            "result": result
        }

        steps.append(step)

        if result["valid"] is True:
            valid_count += 1

        if result["valid"] is not None:
            total += 1

    score = valid_count / total if total > 0 else 0

    return {
        "total_steps": len(steps),
        "valid_steps": valid_count,
        "score": score,
        "steps": steps
    }


# -----------------------------
# JSON OUTPUT
# -----------------------------
import os
from datetime import datetime
import json

def validate_to_json(expressions, filename=None):
    result = validate_derivation(expressions)

    # Get script directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    folder = os.path.join(base_dir, "validated")

    # Create folder
    os.makedirs(folder, exist_ok=True)

    # Filename
    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"validation_{timestamp}.json"
    else:
        if not filename.endswith(".json"):
            filename += ".json"

    filepath = os.path.join(folder, filename)

    with open(filepath, "w") as f:
        json.dump(result, f, indent=2)

    return filepath

# -----------------------------
# EXAMPLE
# -----------------------------
if __name__ == "__main__":
    derivation = [
        "x",
        "2*sin(theta)",

        "x**2",
        "(2*sin(theta))**2",
        "4*sin(theta)**2",

        "4 - x**2",
        "4 - 4*sin(theta)**2",
        "4*cos(theta)**2",

        "(4 - x**2)**(3/2)",
        "(4*cos(theta)**2)**(3/2)",
        "8*cos(theta)**3",

        "x**2/(4 - x**2)**(3/2)",
        "(4*sin(theta)**2)/(8*cos(theta)**3)",

        "(4*sin(theta)**2)/(8*cos(theta)**3)",
        "sin(theta)**2/(2*cos(theta)**3)",

        "sin(theta)**2/(2*cos(theta)**3)",
        "(sin(theta)**2/cos(theta)**2) * (1/(2*cos(theta)))",

        "sin(theta)**2/cos(theta)**2",
        "tan(theta)**2",

        "tan(theta)**2",
        "1/cos(theta)**2 - 1",

        "Integral(tan(theta)**2, theta)",
        "Integral(1/cos(theta)**2 - 1, theta)",

        "Integral(1/cos(theta)**2, theta) - Integral(1, theta)",
        "tan(theta) - theta",

        "tan(theta)",
        "x/sqrt(4 - x**2)",

        "theta",
        "asin(x/2)",

        "tan(theta) - theta",
        "x/sqrt(4 - x**2) - asin(x/2)"
    ]

    print(validate_to_json(derivation))