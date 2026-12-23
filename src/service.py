"""CampusIQ logic that ties the structures together (no web code here)."""

from datetime import datetime

from src.concepts import Concepts
from src.knowledge_base import KnowledgeBase
from src.search import find_answer
from src.storage import DATA_FOLDER, load_json
from src.structures.linked_list import LinkedList
from src.structures.stack import Stack
from src.text_utils import meaningful_words, split_words
from src.triage import Triage

MAXIMUM_SESSIONS = 200


class CampusIQ:
    def __init__(self, data_folder):
        self.settings = load_json(data_folder / "search_settings.json")
        self.kb = KnowledgeBase(data_folder / "knowledge_base.json", self.settings)
        self.triage = Triage(data_folder / "unanswered.json", self.settings)
        self.concepts = Concepts(load_json(DATA_FOLDER / "concepts.json"))
        self.history = Stack()   # admin actions, for Undo
        self.sessions = {}       # session ID -> LinkedList of turns

        campus = load_json(data_folder / "campus_graph.json")
        self.places = campus["places"]
        self.map_note = campus["note"]

    # ---------- student side ----------

    def conversation(self, session_id):
        if session_id not in self.sessions:
            if len(self.sessions) >= MAXIMUM_SESSIONS:
                oldest = next(iter(self.sessions))
                del self.sessions[oldest]
            self.sessions[session_id] = LinkedList()
        return self.sessions[session_id]

    def ask(self, session_id, question):
        turns = self.conversation(session_id)
        reply = self.concepts.small_talk(question)
        if reply is not None:
            return self.response(None, reply, answered=True)

        unlisted = self.concepts.not_offered(question)
        # Skip once an admin has added a record whose question names it.
        if unlisted and not any(" %s " % unlisted in " %s " % " ".join(split_words(r["question"]))
                                for r in self.kb.all_records()):
            record = self.kb.get(self.concepts.data["not_offered"]["record"])
            if record is not None:
                answer = "%s is not one of the listed programs. %s" % (unlisted.title(), record["answer"])
                turns.append({"question": question, "answer": answer, "words": self.kb.words_of(record)})
                return self.response(record, answer)

        record, related, used_context = find_answer(self.kb, question, turns.last(), self.concepts)
        office = None

        if record is None:
            queued = self.triage.add(question) is not None
            answer = "I do not have a verified answer for that yet."
            words = meaningful_words(self.concepts.join_phrases(question), self.settings)
            for word in words:
                topic = self.concepts.unverified_topic(word)
                if topic is not None:
                    subject, node = topic
                    office = self.places.get(node)
                    answer = "I understand you are asking about %s, but I have no verified rule on it." % subject
                    if office:
                        answer += " Please confirm with: %s." % (office if isinstance(office, str) else office.get("name", node))
                    break
            if queued:
                answer += " Your question has been sent to the admin team."
        else:
            answer = record["answer"]
            words = self.kb.words_of(record)

        turns.append({"question": question, "answer": answer, "words": words})
        return self.response(record, answer, used_context, related, office)

    def response(self, record, answer, used_context=False, related=(), office=None, answered=None):
        return {
            "answered": record is not None if answered is None else answered,
            "answer": answer,
            "record": record,
            "office": self.places.get(record["node"]) if record else office,
            "used_context": used_context,
            "related": [other["question"] for other in related],
        }

    # ---------- admin side (every change is pushed on the stack) ----------

    def remember(self, kind, label, **details):
        details.update(kind=kind, label=label, time=datetime.now().strftime("%H:%M:%S"))
        self.history.push(details)

    def check_node(self, node):
        if node not in self.places:
            raise ValueError("Unknown campus office")

    def add_record(self, fields, queue_id=None):
        """Add a Q&A. If it answers a queued question, remove that too."""
        self.check_node(fields["node"])
        record = self.kb.add(fields)
        item = None
        if queue_id is not None:
            item = self.triage.remove(queue_id)
        self.remember("add", "Added " + record["id"], record=record, item=item)
        return record

    def edit_record(self, record_id, fields):
        self.check_node(fields["node"])
        old = self.kb.update(record_id, fields)
        self.remember("edit", "Edited " + record_id, record=old)

    def delete_record(self, record_id):
        old = self.kb.delete(record_id)
        self.remember("delete", "Deleted " + record_id, record=old)

    def dismiss(self, item_id):
        item = self.triage.remove(item_id)
        if item is None:
            raise KeyError(item_id)
        self.remember("dismiss", "Dismissed: " + item["question"], item=item)

    def undo(self):
        """Reverse the newest admin action. Returns its label or None."""
        action = self.history.peek()
        if action is None:
            return None
        kind = action["kind"]
        if kind == "add":
            self.kb.delete(action["record"]["id"])
        elif kind == "edit":
            old = action["record"]
            self.kb.update(old["id"], old)
        elif kind == "delete":
            self.kb.restore(action["record"])
        if action.get("item") is not None:
            self.triage.restore(action["item"])
        self.history.pop()   # only removed once the undo has worked
        return action["label"]
