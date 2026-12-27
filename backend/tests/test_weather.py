from trips.providers import weather


def test_short_trips_keep_the_fine_grid():
    assert weather.grid_step([(40.0, -90.0 + i / 10) for i in range(100)]) == 0.1


def test_long_trips_are_read_on_a_coarser_grid_that_fits_the_allowance():
    points = [(40.0, -120.0 + i / 20) for i in range(1100)]  # 1100 cells at 0.1 degrees or more
    step = weather.grid_step(points)
    assert step > 0.1
    assert len({weather.grid_key(point, step) for point in points}) <= weather.MAX_LOCATIONS
