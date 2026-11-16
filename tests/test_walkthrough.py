"""Tests for the pure helper functions in bdb27.walkthrough (no data files needed)."""

import math

import polars as pl

from bdb27.walkthrough import path_length, sensor_forty_time


def test_path_length_follows_the_path_not_the_straight_line():
    # a 3-4-5 triangle: out 3 yards in x, then 4 yards in y -> 7 yards walked
    df = pl.DataFrame({"x": [0.0, 3.0, 3.0], "y": [0.0, 0.0, 4.0]})
    assert path_length(df).tolist() == [0.0, 3.0, 7.0]


def test_sensor_forty_time_interpolates_between_frames():
    # runs 10 yards per second from x=10: reaches x=50 at exactly 4.0 s
    df = pl.DataFrame({"t": [i * 0.1 for i in range(46)], "x": [10.0 + i for i in range(46)]})
    assert math.isclose(sensor_forty_time(df), 4.0, abs_tol=1e-9)


def test_sensor_forty_time_is_nan_if_trace_stops_short():
    df = pl.DataFrame({"t": [0.0, 0.1, 0.2], "x": [10.0, 11.0, 12.0]})
    assert math.isnan(sensor_forty_time(df))
