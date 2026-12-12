import tomllib

from mp1.judge import CHECKS_VERSION, SplitPrompt, checks_version


def test_code_checks_switch_names_the_checks_version():
    split = SplitPrompt(**tomllib.load(open("prompts/judge_v20s.toml", "rb")))
    assert split.code_checks is False
    assert checks_version(split) == "none"
    assert checks_version(None) == CHECKS_VERSION
    on = SplitPrompt(**tomllib.load(open("prompts/judge_v20.toml", "rb")))
    assert on.code_checks is True and checks_version(on) == CHECKS_VERSION