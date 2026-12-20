# Evaluation results

Split: `all`. Context scorer for the proposed engine: `distilbert-base-uncased`.
## English dataset (Task A.4)

| System | Precision | Recall | F1 | Corr. acc. | FCR | False-flag rate | Sentence exact | TP/FP/FN |
|---|---|---|---|---|---|---|---|---|
| Baseline (dictionary + edit distance) | 0.853 | 0.690 | 0.763 | 0.595 | 0.016 | 0.020 | 0.571 | 29/5/13 |
| Proposed (hybrid contextual) | 0.629 | 0.929 | 0.750 | 0.810 | 0.023 | 0.090 | 0.690 | 39/23/3 |
| Proposed + multilingual gate | 0.623 | 0.905 | 0.738 | 0.810 | 0.023 | 0.090 | 0.690 | 38/23/4 |

### Per-category (proposed)

| Category | Sent. | Gold err. | P | R | F1 | Corr. acc. | FCR |
|---|---|---|---|---|---|---|---|
| non_word | 7 | 7 | 0.88 | 1.00 | 0.93 | 0.71 | 0.00 |
| real_word | 7 | 7 | 0.55 | 0.86 | 0.67 | 0.86 | 0.05 |
| multiple_errors | 7 | 20 | 0.78 | 0.90 | 0.84 | 0.75 | 0.00 |
| proper_noun_domain | 7 | 1 | 0.14 | 1.00 | 0.25 | 1.00 | 0.05 |
| ambiguous_candidates | 7 | 7 | 0.88 | 1.00 | 0.93 | 1.00 | 0.00 |
| clean | 7 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 |

### English regression check

The multilingual gate must not hurt English: compare the 2nd and 3rd rows above (identical rows = zero regression).

## Multilingual dataset (Task B.1)

| System | Precision | Recall | F1 | Corr. acc. | FCR | False-flag rate | Sentence exact | TP/FP/FN |
|---|---|---|---|---|---|---|---|---|
| Baseline | 0.052 | 1.000 | 0.099 | 0.714 | 0.450 | 0.665 | 0.231 | 7/127/0 |
| Task-A engine, no enhancement (before) | 0.047 | 1.000 | 0.090 | 0.143 | 0.288 | 0.743 | 0.231 | 7/142/0 |
| Task-A engine + Hinglish gate (after) | 0.062 | 0.143 | 0.087 | 0.143 | 0.042 | 0.079 | 0.500 | 1/15/6 |

### Per-category (before enhancement)

| Category | Sent. | Gold err. | P | R | F1 | Corr. acc. | FCR |
|---|---|---|---|---|---|---|---|
| pure_native | 4 | 2 | 0.07 | 1.00 | 0.13 | 0.00 | 0.00 |
| code_mixed | 6 | 4 | 0.09 | 1.00 | 0.16 | 0.25 | 0.38 |
| transliterated | 5 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.57 |
| ambiguous_cross_lingual | 6 | 1 | 0.04 | 1.00 | 0.08 | 0.00 | 0.30 |
| clean_control | 5 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.10 |

### Per-category (after enhancement)

| Category | Sent. | Gold err. | P | R | F1 | Corr. acc. | FCR |
|---|---|---|---|---|---|---|---|
| pure_native | 4 | 2 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| code_mixed | 6 | 4 | 0.11 | 0.25 | 0.15 | 0.25 | 0.08 |
| transliterated | 5 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.06 |
| ambiguous_cross_lingual | 6 | 1 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 |
| clean_control | 5 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 |

## Failure cases (auto-tagged; review the root-cause labels by hand)

### English - proposed

| Kind | ID | Input | Token | Gold | Got (status) | Suggested root cause |
|---|---|---|---|---|---|---|
| WRONG_SUGGESTION | en_002 | The professor gave a definately clear explanation. | `definately` | definitely | defiantly (corrected) | Candidate Ranking |
| WRONG_SUGGESTION | en_004 | We need to seperate the training and test data. | `seperate` | separate | generate (corrected) | Candidate Ranking |
| FALSE_FLAG | en_004 | We need to seperate the training and test data. | `training` |  | trainings (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_009 | I want to here the lecture again. | `want` |  | went (uncertain) | Vocabulary Limitations |
| MISSED_ERROR | en_009 | I want to here the lecture again. | `here` | hear |  (-) | Contextual Representation |
| FALSE_FLAG | en_009 | I want to here the lecture again. | `the` |  | to (uncertain) | Vocabulary Limitations |
| FALSE_CORRECTION | en_010 | The weather was nicer then yesterday. | `nicer` |  | nice (corrected) | Vocabulary Limitations |
| FALSE_CORRECTION | en_012 | The medicine had a positive affect on the patient. | `had` |  | has (corrected) | Vocabulary Limitations |
| FALSE_FLAG | en_014 | The exam was to difficult for most students. | `was` |  | has (uncertain) | Vocabulary Limitations |
| WRONG_SUGGESTION | en_016 | The studnets definately recieved their grades. | `recieved` | received | reviewed (corrected) | Candidate Ranking |
| FALSE_FLAG | en_016 | The studnets definately recieved their grades. | `grades` |  | trades (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_018 | The algorithim runs to slowly on lage files. | `slowly` |  | lowly (uncertain) | Vocabulary Limitations |
| WRONG_SUGGESTION | en_018 | The algorithim runs to slowly on lage files. | `lage` | large | log (corrected) | Candidate Ranking |
| FALSE_FLAG | en_018 | The algorithim runs to slowly on lage files. | `files` |  | falls (uncertain) | Vocabulary Limitations |
| MISSED_ERROR | en_019 | Whitch on is the corect answer? | `on` | one |  (-) | Contextual Representation |
| FALSE_FLAG | en_019 | Whitch on is the corect answer? | `the` |  | thy (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_019 | Whitch on is the corect answer? | `answer` |  | insure (uncertain) | Vocabulary Limitations |
| MISSED_ERROR | en_020 | He sead that the quite studnet was absent. | `quite` | quiet |  (-) | Contextual Representation |
| WRONG_SUGGESTION | en_020 | He sead that the quite studnet was absent. | `studnet` | student | stunner (corrected) | Candidate Ranking |
| FALSE_CORRECTION | en_023 | Priyanka and Arjun deployed the model on AWS Lambda. | `Priyanka` |  | Prank (corrected) | Vocabulary Limitations |
| FALSE_CORRECTION | en_023 | Priyanka and Arjun deployed the model on AWS Lambda. | `Lambda` |  | Lambdas (corrected) | Vocabulary Limitations |
| FALSE_CORRECTION | en_025 | Sachin visited Visakhapatnam and Tiruvannamalai last month. | `Sachin` |  | Cochin (corrected) | Vocabulary Limitations |
| FALSE_FLAG | en_027 | Kavya trained the clasifier using scikit-learn on Colab. | `Kavya` |  | Kava (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_027 | Kavya trained the clasifier using scikit-learn on Colab. | `scikit` |  | skit (uncertain) | Tokenization, Vocabulary Limitations |
| FALSE_FLAG | en_028 | Meera works at Infosys in Bengaluru and studies NLP part-time. | `Meera` |  | Maura (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_031 | The tem won the match. | `The` |  | Thu (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_036 | The model converged after ten epochs. | `ten` |  | tenn (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_038 | We're going to submit the assignment on time. | `We're` |  | Are (uncertain) | Vocabulary Limitations |
| FALSE_FLAG | en_039 | She can't believe it's already December. | `December` |  | Decembers (uncertain) | Vocabulary Limitations |
| FALSE_CORRECTION | en_040 | The principal reviewed the principle behind the policy. | `principle` |  | principles (corrected) | Vocabulary Limitations |
| FALSE_FLAG | en_042 | Whether the weather improves is uncertain. | `improves` |  | improver (uncertain) | Vocabulary Limitations |

### Multilingual - before enhancement

| Kind | ID | Input | Token | Gold | Got (status) | Suggested root cause |
|---|---|---|---|---|---|---|
| FALSE_FLAG | hi_001 | आज मौसम बहुत सहुावना है | `आज` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_001 | आज मौसम बहुत सहुावना है | `मौसम` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_001 | आज मौसम बहुत सहुावना है | `बहुत` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| WRONG_SUGGESTION | hi_001 | आज मौसम बहुत सहुावना है | `सहुावना` | सुहावना |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_001 | आज मौसम बहुत सहुावना है | `है` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `हमारी` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `कक्षा` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `सुबह` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `नौ` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `बजे` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| WRONG_SUGGESTION | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `शरू` | शुरू |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `होती` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `है` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `वह` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `रोज़` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `सुबह` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `पार्क` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `में` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `टहलने` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `जाता` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_003 | वह रोज़ सुबह पार्क में टहलने जाता है | `है` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `छात्रों` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `को` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `समय` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `पर` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `असाइनमेंट` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `जमा` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `करना` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_004 | छात्रों को समय पर असाइनमेंट जमा करना चाहिए | `चाहिए` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `Kal` |  | Kale (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `ka` |  | kea (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `lecture` |  | lector (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `bahut` |  | baht (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `tha` |  | thea (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `hai` |  | hae (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `Mujhe` |  | Mush (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `lagta` |  | lat (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `hai` |  | hah (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `ki` |  | kip (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `yeh` |  | yah (uncertain) | Language Identification (LID), Vocabulary Limitations |
| WRONG_SUGGESTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `assignmnt` | assignment | assigning (corrected) | Candidate Ranking |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `kal` |  | kale (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `tak` |  | taka (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `submit` |  | submits (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `karna` |  | kana (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `padega` |  | panga (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_007 | Meeting ka time tomorow subah 10 baje hai | `Meeting` |  | Muting (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_007 | Meeting ka time tomorow subah 10 baje hai | `ka` |  | koa (uncertain) | Language Identification (LID), Vocabulary Limitations |
| WRONG_SUGGESTION | hi_007 | Meeting ka time tomorow subah 10 baje hai | `tomorow` | tomorrow | tomorrows (corrected) | Candidate Ranking |
| FALSE_CORRECTION | hi_007 | Meeting ka time tomorow subah 10 baje hai | `subah` |  | saba (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_007 | Meeting ka time tomorow subah 10 baje hai | `baje` |  | bale (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_007 | Meeting ka time tomorow subah 10 baje hai | `hai` |  | hah (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `Aap` |  | Jap (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `mujhe` |  | mujib (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `report` |  | repartee (uncertain) | Language Identification (LID), Vocabulary Limitations |
| WRONG_SUGGESTION | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `recieve` | receive | relive (corrected) | Candidate Ranking |
| FALSE_CORRECTION | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `karne` |  | kaaren (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `ke` |  | kea (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `baad` |  | baud (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `bata` |  | bate (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `Yeh` |  | Yah (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `bahut` |  | baht (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `accurate` |  | accrete (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `hai` |  | hah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `lekin` |  | liken (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `training` |  | darning (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `zyada` |  | sadi (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `hai` |  | haig (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_010 | Server down tha isliye databse update nahi hua | `Server` |  | Servery (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_010 | Server down tha isliye databse update nahi hua | `tha` |  | to (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_010 | Server down tha isliye databse update nahi hua | `isliye` |  | isl (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_010 | Server down tha isliye databse update nahi hua | `update` |  | updater (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_010 | Server down tha isliye databse update nahi hua | `nahi` |  | nat (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_010 | Server down tha isliye databse update nahi hua | `hua` |  | hun (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_011 | mujhe kal office jana hai | `mujhe` |  | mush (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_011 | mujhe kal office jana hai | `kal` |  | kale (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_011 | mujhe kal office jana hai | `office` |  | efface (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_011 | mujhe kal office jana hai | `hai` |  | hah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_012 | Kal subah plz mujhe call krdo | `Kal` |  | Al (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_012 | Kal subah plz mujhe call krdo | `subah` |  | saba (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_012 | Kal subah plz mujhe call krdo | `plz` |  | ply (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_012 | Kal subah plz mujhe call krdo | `mujhe` |  | mushy (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_012 | Kal subah plz mujhe call krdo | `krdo` |  | karoo (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_013 | Kya aap mujhe notes bhej sakte ho | `Kya` |  | Kea (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_013 | Kya aap mujhe notes bhej sakte ho | `aap` |  | jap (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_013 | Kya aap mujhe notes bhej sakte ho | `mujhe` |  | mujib (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_013 | Kya aap mujhe notes bhej sakte ho | `bhej` |  | bhaji (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_013 | Kya aap mujhe notes bhej sakte ho | `sakte` |  | sate (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_013 | Kya aap mujhe notes bhej sakte ho | `ho` |  | hoe (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_014 | Hum log kl market jaa rhe hain | `kl` |  | dkl (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_014 | Hum log kl market jaa rhe hain | `market` |  | meerkat (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_014 | Hum log kl market jaa rhe hain | `jaa` |  | jat (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_014 | Hum log kl market jaa rhe hain | `rhe` |  | re (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_014 | Hum log kl market jaa rhe hain | `hain` |  | hin (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `Yaar` |  | Oar (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `ye` |  | yea (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `question` |  | questions (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `bohot` |  | baht (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `hai` |  | hah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `samajh` |  | samar (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `nahi` |  | nah (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `aa` |  | aah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `raha` |  | rah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_016 | Main kal office jaunga | `kal` |  | call (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_016 | Main kal office jaunga | `office` |  | efface (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_016 | Main kal office jaunga | `jaunga` |  | jaunty (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_017 | The main road is closed today | `today` |  | tokay (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_018 | Agar tum free ho toh call karna | `ho` |  | hoe (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_018 | Agar tum free ho toh call karna | `toh` |  | to (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_018 | Agar tum free ho toh call karna | `karna` |  | kana (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `yaar` |  | paar (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `tum` |  | hum (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `itni` |  | etna (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `jaldi` |  | jodi (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `kyun` |  | kean (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `ja` |  | jat (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `rahe` |  | rah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_019 | Are yaar, tum itni jaldi kyun ja rahe ho | `ho` |  | hoe (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_020 | Is hafte ka mausam accha hai | `hafte` |  | harte (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_020 | Is hafte ka mausam accha hai | `ka` |  | kea (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_020 | Is hafte ka mausam accha hai | `mausam` |  | maugham (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_020 | Is hafte ka mausam accha hai | `accha` |  | accra (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_020 | Is hafte ka mausam accha hai | `hai` |  | hae (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_021 | Main ye form kal subit karunga | `ye` |  | yea (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_021 | Main ye form kal subit karunga | `kal` |  | kale (corrected) | Language Identification (LID), Vocabulary Limitations |
| WRONG_SUGGESTION | hi_021 | Main ye form kal subit karunga | `subit` | submit | subsist (uncertain) | Candidate Ranking |
| FALSE_FLAG | hi_021 | Main ye form kal subit karunga | `karunga` |  | kahuna (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_022 | आज मौसम बहुत अच्छा है | `आज` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_022 | आज मौसम बहुत अच्छा है | `मौसम` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_022 | आज मौसम बहुत अच्छा है | `बहुत` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_022 | आज मौसम बहुत अच्छा है | `अच्छा` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_022 | आज मौसम बहुत अच्छा है | `है` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_024 | Mujhe yeh project pasand aaya, great work team | `Mujhe` |  | Mushy (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_024 | Mujhe yeh project pasand aaya, great work team | `yeh` |  | yah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_024 | Mujhe yeh project pasand aaya, great work team | `pasand` |  | pahang (uncertain) | Vocabulary Limitations |
| FALSE_CORRECTION | hi_024 | Mujhe yeh project pasand aaya, great work team | `aaya` |  | aah (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_024 | Mujhe yeh project pasand aaya, great work team | `work` |  | works (corrected) | Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `वह` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `अपने` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `दोस्तों` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `के` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `साथ` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `खेल` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `रहा` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_025 | वह अपने दोस्तों के साथ cricket खेल रहा है | `है` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_026 | Thank you for your support, aapka bahut shukriya | `aapka` |  | taka (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_026 | Thank you for your support, aapka bahut shukriya | `bahut` |  | batu (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_026 | Thank you for your support, aapka bahut shukriya | `shukriya` |  |  (uncertain) | Language Identification (LID), Vocabulary Limitations |

### Multilingual - after enhancement

| Kind | ID | Input | Token | Gold | Got (status) | Suggested root cause |
|---|---|---|---|---|---|---|
| MISSED_ERROR | hi_001 | आज मौसम बहुत सहुावना है | `सहुावना` | सुहावना |  (-) | Language Identification (LID), Vocabulary Limitations |
| MISSED_ERROR | hi_002 | हमारी कक्षा सुबह नौ बजे शरू होती है | `शरू` | शुरू |  (-) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_005 | Kal ka lecture bahut informative tha but assignment tough hai | `lecture` |  | lector (corrected) | Language Identification (LID), Vocabulary Limitations |
| MISSED_ERROR | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `assignmnt` | assignment |  (-) | Vocabulary Limitations |
| FALSE_CORRECTION | hi_006 | Mujhe lagta hai ki yeh assignmnt kal tak submit karna padega | `submit` |  | submits (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_007 | Meeting ka time tomorow subah 10 baje hai | `Meeting` |  | Muting (uncertain) | Language Identification (LID), Vocabulary Limitations |
| MISSED_ERROR | hi_007 | Meeting ka time tomorow subah 10 baje hai | `tomorow` | tomorrow |  (-) | Vocabulary Limitations |
| FALSE_FLAG | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `report` |  | repartee (uncertain) | Language Identification (LID), Vocabulary Limitations |
| MISSED_ERROR | hi_008 | Aap please mujhe report recieve karne ke baad bata dena | `recieve` | receive |  (-) | Vocabulary Limitations |
| FALSE_CORRECTION | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `accurate` |  | accrete (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_009 | Yeh model bahut accurate hai lekin training time zyada hai | `training` |  | darning (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_010 | Server down tha isliye databse update nahi hua | `Server` |  | Servery (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_010 | Server down tha isliye databse update nahi hua | `update` |  | updater (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_011 | mujhe kal office jana hai | `office` |  | efface (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_014 | Hum log kl market jaa rhe hain | `market` |  | meerkat (corrected) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_015 | Yaar ye question bohot tricky hai samajh nahi aa raha | `question` |  | questions (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_016 | Main kal office jaunga | `office` |  | efface (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_FLAG | hi_017 | The main road is closed today | `today` |  | tokay (uncertain) | Language Identification (LID), Vocabulary Limitations |
| FALSE_CORRECTION | hi_020 | Is hafte ka mausam accha hai | `hafte` |  | harte (corrected) | Language Identification (LID), Vocabulary Limitations |
| MISSED_ERROR | hi_021 | Main ye form kal subit karunga | `subit` | submit |  (-) | Vocabulary Limitations |
| FALSE_CORRECTION | hi_024 | Mujhe yeh project pasand aaya, great work team | `work` |  | works (corrected) | Vocabulary Limitations |
