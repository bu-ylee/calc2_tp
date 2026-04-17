# Full Validation Code with Persistent Variable Substitution
import os
import json
import random
from datetime import datetime

import sympy as sp
from sympy import simplify, trigsimp
from sympy.parsing.sympy_parser import parse_expr


# -----------------------------
# SAFE PARSER
# -----------------------------
def safe_parse(expr):
    """
    Input is already parsed / normalized into SymPy-compatible syntax.
    Examples:
        "4 - x**2"
        "4 - 4*sin(theta)**2"
        "Integral(tan(theta)**2, theta)"
    """
    if expr is None:
        return None

    if not isinstance(expr, str):
        return expr

    expr = expr.strip().strip('"')

    if expr == "" or expr.lower() == "null":
        return None

    try:
        return parse_expr(expr, evaluate=True)
    except Exception:
        return None


# -----------------------------
# VARIABLE ASSIGNMENT DETECTION
# -----------------------------
def extract_assignment(expr_str):
    """
    Detect strings such as:
        x = 2*sin(theta)
        theta = asin(x/2)

    Returns:
        (lhs_symbol, rhs_expression)
    otherwise:
        (None, None)
    """
    if not isinstance(expr_str, str):
        return None, None

    if "=" not in expr_str:
        return None, None

    left, right = expr_str.split("=", 1)
    left = left.strip()
    right = right.strip()

    lhs = safe_parse(left)
    rhs = safe_parse(right)

    if isinstance(lhs, sp.Symbol) and rhs is not None:
        return lhs, rhs

    return None, None


# -----------------------------
# APPLY STORED SUBSTITUTIONS
# -----------------------------
def apply_saved_substitutions(expr, substitutions):
    if expr is None:
        return None

    try:
        changed = True
        while changed:
            new_expr = expr.subs(substitutions)
            changed = (new_expr != expr)
            expr = new_expr

        return expr
    except Exception:
        return expr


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
            except Exception:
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
    except Exception:
        return False


# -----------------------------
# NUMERICAL CHECK
# -----------------------------
def numerical_equal(e1, e2, trials=5):
    vars_ = list(e1.free_symbols.union(e2.free_symbols))

    if not vars_:
        try:
            return abs(float(e1) - float(e2)) < 1e-6
        except Exception:
            return False

    for _ in range(trials):
        subs = {v: random.uniform(1, 5) for v in vars_}

        try:
            v1 = float(e1.evalf(subs=subs))
            v2 = float(e2.evalf(subs=subs))

            if abs(v1 - v2) > 1e-6:
                return False

        except Exception:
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

    trig_funcs = (sp.sin, sp.cos, sp.tan, sp.sec)
    if any(e1.has(f) or e2.has(f) for f in trig_funcs):
        return "trig_identity"

    if len(e1.free_symbols) != len(e2.free_symbols):
        return "substitution"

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

    if isinstance(e1_raw, sp.Derivative) != isinstance(e2_raw, sp.Derivative):
        return "invalid_derivative_step"

    if isinstance(e1_raw, sp.Integral) != isinstance(e2_raw, sp.Integral):
        return "invalid_integral_step"

    if (e1.has(sp.sin) or e1.has(sp.cos)) and (e2.has(sp.sin) or e2.has(sp.cos)):
        return "incorrect_trig_identity"

    if simplify(e1) != simplify(e2):
        return "algebraic_mismatch"

    return "unknown_error"


# -----------------------------
# VALIDATE SINGLE STEP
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

    e1 = normalize(e1_raw)
    e2 = normalize(e2_raw)

    classification = classify_step(e1_raw, e2_raw, e1, e2)

    if symbolic_equal(e1, e2):
        return {
            "valid": True,
            "method": "symbolic",
            "classification": classification
        }

    if numerical_equal(e1, e2):
        return {
            "valid": True,
            "method": "numerical",
            "classification": classification
        }

    error = diagnose_error(e1_raw, e2_raw, e1, e2)

    return {
        "valid": False,
        "classification": classification,
        "error": error
    }


# -----------------------------
# SPLIT CHAINED EQUATION
# -----------------------------
def split_equation_chain(eq_str):
    """
    Turns:
        "a = b = c"
    into:
        [("a", "b"), ("b", "c")]
    """
    if not isinstance(eq_str, str):
        return []

    parts = [p.strip() for p in eq_str.replace("&=", "=").split("=")]
    parts = [p for p in parts if p]

    pairs = []
    for i in range(len(parts) - 1):
        pairs.append((parts[i], parts[i + 1]))

    return pairs


# -----------------------------
# VALIDATE DERIVATION OBJECT
# -----------------------------
def validate_derivation(derivation):
    substitutions = {}
    validated_steps = []
    valid_count = 0
    total_count = 0

    expression_blocks = derivation.get("expressions", [])

    for block in expression_blocks:
        block_id = block.get("id")
        equations = block.get("equations", [])

        block_results = []

        for equation in equations:
            equation_pairs = split_equation_chain(equation)

            # Single expression without =
            if not equation_pairs:
                block_results.append({
                    "equation": equation,
                    "valid": None,
                    "error": "no_equality_found"
                })
                continue

            for lhs_raw, rhs_raw in equation_pairs:
                lhs_assignment, rhs_assignment_expr = extract_assignment(
                    lhs_raw + "=" + rhs_raw
                )

                previous_substitution = None

                # If this pair is a substitution declaration
                if lhs_assignment is not None:
                    if lhs_assignment in substitutions:
                        previous_substitution = str(substitutions[lhs_assignment])

                    substitutions[lhs_assignment] = rhs_assignment_expr

                    block_results.append({
                        "type": "substitution_update",
                        "variable": str(lhs_assignment),
                        "new_substitution": str(rhs_assignment_expr),
                        "previous_substitution": previous_substitution,
                        "active_substitutions": {
                            str(k): str(v)
                            for k, v in substitutions.items()
                        }
                    })
                    continue

                lhs_expr = safe_parse(lhs_raw)
                rhs_expr = safe_parse(rhs_raw)

                lhs_subbed = apply_saved_substitutions(lhs_expr, substitutions)
                rhs_subbed = apply_saved_substitutions(rhs_expr, substitutions)

                lhs_for_validation = (
                    str(lhs_subbed) if lhs_subbed is not None else lhs_raw
                )
                rhs_for_validation = (
                    str(rhs_subbed) if rhs_subbed is not None else rhs_raw
                )

                result = validate_step(lhs_for_validation, rhs_for_validation)

                result["lhs"] = lhs_raw
                result["rhs"] = rhs_raw
                result["lhs_after_substitution"] = lhs_for_validation
                result["rhs_after_substitution"] = rhs_for_validation
                result["active_substitutions"] = {
                    str(k): str(v)
                    for k, v in substitutions.items()
                }

                block_results.append(result)

                if result.get("valid") is True:
                    valid_count += 1
                if result.get("valid") is not None:
                    total_count += 1

        validated_steps.append({
            "id": block_id,
            "equations": equations,
            "results": block_results
        })

    score = valid_count / total_count if total_count else 0

    return {
        "source_file": derivation.get("source_file"),
        "summary": {
            "total_expression_blocks": len(expression_blocks),
            "validated_relations": total_count,
            "valid_relations": valid_count,
            "invalid_relations": total_count - valid_count,
            "score": score
        },
        "final_substitutions": {
            str(k): str(v)
            for k, v in substitutions.items()
        },
        "steps": validated_steps
    }


# -----------------------------
# JSON OUTPUT
# -----------------------------
def validate_to_json(derivation, filename=None):
    result = validate_derivation(derivation)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    folder = os.path.join(base_dir, "validated")
    os.makedirs(folder, exist_ok=True)

    if filename is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"validation_{timestamp}.json"
    elif not filename.endswith(".json"):
        filename += ".json"

    filepath = os.path.join(folder, filename)

    with open(filepath, "w") as f:
        json.dump(result, f, indent=2)

    return filepath


# -----------------------------
# TEST INPUT
# -----------------------------
if __name__ == "__main__":
    derivation_data = {
        "source_file": "example.tex",
        "expressions": [
            {
                "id": 1,
                "equations": [
                    "x = 2*sin(theta)"
                ]
            },
            {
                "id": 2,
                "equations": [
                    "4 - x**2 = 4 - 4*sin(theta)**2 = 4*cos(theta)**2"
                ]
            },
            {
                "id": 3,
                "equations": [
                    "x**2 = (2*sin(theta))**2 = 4*sin(theta)**2"
                ]
            },
            {
                "id": 4,
                "equations": [
                    "theta = asin(x/2)"
                ]
            },
            {
                "id": 5,
                "equations": [
                    "tan(theta) = x/sqrt(4 - x**2)"
                ]
            },
            {
                "id": 6,
                "equations": [
                    "x = 3"
                ]
            },
            {
                "id": 7,
                "equations": [
                    "x + 1 = 4"
                ]
            }
        ]
    }

    filepath = validate_to_json(derivation_data, "example_validation")
    print(filepath)
