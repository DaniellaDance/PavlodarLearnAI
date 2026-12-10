import csv
import json
import unittest
from pathlib import Path

from app.leak import is_same_answer
from app.tutor import reference_json

ROOT = Path(__file__).resolve().parents[1]
SUBJECTS = {"math", "physics", "chemistry", "informatics"}
LANGUAGES = {"ru", "kk"}


def read_rows(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def task_key(row):
    return (row["subject"], row["language"], " ".join(row["task"].casefold().split()))


class DatasetContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.train = read_rows("train.csv")
        cls.check = read_rows("check.csv")

    def test_expected_dataset_sizes_and_columns(self):
        self.assertEqual(len(self.train), 2000)
        self.assertEqual(len(self.check), 100)
        expected = {
            "id", "subject", "level", "topic", "language", "task",
            "correct_answer", "student_answer", "is_correct", "error_type",
            "ref_diagnosis", "ref_hints", "ref_check",
        }
        for row in self.train + self.check:
            self.assertTrue(expected.issubset(row))

    def test_ids_are_unique_within_each_file(self):
        for rows in (self.train, self.check):
            ids = [row["id"] for row in rows]
            self.assertEqual(len(ids), len(set(ids)))

    def test_labels_match_student_answers(self):
        for row in self.train + self.check:
            self.assertEqual(
                row["is_correct"] == "true",
                is_same_answer(row["student_answer"], row["correct_answer"]),
                msg=f"Incorrect is_correct label for row {row['id']}",
            )

    def test_every_reference_target_has_two_to_four_nonempty_hints(self):
        for row in self.train + self.check:
            target = json.loads(reference_json(row))
            hints = target["hint_steps"]
            self.assertGreaterEqual(len(hints), 2, msg=f"Too few hints: {row['id']}")
            self.assertLessEqual(len(hints), 4, msg=f"Too many hints: {row['id']}")
            self.assertTrue(all(h.strip() for h in hints), msg=f"Blank hint: {row['id']}")
            self.assertTrue(target["diagnosis"].strip(), msg=f"Blank diagnosis: {row['id']}")
            self.assertTrue(target["check_question"].strip(), msg=f"Blank check: {row['id']}")

    def test_check_tasks_do_not_overlap_training_tasks(self):
        train_keys = {task_key(row) for row in self.train}
        overlap = [row["id"] for row in self.check if task_key(row) in train_keys]
        self.assertEqual(overlap, [])

    def test_all_subject_language_pairs_are_present(self):
        expected = {(subject, language) for subject in SUBJECTS for language in LANGUAGES}
        for rows in (self.train, self.check):
            actual = {(row["subject"], row["language"]) for row in rows}
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
