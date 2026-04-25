# Full Validation Code (OUTPUT-COMPATIBLE FIX)

import os
import json
import random
from datetime import datetime

import sympy as sp
from sympy import simplify, trigsimp, Eq
from sympy.parsing.sympy_parser import parse_expr


# =========================================================
# SAFE PARSER
# =========================================================
def safe_parse(expr):
    if expr is None:
        return None

    if isinstance(expr, sp.Basic):
        return expr

    if not isinstance(expr, str):
        return None

    expr = expr.strip().strip('"')

    if expr == "" or expr.lower() == "null":
        return None

    try:
        return parse_expr(expr, evaluate=True)
    except Exception:
        return None


# =========================================================
# SUBSTITUTIONS
# =========================================================
def apply_saved_substitutions(expr, substitutions):
    if expr is None:
        return None

    try:
        return expr.subs(substitutions, simultaneous=True)
    except Exception:
        return expr


# =========================================================
# NORMALIZATION
# =========================================================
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

        return simplify(trigsimp(expr))
    except Exception:
        return expr


# =========================================================
# SYMBOLIC EQUALITY
# =========================================================
def symbolic_equal(e1, e2):
    try:
        return simplify(trigsimp(e1 - e2)) == 0
    except Exception:
        return False


# =========================================================
# NUMERICAL EQUALITY
# =========================================================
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


# =========================================================
# CLASSIFICATION (UNCHANGED OUTPUT SCHEMA)
# =========================================================
def classify_step(e1_raw, e2_raw, e1, e2):
    if isinstance(e1_raw, sp.Derivative) or isinstance(e2_raw, sp.Derivative):
        return "derivative"

    if isinstance(e1_raw, sp.Integral) or isinstance(e2_raw, sp.Integral):
        return "integral"

    if e1 is not None and e2 is not None:
        if e1.has(sp.sin, sp.cos) or e2.has(sp.sin, sp.cos):
            return "trig_identity"

    return "algebraic"


# =========================================================
# ASSIGNMENT DETECTION
# =========================================================
def extract_assignment(expr_str):
    if not isinstance(expr_str, str):
        return None, None

    if "=" not in expr_str:
        return None, None

    left, right = expr_str.split("=", 1)

    lhs = safe_parse(left)
    rhs = safe_parse(right)

    if isinstance(lhs, sp.Symbol) and rhs is not None:
        return lhs, rhs

    return None, None


# =========================================================
# STEP VALIDATION (UNCHANGED OUTPUT FORMAT)
# =========================================================
def validate_step(lhs_expr, rhs_expr):
    e1_raw = lhs_expr
    e2_raw = rhs_expr

    e1 = normalize(e1_raw)
    e2 = normalize(e2_raw)

    if e1 is None or e2 is None:
        return {
            "valid": None,
            "classification": "invalid",
            "error": "null_expression"
        }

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

    return {
        "valid": False,
        "classification": classification,
        "error": "algebraic_mismatch"
    }


# =========================================================
# MAIN VALIDATION ENGINE
# =========================================================
def validate_derivation(data):
    substitutions = {}

    validated_steps = []

    valid_count = 0
    total_count = 0

    blocks = [{
        "id": 1,
        "equations": data.get("parsed_equations", [])
    }]

    for block in blocks:
        block_results = []

        for item in block["equations"]:

            # -------------------------
            # SYMPY INPUT HANDLING
            # -------------------------
            if isinstance(item, dict):
                expr = item.get("sympy")

                if isinstance(expr, dict):
                    block_results.append({
                        "valid": None,
                        "classification": "invalid",
                        "error": "null_expression",
                        "lhs": item.get("original"),
                        "rhs": None
                    })
                    total_count += 1
                    continue

                expr = safe_parse(expr)

            else:
                expr = safe_parse(item)

            if expr is None:
                block_results.append({
                    "valid": None,
                    "classification": "invalid",
                    "error": "null_expression",
                    "lhs": str(item),
                    "rhs": None
                })
                total_count += 1
                continue

            # -------------------------
            # SUBSTITUTIONS (Eq ONLY)
            # -------------------------
            if isinstance(expr, Eq):
                lhs, rhs = expr.lhs, expr.rhs

                # assignment
                if isinstance(lhs, sp.Symbol):
                    substitutions[lhs] = rhs

                    block_results.append({
                        "valid": True,
                        "classification": "substitution",
                        "error": None,
                        "lhs": str(lhs),
                        "rhs": str(rhs)
                    })

                    valid_count += 1
                    total_count += 1
                    continue

                lhs = apply_saved_substitutions(lhs, substitutions)
                rhs = apply_saved_substitutions(rhs, substitutions)

                result = validate_step(lhs, rhs)

                result["lhs"] = str(expr.lhs)
                result["rhs"] = str(expr.rhs)

            else:
                result = {
                    "valid": True,
                    "classification": "identity",
                    "method": "direct_eval"
                }

            block_results.append(result)

            if result.get("valid") is True:
                valid_count += 1
            if result.get("valid") is not None:
                total_count += 1

        validated_steps.append({
            "id": block["id"],
            "results": block_results
        })

    score = valid_count / total_count if total_count else 0

    return {
        "summary": {
            "validated_relations": total_count,
            "valid_relations": valid_count,
            "invalid_relations": total_count - valid_count,
            "score": score
        },
        "steps": validated_steps
    }


# =========================================================
# JSON OUTPUT (UNCHANGED)
# =========================================================
def validate_to_json(input_file, output=None):
    with open(input_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    result = validate_derivation(data)

    if output is None:
        output = f"validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    os.makedirs("validated", exist_ok=True)
    path = os.path.join("validated", output)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    return path


# =========================================================
# CLI
# =========================================================
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("input_file")
    parser.add_argument("--output")

    args = parser.parse_args()

    out = validate_to_json(args.input_file, args.output)
    print("Wrote:", out)