from importlib import import_module

SOURCE_REWARD = "padash-gelodi-5040-9azar"


def get_requirements(slot_jdt):
    source = import_module(f"Rewards.{SOURCE_REWARD}.requirements")
    return source.get_requirements(slot_jdt)
