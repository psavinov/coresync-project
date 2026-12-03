"""Statistics for experiments (I-14.10, plans/14 §14.3). Standard library only.

* `sample_size(baseline, mde, alpha, power, comparisons)`: users per arm for a two-sided two-proportion z-test to
  detect an absolute uplift `mde` over `baseline` (Bonferroni-adjusted alpha with several treatment arms). It is
  computed when an experiment starts and then fixed: the pre-registered minimum sample.
* `z_test(...)`: two-proportion z-test (pooled standard error), two-sided p-value.
* `prob_better(...)`: Bayesian P(treatment rate > control rate) with Beta(1, 1) priors, by seeded Monte Carlo
  (deterministic for the same counts).
* `analyse(arms, control, alpha, min_sample)`: one verdict per treatment arm. A **winner** is declared only when
  every arm has reached the pre-registered sample **and** p < alpha / comparisons. Before that the verdict is
  `collecting` whatever the numbers say, which is what keeps peeking from producing false winners.
"""
import math
import random
from statistics import NormalDist

N = NormalDist()
BAYES_DRAWS = 20_000


def sample_size(baseline, mde, alpha=0.05, power=0.8, comparisons=1):
    if not 0 < baseline < 1 or not 0 < baseline + mde < 1 or mde == 0:
        raise ValueError("baseline and baseline + mde must be rates between 0 and 1, mde non-zero")
    p1, p2 = baseline, baseline + mde
    z_a = N.inv_cdf(1 - alpha / comparisons / 2)
    z_b = N.inv_cdf(power)
    pooled = (p1 + p2) / 2
    n = (z_a * math.sqrt(2 * pooled * (1 - pooled)) + z_b * math.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / mde ** 2
    return math.ceil(n)


def z_test(conv_a, n_a, conv_b, n_b):
    """(z, two-sided p) for B vs A; (0.0, 1.0) when it can't be computed (no users, or 0 % / 100 % everywhere)."""
    if not n_a or not n_b:
        return 0.0, 1.0
    p_a, p_b = conv_a / n_a, conv_b / n_b
    pooled = (conv_a + conv_b) / (n_a + n_b)
    se = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    if se == 0:
        return 0.0, 1.0
    z = (p_b - p_a) / se
    return z, 2 * (1 - N.cdf(abs(z)))


def prob_better(conv_a, n_a, conv_b, n_b, draws=BAYES_DRAWS, seed=0):
    rng = random.Random(f"{seed}:{conv_a}:{n_a}:{conv_b}:{n_b}")
    wins = sum(rng.betavariate(conv_b + 1, n_b - conv_b + 1) > rng.betavariate(conv_a + 1, n_a - conv_a + 1)
               for _ in range(draws))
    return wins / draws


def analyse(arms, control, alpha=0.05, min_sample=0, draws=BAYES_DRAWS):
    """`arms` = {variant: (conversions, users)}. Returns {arms: [...], comparisons: [...], winner, verdict}."""
    if control not in arms:
        arms = {control: (0, 0), **arms}
    treatments = [v for v in arms if v != control]
    adjusted = alpha / max(1, len(treatments))
    ready = all(n >= min_sample for _, n in arms.values())
    c_conv, c_n = arms[control]
    comparisons = []
    for variant in treatments:
        conv, n = arms[variant]
        z, p = z_test(c_conv, c_n, conv, n)
        significant = ready and p < adjusted
        comparisons.append({
            "variant": variant, "uplift": round(conv / n - c_conv / c_n, 4) if n and c_n else None,
            "z": round(z, 3), "p_value": round(p, 5), "prob_better": round(prob_better(c_conv, c_n, conv, n, draws), 4) if draws else None,
            "significant": significant,
        })
    better = [c for c in comparisons if c["significant"] and c["uplift"] > 0]
    worse = [c for c in comparisons if c["significant"] and c["uplift"] < 0]
    winner = max(better, key=lambda c: c["uplift"])["variant"] if better else (control if worse and len(worse) ==
                                                                                 len(treatments) else None)
    verdict = "collecting" if not ready else ("winner" if winner else "no_difference")
    return {
        "arms": [{"variant": v, "users": n, "conversions": conv, "rate": round(conv / n, 4) if n else None}
                 for v, (conv, n) in arms.items()],
        "comparisons": comparisons, "alpha": alpha, "adjusted_alpha": round(adjusted, 5),
        "min_sample_per_arm": min_sample, "ready": ready, "winner": winner, "verdict": verdict,
    }
