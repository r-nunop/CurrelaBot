import unittest
from unittest.mock import Mock, patch

from currelabot.bot.scheduler import calculate_interval_seconds, run_periodic


class TestScheduler(unittest.TestCase):
    def test_calculate_interval_seconds(self) -> None:
        self.assertEqual(calculate_interval_seconds(times_per_day=3), 28800.0)
        self.assertEqual(calculate_interval_seconds(interval_minutes=15), 900.0)
        # interval_minutes tiene prioridad sobre times_per_day
        self.assertEqual(calculate_interval_seconds(times_per_day=3, interval_minutes=2), 120.0)

    def test_calculate_interval_seconds_invalid(self) -> None:
        with self.assertRaises(ValueError):
            calculate_interval_seconds(times_per_day=0)
        with self.assertRaises(ValueError):
            calculate_interval_seconds(interval_minutes=-5)

    @patch("currelabot.bot.scheduler.time.sleep")
    def test_run_periodic_executes_exact_max_runs(self, mock_sleep: Mock) -> None:
        task = Mock()

        run_periodic(task=task, interval_seconds=60.0, max_runs=3)

        self.assertEqual(task.call_count, 3)
        # Duerme entre ejecuciones (1->2 y 2->3), no después de la última
        self.assertEqual(mock_sleep.call_count, 2)
        mock_sleep.assert_called_with(60.0)

    @patch("currelabot.bot.scheduler.time.sleep")
    def test_run_periodic_continues_after_task_error(self, mock_sleep: Mock) -> None:
        task = Mock(side_effect=[RuntimeError("temporal failure"), None])

        run_periodic(task=task, interval_seconds=10.0, max_runs=2)

        self.assertEqual(task.call_count, 2)
        self.assertEqual(mock_sleep.call_count, 1)

    @patch("currelabot.bot.scheduler.time.sleep", side_effect=KeyboardInterrupt)
    def test_run_periodic_stops_cleanly_on_keyboard_interrupt(self, mock_sleep: Mock) -> None:
        task = Mock()

        run_periodic(task=task, interval_seconds=10.0)

        self.assertEqual(task.call_count, 1)
        self.assertEqual(mock_sleep.call_count, 1)

    def test_run_periodic_invalid_interval(self) -> None:
        with self.assertRaises(ValueError):
            run_periodic(task=Mock(), interval_seconds=0)


if __name__ == "__main__":
    unittest.main()
