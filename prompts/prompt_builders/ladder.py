"""
ladder.py — the config registry and the "all configs are distinct" guarantee.

fix #7: v2's five "configs" were secretly nested/cumulative and two of them
(chain_of_thought and dkb_cot) produced byte-identical prompts. Here the ladder
is explicit and every stage is checked, at runtime, to produce a prompt that
differs from every other stage's — for the actual query being evaluated.

  build_system_prompt(config)         -> system prompt string for a stage
  build_full_prompt(config, nl_query) -> system prompt + user turn (what the
                                          model actually sees end-to-end)
  assert_all_configs_distinct(sample) -> raises AssertionError if any two
                                          configs collide; called at run start.
"""
from config import CONFIG_LADDER, NAIVE_CONFIGS
from prompt_builders.schema_grounded import build as _schema_grounded
from prompt_builders.few_shot import build as _few_shot
from prompt_builders.dkb import build as _dkb
from prompt_builders.cot import build as _cot
from prompt_builders.naive_few_shot import build as _naive_few_shot
from prompt_builders.naive_cot import build as _naive_cot

_BUILDERS = {
    'schema_grounded': _schema_grounded,
    'few_shot': _few_shot,
    'dkb': _dkb,
    'cot': _cot,
    # naive_few_shot / naive_cot are standalone baselines, NOT part of the
    # cumulative ladder (see PAPER_METHODS.md §8) -- registered here for
    # prompt building/dispatch, but deliberately excluded from CONFIG_LADDER
    # so they're not swept in by anything that iterates the ladder itself.
    'naive_few_shot': _naive_few_shot,
    'naive_cot': _naive_cot,
}


def build_system_prompt(config: str) -> str:
    if config not in _BUILDERS:
        raise ValueError(f"Unknown config '{config}'. Known: {list(_BUILDERS)}")
    return _BUILDERS[config]()


def user_turn(nl_query: str) -> str:
    """The user message appended after the (config-specific) system prompt."""
    return f"Question: {nl_query}\nCypher:"


def build_full_prompt(config: str, nl_query: str) -> str:
    """The complete prompt the model is conditioned on, system + user turn."""
    return build_system_prompt(config) + "\n\n" + user_turn(nl_query)


def assert_all_configs_distinct(sample_query: str = "What is the average PM2.5 in Osaka in 2024?"):
    """Guarantee no two configs (ladder OR naive) produce an identical prompt.

    Raises AssertionError on any collision, across EVERY registered config —
    not just the ladder — so a naive_* baseline accidentally colliding with a
    ladder stage (or with the other naive baseline) is caught too. Also
    sanity-checks the intended additive ordering WITHIN the ladder only
    (each stage's system prompt is strictly longer than the one below it);
    the naive configs are standalone, not part of that ordering, and are
    deliberately excluded from the monotonicity check.
    """
    all_configs = list(CONFIG_LADDER) + list(NAIVE_CONFIGS)
    prompts = {c: build_full_prompt(c, sample_query) for c in all_configs}

    # Pairwise distinctness across every registered config.
    seen = {}
    for cfg, p in prompts.items():
        if p in seen:
            raise AssertionError(
                f"Config '{cfg}' produces an identical prompt to '{seen[p]}' "
                f"— a duplicate config (this is the v2 bug)."
            )
        seen[p] = cfg

    # Additive monotonicity along the declared ladder order (ladder only).
    lengths = [(c, len(build_system_prompt(c))) for c in CONFIG_LADDER]
    for (c_prev, l_prev), (c_next, l_next) in zip(lengths, lengths[1:]):
        if l_next <= l_prev:
            raise AssertionError(
                f"Ladder not additive: '{c_next}' ({l_next} chars) is not longer "
                f"than '{c_prev}' ({l_prev} chars); a stage may be missing content."
            )
    return True


if __name__ == '__main__':
    print("Ablation ladder + naive-baseline distinctness check")
    for c in list(CONFIG_LADDER) + list(NAIVE_CONFIGS):
        print(f"  {c:16s} system prompt: {len(build_system_prompt(c)):6d} chars")
    assert_all_configs_distinct()
    print("PASS — all configs produce distinct prompts; ladder stages are additively nested.")
