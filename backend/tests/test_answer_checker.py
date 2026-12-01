import unittest

from services.answer_checker import answers_match


class AnswerCheckerTests(unittest.TestCase):
    def test_clock_answer_accepts_number_and_equivalent_minute_units(self):
        question = "A clock strikes 10:47:15. If the clock strikes 10:00:00, what is the duration of 47 minutes?"
        for answer in ("47", "47 minutes", "47 min", "  47 MIN. "):
            with self.subTest(answer=answer):
                self.assertTrue(answers_match("47 minutes", answer, question))

    def test_numeric_and_number_word_answers_are_equivalent(self):
        self.assertTrue(answers_match("21", "twenty-one", "How many appointments?"))
        self.assertTrue(answers_match("21 appointments", "21", "How many appointments?"))

    def test_units_are_not_ignored_when_they_change_meaning(self):
        self.assertFalse(answers_match("47 minutes", "47 seconds", "What duration in minutes?"))
        self.assertFalse(answers_match("21", "22", "How many appointments?"))
        self.assertFalse(answers_match("cure", "treatment", "What word is shown?"))

    def test_whitespace_case_and_punctuation_are_normalized(self):
        self.assertTrue(answers_match("Blue key", "  BLUE, KEY! "))


if __name__ == "__main__":
    unittest.main()
