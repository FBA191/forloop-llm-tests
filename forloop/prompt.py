"""Prompt templates.
GENERIC: Zhao et al. (ISSTA 2026) / Yang et al. (ASE 2024), Fig. 2 (unchanged).
LOOP:    the same text plus one paragraph that asks for tests aimed at for-loop faults.
Only this paragraph differs between the two variants, so any difference is due to it."""
GENERIC = (
    "You are a professional who writes Java test methods. Please help me write some unit tests in Java "
    "language, details are listed below:\n```\n{code}\n```\n"
    "Please write some unit tests in Java 11 and Junit 4 with maximizing both branch and line coverage. "
    "Please ensure that the output format is Markdown, and no explanations needed."
)
LOOP_GUIDANCE = (
    "Pay special attention to every for loop in the code. Write tests that would fail if a for loop were "
    "slightly wrong: include inputs where the loop runs zero times, exactly once, and its maximum number of "
    "times, and inputs at the exact first and last iteration, so that an off-by-one error in the loop bound, "
    "a wrong comparison operator, a wrong starting value, a wrong step, or a wrong initial value of an "
    "accumulator would be detected. "
)
LOOP = (
    "You are a professional who writes Java test methods. Please help me write some unit tests in Java "
    "language, details are listed below:\n```\n{code}\n```\n"
    "Please write some unit tests in Java 11 and Junit 4 with maximizing both branch and line coverage. "
    + LOOP_GUIDANCE +
    "Please ensure that the output format is Markdown, and no explanations needed."
)
TEMPLATE = GENERIC  # backward compatible name
VARIANTS = {'generic': GENERIC, 'loop': LOOP}
def build(code, variant='generic'): return VARIANTS[variant].format(code=code)
