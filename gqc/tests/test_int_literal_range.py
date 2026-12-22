"""Regression coverage for gamequeer#363: an int literal outside the on-cart
signed 32-bit range (t_gq_int) used to crash `gqc compile` with a raw
`struct.error` / `OverflowError` traceback from `to_bytes()` at link time.
It must now be rejected with a source-located diagnostic instead.

The accepted boundaries stay unchanged: a literal that fits after compile-time
folding (e.g. `-2147483648`, whose raw positive token `2147483648` is itself
out of range) and an expression whose *result* would overflow but whose
literal operands fit (e.g. `2147483647 + 1`, which is left unfolded) both
still compile.
"""

from .support import reset_compiler_state  # noqa: F401  (keeps in-process state fresh if reused)

GAME_HEADER = 'game { id = 1; title := "T"; author := "A"; starting_stage = start; }\n'


def game_with_stage(body: str, decls: str = "") -> str:
    return f"{GAME_HEADER}{decls}\nstage start {{ event enter {{ {body} }} }}\n"


def assert_no_traceback(stderr: str):
    assert "Traceback" not in stderr, f"raw Python traceback leaked to stderr:\n{stderr}"


def test_int_default_above_int32_max_rejects(compile_gq):
    source = game_with_stage("", "volatile { int x = 5000000000; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 1
    assert "Integer literal 5000000000 is out of range for a" in stderr
    assert "32-bit int (t_gq_int)" in stderr
    assert_no_traceback(stderr)


def test_int_default_below_int32_min_rejects(compile_gq):
    source = game_with_stage("", "volatile { int x = -2147483649; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 1
    assert "Integer literal -2147483649 is out of range for a" in stderr
    assert "32-bit int (t_gq_int)" in stderr
    assert_no_traceback(stderr)


def test_int_literal_assignment_above_int32_max_rejects(compile_gq):
    source = game_with_stage("x = 5000000000;", "volatile { int x = 0; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 1
    assert "Integer literal 5000000000 is out of range for a" in stderr
    assert "32-bit int (t_gq_int)" in stderr
    assert_no_traceback(stderr)


def test_int_literal_assignment_below_int32_min_rejects(compile_gq):
    source = game_with_stage("x = -2147483649;", "volatile { int x = 0; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 1
    assert "Integer literal 2147483649 is out of range for a" in stderr
    assert "32-bit int (t_gq_int)" in stderr
    assert_no_traceback(stderr)


def test_out_of_range_literal_inside_larger_expression_rejects(compile_gq):
    source = game_with_stage("x = 5000000000 + 1;", "volatile { int x = 0; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 1
    assert "Integer literal 5000000000 is out of range for a" in stderr
    assert "32-bit int (t_gq_int)" in stderr
    assert_no_traceback(stderr)


def test_int_default_at_int32_boundaries_accepts(compile_gq):
    source = game_with_stage(
        "",
        "volatile { int lo = -2147483648; int hi = 2147483647; }",
    )
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 0, stderr
    assert_no_traceback(stderr)


def test_int_literal_at_int32_min_accepts(compile_gq):
    source = game_with_stage("x = -2147483648;", "volatile { int x = 0; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 0, stderr
    assert_no_traceback(stderr)


def test_expression_overflowing_at_runtime_still_accepts(compile_gq):
    # 2147483647 + 1 overflows t_gq_int as a *result*, but both literal
    # operands fit, and folding declines, so it stays an ordinary ADDBY.
    source = game_with_stage("x = 2147483647 + 1;", "volatile { int x = 0; }")
    exit_code, stderr, _ = compile_gq(source)
    assert exit_code == 0, stderr
    assert_no_traceback(stderr)
