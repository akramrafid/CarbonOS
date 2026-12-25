"""H-10: an unknown crop label used to become the first disease on the list."""
import ast
import os
import unittest

MAIN = os.path.join(os.path.dirname(__file__), "..", "inference", "main.py")


def load():
    """Take the pure function out of main.py without importing torch."""
    tree = ast.parse(open(MAIN, encoding="utf-8").read())
    wanted = {"DISEASE_MAPS", "NOT_IDENTIFIED", "normalize_crop_answer"}
    body = [n for n in tree.body if getattr(n, "name", None) in wanted
            or (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in wanted)]
    scope = {}
    exec(compile(ast.Module(body, []), MAIN, "exec"), scope)
    return scope["normalize_crop_answer"]


class CropAnswerTest(unittest.TestCase):
    def test_only_known_labels_survive(self):
        answer = load()
        self.assertEqual(answer({"species": "rice", "disease": "BLAST", "confidence": 0.7}, "rice")["disease"], "blast")
        for bad in ({"disease": "smut", "confidence": 0.9}, {}, {"species": "banana", "disease": "blast", "confidence": 0.9},
                    {"disease": None}, {"disease": "Not identified", "confidence": 1}):
            got = answer(bad, "rice")
            self.assertEqual((got["disease"], got["confidence"], got["species"]), ("Not identified", None, "rice"), bad)

    def test_confidence_is_never_invented(self):
        answer = load()
        for c in (None, "high", 92, -1):
            self.assertIsNone(answer({"disease": "blast", "confidence": c}, "rice")["confidence"])


if __name__ == "__main__":
    unittest.main()
