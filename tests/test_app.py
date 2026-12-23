"""Run with:  python -m unittest discover tests"""

import shutil
import tempfile
import unittest
from pathlib import Path

from src.service import CampusIQ
from src.storage import DATA_FOLDER
from src.structures.bst import BST


class CampusIQTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        folder = Path(self.temporary.name)
        for name in ("knowledge_base.json", "campus_graph.json", "search_settings.json"):
            shutil.copy(DATA_FOLDER / name, folder / name)
        self.app = CampusIQ(folder)

    def tearDown(self):
        self.temporary.cleanup()

    def test_every_question_finds_itself(self):
        for record in self.app.kb.all_records():
            result = self.app.ask("t", record["question"])
            self.assertEqual(result["record"]["id"], record["id"], record["question"])

    def test_add_edit_delete_and_undo_stay_in_step(self):
        fields = dict(question="Is there a zebra club?", answer="No.", topic="Test",
                      keywords=["zebra"], node="library", source="")
        record = self.app.add_record(fields)
        self.app.edit_record(record["id"], dict(fields, question="Is there a giraffe club?", keywords=["giraffe"]))
        self.assertEqual(self.app.kb.trie.starts_with("zeb"), [])
        self.app.delete_record(record["id"])
        self.assertIsNone(self.app.kb.get(record["id"]))
        self.app.undo()   # delete
        self.app.undo()   # edit
        self.assertTrue(self.app.kb.trie.starts_with("zeb"))
        self.app.undo()   # add
        self.assertIsNone(self.app.kb.get(record["id"]))
        self.assertEqual(self.app.kb.records.count, self.app.kb.by_question.size)

    def test_queue_and_triage(self):
        self.app.ask("t", "Is there a swimming pool?")
        self.app.ask("t", "Is there a swimming pool?")
        items = self.app.triage.queue.to_list()
        self.assertEqual((len(items), items[0]["times_asked"]), (1, 2))
        self.app.dismiss(items[0]["id"])
        self.assertEqual(self.app.triage.heap.size(), 0)
        self.app.undo()
        self.assertEqual(self.app.triage.heap.size(), 1)

    def answer_id(self, question):
        record = self.app.ask(question, question)["record"]
        return record and record["id"]

    def test_understands_the_subject(self):
        expected = {"can i keep cats?": None, "can i bring a car": None,
                    "can i bring a kettle": "KB074", "fee kitni hai": "KB011",
                    "girls hostel fee": "KB019", "where can i eat": "KB105",
                    "what is the fee for BS AI": "KB001", "cgpa 1.8 what happens": "KB031"}
        for question, record_id in expected.items():
            self.assertEqual(self.answer_id(question), record_id, question)

    def test_new_pet_rule_covers_every_pet(self):
        self.app.add_record(dict(question="Are pets allowed in hostel?", answer="Test rule.",
                                 topic="Hostel", keywords=["pet"], node="hostel", source=""))
        for question in ("can i keep cats?", "billi rakh sakte hain?", "can i bring my dog"):
            self.assertEqual(self.answer_id(question), "KB111", question)

    def test_same_question_in_different_words(self):
        for question in ("computer science is offered or not", "is computer science available",
                         "do you have computer science", "do you teach computer science"):
            self.assertIn(self.answer_id(question), ("KB001", "KB048"), question)
        for question in ("is there a helipad", "do you teach law", "is psychology offered or not"):
            self.assertIsNone(self.answer_id(question), question)

    def test_bst_delete(self):
        tree = BST()
        for key in "dbfaceg":
            tree.insert(key, key)
        for key in "dag":
            tree.delete(key)
        self.assertEqual([k for k, _ in tree.in_order()], list("bcef"))


if __name__ == "__main__":
    unittest.main()
