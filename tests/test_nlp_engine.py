"""Run: pytest -q tests/test_nlp_engine.py
No model download needed: context is simulated with FakeScorer; NullScorer = no context."""
from nlp_engine import multilingual as ml
from nlp_engine.baseline import BaselineEngine
from nlp_engine.candidates import generate_candidates, get_vocab
from nlp_engine.detector import ProtectionGuard, is_non_word, split_sentences, tokenize
from nlp_engine.ranker import NullScorer, ProposedEngine, match_case


class FakeScorer:
    """Returns hand-set raw MLM probabilities; anything else gets 0.001."""
    name = "fake"

    def __init__(self, table):
        self.table = table

    def candidate_probs(self, left, right, words):
        return {w: self.table.get(w, 0.001) for w in words}


def engine(scorer=None):
    return ProposedEngine(scorer=scorer or NullScorer(), guard=ProtectionGuard(use_spacy=False))


def test_tokenize_indices_skip_punctuation():
    toks = tokenize("I will recieve the package tomorow.")
    assert [t.text for t in toks] == ["I", "will", "recieve", "the", "package", "tomorow"]
    assert toks[5].index == 5 and toks[2].start == 7


def test_tokenize_devanagari_and_contraction():
    assert [t.text for t in tokenize("आज मौसम है, don't")] == ["आज", "मौसम", "है", "don't"]


def test_candidates_contain_expected():
    assert "receive" in [c.word for c in generate_candidates("recieve")][:3]
    assert "fish" in [c.word for c in generate_candidates("phish")]
    assert "they're" in [c.word for c in generate_candidates("their", max_edit=1)]


def test_non_word_detection():
    assert is_non_word("recieve") and not is_non_word("receive") and not is_non_word("student's")


def test_non_words_corrected_without_context():
    r = engine().check("I will recieve the package tomorow.")
    assert r["corrected_text"] == "I will receive the package tomorrow."
    assert all(i["type"] == "non_word" and i["status"] == "corrected" for i in r["issues"])


def test_offsets_and_case():
    text = "Definately good."
    i = engine().check(text)["issues"][0]
    assert text[i["start"]:i["end"]] == "Definately" and i["suggestion"] == "Definitely"
    assert match_case("NLP", "nlp") == "NLP"


def test_protected_tokens_untouched():
    r = engine().check("The DistilBERT model and NLP API use Verisk data.")
    assert r["issues"] == [] and r["corrected_text"].startswith("The DistilBERT model")


def test_real_word_corrected_when_context_disagrees():
    sc = FakeScorer({"their": 0.001, "they're": 0.70, "there": 0.05})
    r = engine(sc).check("Their going to the lab.")
    assert r["corrected_text"] == "They're going to the lab."
    assert r["issues"][0]["type"] == "real_word"


def test_real_word_retained_when_context_agrees():
    sc = FakeScorer({"their": 0.60, "they're": 0.02, "there": 0.05})
    r = engine(sc).check("Their cat is sleeping.")
    assert r["issues"] == [] and r["corrected_text"] == "Their cat is sleeping."


def test_abstain_when_gap_small():
    sc = FakeScorer({"their": 0.004, "there": 0.006})     # tiny evidence -> must not auto-correct
    r = engine(sc).check("Their cat is sleeping.")
    assert all(i["status"] != "corrected" for i in r["issues"])


def test_hinglish_gate_blocks_forced_english_corrections():
    s = "Kal ka lecture bahut informative tha but assignment tough hai"
    r = engine().check(s, multilingual=True)
    assert r["issues"] == [] and r["corrected_text"] == s
    # without the gate nothing is auto-applied here, but Hindi words are wrongly flagged
    assert len(engine().check(s, multilingual=False)["issues"]) >= 3


def test_devanagari_bypassed():
    s = "आज मौसम बहुत सुहावना है"
    assert engine().check(s, multilingual=True)["issues"] == []


def test_ambiguous_main_only_bypassed_in_code_mixed_sentence():
    assert ml.decide_before_ranking("main", ["Their", "main", "road"]).bypass is False
    assert ml.decide_before_ranking("main", ["main", "kal", "office", "jaunga"]).bypass is True


def test_script_detection():
    assert ml.script_of("hello") == "LATIN" and ml.script_of("है") == "DEVANAGARI"


def test_sentences():
    assert len(split_sentences("One. Two! Three?")) == 3


import pytest


@pytest.mark.parametrize("typo,fix", [("machne", "machine"), ("learnng", "learning"), ("wrold", "world"),
                                      ("algorithim", "algorithm"), ("programing", "programming"),
                                      ("netwrok", "network"), ("inteligence", "intelligence")])
def test_class_notebook_words_top1(typo, fix):
    top = engine().check(typo)["issues"][0]["candidates"][0]["word"]
    assert top == fix


def test_phonetic_similarity_is_graded():
    v = get_vocab()
    same = v.phonetic_similarity(v.codes("phish"), v.codes("fish"))
    one_dropped = v.phonetic_similarity(v.codes("comuter"), v.codes("computer"))
    unrelated = v.phonetic_similarity(v.codes("cat"), v.codes("elephant"))
    assert same == 1.0 and 0.5 < one_dropped < 1.0 and unrelated < 0.5


def test_glossary_terms_are_candidates():
    assert engine().check("The tokenizr works.")["issues"][0]["candidates"][0]["word"] == "tokenizer"


def test_baseline_corrects_non_words_without_changing_valid_words():
    baseline = BaselineEngine(guard=ProtectionGuard(use_spacy=False))

    result = baseline.check("I will recieve the package.")

    assert result["corrected_text"] == "I will receive the package."
    assert result["meta"]["scorer"] == "dictionary-edit-distance"
    assert result["issues"][0]["type"] == "non_word"


# ---- evaluation-driven regression tests for the Hinglish gates (found by evaluate.py)
def test_english_typo_inside_code_mixed_sentence_is_still_corrected():
    r = engine().check("Meeting ka time tomorow subah hai", multilingual=True)
    assert r["corrected_text"] == "Meeting ka time tomorrow subah hai"


def test_chat_abbreviation_is_not_forced_to_an_english_word():
    assert engine().check("Kal subah plz mujhe call krdo", multilingual=True)["issues"] == []


def test_single_lexicon_collision_does_not_turn_english_sentence_into_code_mixed():
    # 'lage' is in the Hinglish lexicon, but it is also a typo of 'large' in an English sentence
    r = engine().check("The algorithim runs on lage files.", multilingual=True)
    assert {"algorithim", "lage"} <= {i["original"] for i in r["issues"]}


def test_honorific_abbreviations_are_protected():
    assert engine().check("We thank Dr. Rao and Mr. Iyer for the feedback.")["issues"] == []


def test_abbreviation_period_does_not_split_sentence():
    assert len(split_sentences("We thank Dr. Rao and Mr. Iyer. Next topic.")) == 2
