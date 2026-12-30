import pytest

from humanoid_perception.tools.record import record_command, topics_of


def test_older_distros_take_plain_topics():
    cmd = record_command("humble", "mcap", "zstd_fast", "bag1", ["/a", "/b"])
    assert cmd == ["ros2", "bag", "record", "-s", "mcap", "--storage-preset-profile", "zstd_fast", "-o", "bag1",
                   "/a", "/b"]


def test_newer_distros_want_the_topics_option():
    cmd = record_command("jazzy", "mcap", "", "bag1", ["/a"])
    assert cmd == ["ros2", "bag", "record", "-s", "mcap", "-o", "bag1", "--topics", "/a"]
    assert record_command("", "mcap", "", "bag1", ["/a"])[-2:] == ["--topics", "/a"]


def test_refuses_nothing_to_record():
    with pytest.raises(ValueError):
        record_command("jazzy", "mcap", "", "bag1", [])
    with pytest.raises(ValueError):
        record_command("jazzy", "mcap", "", "", ["/a"])


def test_topic_sets():
    config = {"sets": {"camera": ["/c/depth", "/c/color"], "cloud": ["/cloud"]}}
    assert topics_of(config, "cloud") == ["/cloud"]
    with pytest.raises(ValueError):
        topics_of(config, None)
    with pytest.raises(ValueError):
        topics_of(config, "nope")
    assert topics_of({"sets": {"only": ["/x"]}}, None) == ["/x"]
    with pytest.raises(ValueError):
        topics_of({}, None)
