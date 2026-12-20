"""Build data/english_eval.json and data/multi_eval.json

Markup inside a sentence:   {wrong>right|type}      type = nw (non-word error) | rw (real-word error)
  * the system INPUT contains the `wrong` forms, the gold EXPECTED text contains the `right` forms;
  * every error is a 1-token -> 1-token replacement, so labels are token-level;
  * `token_index` is computed with nlp_engine.detector.tokenize (word tokens only, punctuation skipped),
    i.e. exactly the tokenization the engines use.

Run from the repo root:   python data/build_datasets.py
Edit/extend the SPEC lists, re-run, commit the regenerated JSON files.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from nlp_engine.detector import is_non_word, tokenize  # noqa: E402

DATA_DIR = os.path.dirname(os.path.abspath(__file__))
MARK = re.compile(r"\{([^{}>|]+)>([^{}>|]+)\|(nw|rw)\}")
TYPES = {"nw": "non_word", "rw": "real_word"}

# --------------------------------------------------------------------------------------------------
# English dataset: 6 required categories x 7 sentences = 42
# --------------------------------------------------------------------------------------------------
ENGLISH = {
    "non_word": [
        "I will {recieve>receive|nw} the report by Friday.",
        "The professor gave a {definately>definitely|nw} clear explanation.",
        "She was {embarassed>embarrassed|nw} by the mistake.",
        "We need to {seperate>separate|nw} the training and test data.",
        "The meeting is {tomorow>tomorrow|nw} morning.",
        "The hotel offers free {acommodation>accommodation|nw} for students.",
        "It is {neccessary>necessary|nw} to save the file before closing.",
    ],
    "real_word": [
        "{Their>They're|rw} going to the lab tomorrow.",
        "I want to {here>hear|rw} the lecture again.",
        "The weather was nicer {then>than|rw} yesterday.",
        "Everyone {accept>except|rw} Ravi submitted the form.",
        "The medicine had a positive {affect>effect|rw} on the patient.",
        "She {lead>led|rw} the team to victory last year.",
        "The exam was {to>too|rw} difficult for most students.",
    ],
    "multiple_errors": [
        "I {recieved>received|nw} the {pakage>package|nw} yesterday.",
        "The {studnets>students|nw} {definately>definitely|nw} {recieved>received|nw} their grades.",
        "{Their>There|rw} are many {mistkes>mistakes|nw} in this {documnet>document|nw}.",
        "The {algorithim>algorithm|nw} runs {to>too|rw} slowly on {lage>large|nw} files.",
        "{Whitch>Which|nw} {on>one|rw} is the {corect>correct|nw} answer?",
        "He {sead>said|nw} that the {quite>quiet|rw} {studnet>student|nw} was absent.",
        "We {beleive>believe|nw} the {resutls>results|nw} are {acurate>accurate|nw}.",
    ],
    "proper_noun_domain": [
        "Dr. Venkatesh presented the results at BITS Pilani.",
        "Priyanka and Arjun deployed the model on AWS Lambda.",
        "The Verisk team used PyTorch and HuggingFace for fine-tuning.",
        "Sachin visited Visakhapatnam and Tiruvannamalai last month.",
        "We compared BERT and DistilBERT on the SQuAD benchmark.",
        "Kavya trained the {clasifier>classifier|nw} using scikit-learn on Colab.",
        "Meera works at Infosys in Bengaluru and studies NLP part-time.",
    ],
    "ambiguous_candidates": [
        "The {wether>weather|rw} is lovely today.",
        "Let me know {wether>whether|rw} you can attend.",
        "The {tem>team|nw} won the match.",
        "Please {fil>fill|nw} out the form.",
        "The {bord>board|nw} approved the budget.",
        "I {thnk>think|nw} we should leave early.",
        "The {modle>model|nw} was trained on a large corpus.",
    ],
    "clean": [
        "The model converged after ten epochs.",
        "Their results were better than ours.",
        "We're going to submit the assignment on time.",
        "She can't believe it's already December.",
        "The principal reviewed the principle behind the policy.",
        "Please accept the changes except the last one.",
        "Whether the weather improves is uncertain.",
    ],
}

# --------------------------------------------------------------------------------------------------
# Multilingual dataset (English + Hindi/Hinglish): 5 required categories, 25 sentences
# (a 4th element, when present, is a free-text note explaining why the case is interesting)
# --------------------------------------------------------------------------------------------------
MULTI = {
    "pure_native": [
        ("आज मौसम बहुत {सहुावना>सुहावना|nw} है",),
        ("हमारी कक्षा सुबह नौ बजे {शरू>शुरू|nw} होती है",),
        ("वह रोज़ सुबह पार्क में टहलने जाता है",),
        ("छात्रों को समय पर असाइनमेंट जमा करना चाहिए",),
    ],
    "code_mixed": [
        ("Kal ka lecture bahut informative tha but assignment tough hai",
         "English-only model tends to force tha->the, hai->has/hair, bahut->baht"),
        ("Mujhe lagta hai ki yeh {assignmnt>assignment|nw} kal tak submit karna padega",),
        ("Meeting ka time {tomorow>tomorrow|nw} subah 10 baje hai",),
        ("Aap please mujhe report {recieve>receive|nw} karne ke baad bata dena",),
        ("Yeh model bahut accurate hai lekin training time zyada hai",),
        ("Server down tha isliye {databse>database|nw} update nahi hua",),
    ],
    "transliterated": [
        ("mujhe kal office jana hai",),
        ("Kal subah plz mujhe call krdo",
         "'plz' is SMS-style; gold keeps it unchanged (we do not normalise chat abbreviations)"),
        ("Kya aap mujhe notes bhej sakte ho",),
        ("Hum log kl market jaa rhe hain",
         "kl/jaa/rhe are SMS spelling variants of kal/ja/rahe: valid, must stay unchanged"),
        ("Yaar ye question bohot tricky hai samajh nahi aa raha",),
    ],
    "ambiguous_cross_lingual": [
        ("Main kal office jaunga", "'main' = Hindi 'I' (also an English word)"),
        ("The main road is closed today", "'main' as an English word: must NOT be bypassed"),
        ("Agar tum free ho toh call karna", "'agar' = Hindi 'if' (also English 'agar')"),
        ("Are yaar, tum itni jaldi kyun ja rahe ho", "'Are' = Hindi interjection, not the English verb"),
        ("Is hafte ka mausam accha hai", "'Is' = Hindi 'this', not the English verb"),
        ("Main ye form kal {subit>submit|nw} karunga", "ambiguous 'main' next to a real English typo"),
    ],
    "clean_control": [
        ("आज मौसम बहुत अच्छा है",),
        ("The deadline is tomorrow, so please submit your assignment today.",),
        ("Mujhe yeh project pasand aaya, great work team",),
        ("वह अपने दोस्तों के साथ cricket खेल रहा है",),
        ("Thank you for your support, aapka bahut shukriya",),
    ],
}


def parse(marked):
    """Return (input_text, expected_text, errors) for a marked-up sentence."""
    inp, exp, pos, errs = [], [], 0, []
    out_len = 0
    for m in MARK.finditer(marked):
        plain = marked[pos:m.start()]
        inp.append(plain); exp.append(plain); out_len += len(plain)
        wrong, right, typ = m.groups()
        errs.append((out_len, wrong, right, TYPES[typ]))
        inp.append(wrong); exp.append(right); out_len += len(wrong)
        pos = m.end()
    tail = marked[pos:]
    inp.append(tail); exp.append(tail)
    return "".join(inp), "".join(exp), errs


def build(spec, prefix, meta):
    sentences, counters = [], {}
    for category, items in spec.items():
        for k, item in enumerate(items):
            marked, note = (item[0], item[1] if len(item) > 1 else None) if isinstance(item, tuple) else (item, None)
            text, expected, errs = parse(marked)
            tokens = tokenize(text)
            by_start = {t.start: t for t in tokens}
            labelled = []
            for start, wrong, right, typ in errs:
                tok = by_start[start]
                assert tok.text == wrong, (marked, tok.text, wrong)
                # label sanity: 'nw' must really be absent from the dictionary, 'rw' must be a valid dictionary word
                if prefix == "en":
                    assert (typ == "non_word") == is_non_word(wrong), f"mislabelled {typ}: {wrong!r} in {marked!r}"
                labelled.append({"token_index": tok.index, "wrong": wrong, "correct": right, "type": typ})
            assert len(tokenize(expected)) == len(tokens), f"token count changed: {marked}"
            counters[prefix] = counters.get(prefix, 0) + 1
            row = {"id": f"{prefix}_{counters[prefix]:03d}", "category": category,
                   "split": "dev" if k % 2 == 0 else "test",     # alternate within each category
                   "input": text, "expected": expected, "errors": labelled}
            if note:
                row["note"] = note
            sentences.append(row)
    return {**meta, "sentences": sentences}


def main():
    en = build(ENGLISH, "en", {
        "_description": "Labelled English evaluation set (Task A.4). 6 required categories x 7 sentences.",
        "_schema": "token_index = 0-based index over word tokens (nlp_engine.detector.tokenize, punctuation skipped). "
                   "type = non_word | real_word. split = dev (tune parameters on this) | test (report on this).",
        "_categories": list(ENGLISH)})
    hi = build(MULTI, "hi", {
        "_description": "Labelled multilingual evaluation set (Task B.1): English + Hindi (Devanagari and Romanized Hinglish).",
        "_schema": "Same as english_eval.json. Romanized spelling variants (kl, rhe, plz...) are treated as VALID and must stay unchanged.",
        "language_pair": "en-hi", "_categories": list(MULTI)})
    for name, obj in (("english_eval.json", en), ("multi_eval.json", hi)):
        with open(os.path.join(DATA_DIR, name), "w", encoding="utf8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        n_err = sum(len(s["errors"]) for s in obj["sentences"])
        print(f"{name}: {len(obj['sentences'])} sentences, {n_err} labelled errors")


if __name__ == "__main__":
    main()
