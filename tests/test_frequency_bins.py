"""Frequency bins shown instead of exact frequencies; no database required."""

import pytest

from utils.frequency_bins import frequency_bins, frequency_bin, bin_range

EDGES = (0.05, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90, 0.95)  # Fixed test policy, independent of deployment configuration.


def test_labels():
    labels = [label for _, _, label in frequency_bins(EDGES)]
    assert labels[0] == "5% to <10%"
    assert labels[4] == "40% to <50%"
    assert labels[-1] == "90% to 95%"
    assert len(labels) == 10


@pytest.mark.parametrize("frequency, label", [
    (0.05, "5% to <10%"),
    (0.0999, "5% to <10%"),
    (0.10, "10% to <20%"),
    (0.5, "50% to <60%"),
    (0.9, "90% to 95%"),
    (0.95, "90% to 95%"),
])
def test_frequency_bin(frequency, label):
    assert frequency_bin(frequency, EDGES) == label


@pytest.mark.parametrize("frequency", [0.0499, 0.9501])
def test_frequency_outside_bins(frequency):
    with pytest.raises(ValueError):
        frequency_bin(frequency, EDGES)


def test_bin_range():
    assert bin_range("10% to <20%", "30% to <40%", EDGES) == (0.10, 0.40, False)
    assert bin_range("80% to <90%", "90% to 95%", EDGES) == (0.80, 0.95, True)
    assert bin_range("5% to <10%", "5% to <10%", EDGES) == (0.05, 0.10, False)
