"""Check that the six authored routes are driveable using normal steering."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source"))
from engine import COURSES, Race


class RaceTests(unittest.TestCase):
    def test_courses_can_be_finished_in_time(self):
        for i in range(len(COURSES)):
            with self.subTest(course=i):
                race = Race(i)
                race.state = "racing"
                for _ in range(60 * 60):
                    x, y, _ = race.course.points[race.checkpoint + 1]
                    ax = (x + 0.35 - race.x) * 3 - race.vx * 0.7
                    ay = (y + 0.35 - race.y) * 3 - race.vy * 0.7
                    race.step(1 / 60, (ax - ay) * 1.38, (ax + ay) * 0.48)
                    if race.state != "racing":
                        break
                self.assertEqual(race.state, "won")
                self.assertLess(race.time, race.course.limit)

    def test_pause_fall_and_timeout(self):
        race = Race(0)
        race.state = "paused"
        race.step(10, 1, 1)
        self.assertEqual(race.time, 0)
        race.state = "racing"
        race.x = -10
        race.step(0.02, 0, 0)
        self.assertEqual((race.x, race.y, race.falls), (0, 0, 1))
        self.assertGreaterEqual(race.time, 2)
        race.step(race.course.limit, 0, 0)
        self.assertEqual(race.state, "timeout")


if __name__ == "__main__":
    unittest.main()
