import pytest

from humanoid_perception.timing import intervals, percentile, stream_report, usable_for_fusion


def steady(n, period, start=100.0):
    return [start + i * period for i in range(n)]


def test_percentile_and_intervals():
    assert percentile([], 0.5) == 0.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 0.5) == 2.0
    assert percentile([1.0, 2.0, 3.0, 4.0], 0.99) == 4.0
    i = intervals(steady(101, 0.002))
    assert i.count == 100
    assert i.mean == pytest.approx(0.002)
    assert i.std == pytest.approx(0.0, abs=1e-9)
    assert intervals([1.0]).count == 0


def test_steady_stream_is_usable():
    t = steady(1000, 0.002)
    r = stream_report(t, [v + 0.001 for v in t])
    assert r.rate_hz == pytest.approx(500.0)
    assert r.backwards == 0 and r.gaps == 0
    assert r.clock_ratio == pytest.approx(1.0)
    assert r.irregular == 0.0
    assert usable_for_fusion(r, 0.01, 0.01) == (True, [])


def test_bursty_delivery_is_not():
    # packets arrive in bursts: 20 ms of silence, then ten at once
    arrivals, t = [], 0.0
    for _ in range(50):
        t += 0.02
        arrivals += [t + k * 1e-5 for k in range(10)]
    stamps = steady(len(arrivals), 0.002)
    r = stream_report(stamps, arrivals)
    assert r.gaps > 0
    assert r.irregular > 0.05
    ok, why = usable_for_fusion(r, 0.01, 0.01)
    assert not ok and any("gaps" in w for w in why)


def test_half_speed_device_clock():
    arrivals = steady(1000, 0.002)
    stamps = steady(1000, 0.001)
    r = stream_report(stamps, arrivals)
    assert r.clock_ratio == pytest.approx(0.5)
    ok, why = usable_for_fusion(r, 0.01, 0.01)
    assert not ok and any("device clock" in w for w in why)


def test_stamps_going_backwards():
    arrivals = steady(10, 0.002)
    stamps = steady(10, 0.002)
    stamps[5] = stamps[3]
    r = stream_report(stamps, arrivals)
    assert r.backwards == 1
    assert not usable_for_fusion(r, 0.01, 0.01)[0]


def test_empty_and_mismatched():
    assert stream_report([], []).messages == 0
    assert not usable_for_fusion(stream_report([], []), 0.01, 0.01)[0]
    with pytest.raises(ValueError):
        stream_report([1.0], [])
    assert "rate_hz" in stream_report(steady(3, 0.1), steady(3, 0.1)).as_dict()
