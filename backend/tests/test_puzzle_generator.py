import unittest

from services.puzzle_generator import validate_puzzle


def puzzle(question, answer="32", hint="Double each number.", explanation="Each value is twice the one before it."):
    return {
        "title": "Growing Sequence",
        "question": question,
        "answer": answer,
        "hint": hint,
        "explanation": explanation,
    }


class PuzzleValidationTests(unittest.TestCase):
    def test_rejects_sequence_without_numbers(self):
        item = puzzle("Sequence Pattern — what is the next number in the sequence?")
        with self.assertRaisesRegex(ValueError, "does not provide its numbers"):
            validate_puzzle(item, 1)

    def test_rejects_missing_visual_or_physical_context(self):
        item = puzzle("What is written on the vial?", answer="cure", hint="Labelling mistake.")
        with self.assertRaisesRegex(ValueError, "missing visual or physical context"):
            validate_puzzle(item, 1)

    def test_rejects_question_without_enough_clues(self):
        item = puzzle("A locked box has a code. What is the code?", answer="7", hint="Try the code.")
        with self.assertRaisesRegex(ValueError, "without enough clues"):
            validate_puzzle(item, 1)

    def test_accepts_complete_sequence_puzzle(self):
        item = puzzle(
            "Sequence Pattern: 2, 4, 8, 16, ? What number comes next?",
            answer="32",
            hint="Double the previous number.",
            explanation="Each number doubles, so sixteen becomes thirty-two.",
        )
        result = validate_puzzle(item, 1)
        self.assertEqual(result["answer"], "32")

    def test_rejects_sequence_with_answer_that_does_not_follow_its_rule(self):
        item = puzzle(
            "Sequence Pattern: 2, 4, 8, 16, ? What number comes next?",
            answer="31",
            hint="Double each term.",
            explanation="Doubling sixteen gives thirty-one.",
        )
        with self.assertRaisesRegex(ValueError, "does not match its sequence"):
            validate_puzzle(item, 1)

    def test_rejects_lab_sample_id_without_sample_records(self):
        item = puzzle(
            "What is the ID of the sample with the label 'Sample 1'?",
            answer="482",
            hint="Check the sample label.",
            explanation="The label identifies the sample ID.",
        )
        with self.assertRaisesRegex(ValueError, "data that is not included"):
            validate_puzzle(item, 1)

    def test_rejects_missing_tables_charts_lists_and_records(self):
        questions = (
            "According to the table, which item has the largest value?",
            "What value is shown in the chart?",
            "Which word appears in the following list?",
            "What is the ID of the record with label A?",
        )
        for question in questions:
            with self.subTest(question=question):
                with self.assertRaises(ValueError):
                    validate_puzzle(puzzle(question), 1)

    def test_rejects_hint_that_introduces_unprovided_clue(self):
        item = puzzle(
            "A pattern begins 3, 6, 12, 24. What comes next?",
            answer="48",
            hint="Double 5 to continue.",
            explanation="The values double each time, giving forty-eight.",
        )
        with self.assertRaisesRegex(ValueError, "hint introduces numbers"):
            validate_puzzle(item, 1)

    def test_accepts_sample_identification_when_records_are_in_question(self):
        item = puzzle(
            "Sample 1 has ID 482, and Sample 2 has ID 739. What is the ID of Sample 1?",
            answer="482",
            hint="Match the sample number to its ID.",
            explanation="The question states that Sample 1 has ID 482.",
        )
        result = validate_puzzle(item, 1)
        self.assertEqual(result["answer"], "482")

    def test_rejects_hint_that_refers_to_absent_table(self):
        item = puzzle(
            "Sample 1 has ID 482, and Sample 2 has ID 739. What is the ID of Sample 1?",
            answer="482",
            hint="Read the table carefully.",
            explanation="The question states that Sample 1 has ID 482.",
        )
        with self.assertRaisesRegex(ValueError, "hint refers to an absent table"):
            validate_puzzle(item, 1)

    def test_rejects_underdetermined_rat_hole_variable(self):
        item = puzzle(
            "A rat is trapped in a box with a small hole. If the hole is 2 cm in diameter, and the rat can fit through a hole with a diameter of x cm, what is the value of x?",
            answer="2", hint="The rat can fit.",
            explanation="The rat fits through the hole.",
        )
        with self.assertRaisesRegex(ValueError, "unconstrained variable"):
            validate_puzzle(item, 1)

    def test_rejects_ratio_without_part_mapping(self):
        item = puzzle(
            "A recipe for a potion requires a ratio of 2:3:5. If 2 cups of a substance are added, how many cups of the substance should be used for the third part of the ratio?",
            answer="5", hint="Scale the ratio carefully.",
            explanation="The third ratio part is five.",
        )
        with self.assertRaisesRegex(ValueError, "without mapping its parts"):
            validate_puzzle(item, 1)

    def test_accepts_valid_arithmetic_and_checks_answer(self):
        item = puzzle(
            "A lab assistant's schedule lists 3 appointments per day. If there are 7 days in the week, how many appointments are scheduled?",
            answer="21", hint="Multiply the daily appointments by the days.",
            explanation="Three appointments per day for seven days gives 21 appointments.",
        )
        result = validate_puzzle(item, 1)
        self.assertEqual(result["answer"], "21")

    def test_accepts_explicit_sum_with_correct_answer(self):
        item = puzzle(
            "What number is the sum of 5 and 7?",
            answer="12", hint="Add the numbers together.",
            explanation="Five plus seven equals twelve.",
        )
        self.assertEqual(validate_puzzle(item, 1)["answer"], "12")

    def test_rejects_explicit_sum_with_wrong_stored_answer(self):
        item = puzzle(
            "What number is the sum of 5 and 7?",
            answer="13", hint="Add the numbers together.",
            explanation="Five plus seven equals thirteen.",
        )
        with self.assertRaisesRegex(ValueError, "does not match the arithmetic"):
            validate_puzzle(item, 1)

    def test_rejects_arithmetic_with_incorrect_answer(self):
        item = puzzle(
            "A lab assistant's schedule lists 3 appointments per day. If there are 7 days in the week, how many appointments are scheduled?",
            answer="22", hint="Multiply the daily appointments by the days.",
            explanation="Three appointments per day for seven days gives 22 appointments.",
        )
        with self.assertRaisesRegex(ValueError, "does not match the arithmetic"):
            validate_puzzle(item, 1)

    def test_rejects_hint_that_only_repeats_question(self):
        item = puzzle(
            "A pattern begins 3, 6, 12, 24. What number comes next?",
            answer="48", hint="What number comes next?",
            explanation="Each number doubles, so the next number is 48.",
        )
        with self.assertRaisesRegex(ValueError, "hint only repeats"):
            validate_puzzle(item, 1)


if __name__ == "__main__":
    unittest.main()
