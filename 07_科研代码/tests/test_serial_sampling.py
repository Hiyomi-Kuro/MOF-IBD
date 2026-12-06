from __future__ import annotations

import unittest

from mof_ibd.serial_sampling import SerialSamplingError, correct_serial_sampling


def row(timepoint: str, time: str, concentration: str, volume: str, sample: str,
        replacement: str, replacement_concentration: str, baseline: str = "") -> dict[str, str]:
    return {
        "series_id": "SYNTHETIC_SERIES",
        "timepoint_id": timepoint,
        "stage_id": "SYNTHETIC_STAGE",
        "time_min": time,
        "upa_concentration_mg_ml": concentration,
        "measurement_status": "quantified",
        "loq_mg_ml": "0.001",
        "vessel_volume_before_sample_ml": volume,
        "sample_volume_ml": sample,
        "replacement_volume_ml": replacement,
        "replacement_upa_concentration_mg_ml": replacement_concentration,
        "replacement_measurement_status": "quantified",
        "replacement_loq_mg_ml": "0.001",
        "baseline_liquid_upa_lower_mg": baseline,
        "baseline_liquid_upa_upper_mg": baseline,
    }


class SerialSamplingTests(unittest.TestCase):
    def test_adds_previous_aliquot_mass_and_subtracts_replacement_drug(self) -> None:
        observations = [
            row("T0", "0", "0.1", "10", "1", "1", "0.01", "1"),
            row("T1", "60", "0.2", "10", "1", "1", "0.01"),
            row("T2", "120", "0.3", "10", "0", "0", "0.01"),
        ]
        result = correct_serial_sampling(observations)
        self.assertAlmostEqual(result[0]["cumulative_net_released_upa_lower_mg"], 0.0)
        self.assertAlmostEqual(result[0]["cumulative_net_released_upa_upper_mg"], 0.0)
        self.assertAlmostEqual(result[1]["cumulative_net_released_upa_lower_mg"], 1.09)
        self.assertAlmostEqual(result[2]["cumulative_net_released_upa_upper_mg"], 2.28)
        self.assertAlmostEqual(result[1]["volume_balance_delta_ml"], 0.0)
        self.assertAlmostEqual(result[2]["prior_sampled_upa_lower_mg"], 0.3)
        self.assertAlmostEqual(result[2]["prior_replacement_upa_lower_mg"], 0.02)

    def test_requires_explicit_replacement_concentration_and_initial_baseline(self) -> None:
        observations = [row("T0", "0", "0.1", "10", "1", "1", "0.01", "1")]
        observations[0]["replacement_measurement_status"] = ""
        with self.assertRaisesRegex(SerialSamplingError, "missing is refused"):
            correct_serial_sampling(observations)
        observations[0]["replacement_measurement_status"] = "quantified"
        observations[0]["baseline_liquid_upa_lower_mg"] = ""
        with self.assertRaisesRegex(SerialSamplingError, "both baseline liquid UPA mass bounds are required"):
            correct_serial_sampling(observations)

    def test_below_loq_concentration_is_propagated_as_an_interval(self) -> None:
        observations = [
            row("T0", "0", "0.1", "10", "1", "0", "0.01", "0"),
            row("T1", "60", "", "10", "0", "0", "0.01"),
        ]
        observations[1]["measurement_status"] = "below_loq"
        observations[1]["loq_mg_ml"] = "0.02"
        result = correct_serial_sampling(observations)
        self.assertAlmostEqual(result[1]["cumulative_net_released_upa_lower_mg"], 0.1)
        self.assertAlmostEqual(result[1]["cumulative_net_released_upa_upper_mg"], 0.3)
        self.assertEqual(observations[1]["upa_concentration_mg_ml"], "")

    def test_refuses_overdraw_and_nonmonotonic_time(self) -> None:
        observations = [row("T0", "0", "0.1", "10", "11", "0", "0.01", "0")]
        with self.assertRaisesRegex(SerialSamplingError, "sampled volume exceeds"):
            correct_serial_sampling(observations)
        observations = [
            row("T0", "10", "0.1", "10", "0", "0", "0.01", "0"),
            row("T1", "5", "0.2", "10", "0", "0", "0.01"),
        ]
        with self.assertRaisesRegex(SerialSamplingError, "time_min must increase"):
            correct_serial_sampling(observations)

    def test_stage_transition_requires_a_new_series_and_baseline(self) -> None:
        observations = [
            row("T0", "0", "0.1", "10", "0", "0", "0.01", "1"),
            row("T1", "60", "0.2", "10", "0", "0", "0.01"),
        ]
        observations[1]["stage_id"] = "SYNTHETIC_INTESTINAL_STAGE"
        with self.assertRaisesRegex(SerialSamplingError, "start a new series_id"):
            correct_serial_sampling(observations)

    def test_quantified_zero_is_rejected_and_explicit_zero_is_censored(self) -> None:
        observations = [row("T0", "0", "0", "10", "0", "0", "0.01", "0")]
        with self.assertRaisesRegex(SerialSamplingError, "must be positive"):
            correct_serial_sampling(observations)
        observations[0]["measurement_status"] = "zero_reported"
        observations[0]["replacement_upa_concentration_mg_ml"] = "0"
        observations[0]["replacement_measurement_status"] = "zero_reported"
        result = correct_serial_sampling(observations)[0]
        self.assertAlmostEqual(result["cumulative_net_released_upa_lower_mg"], 0.0)
        self.assertAlmostEqual(result["cumulative_net_released_upa_upper_mg"], 0.01)


if __name__ == "__main__":
    unittest.main()
