def pytest_addoption(parser):
    parser.addoption("--ci-shard", type=int, choices=(1, 2), required=True)


def pytest_collection_modifyitems(config, items):
    index = config.getoption("--ci-shard") - 1
    selected = items[index::2]
    deselected = items[1 - index::2]
    config.hook.pytest_deselected(items=deselected)
    items[:] = selected
