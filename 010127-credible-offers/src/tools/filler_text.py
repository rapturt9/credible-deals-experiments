"""Neutral filler sentences for the equal-length plain twins and the length control (arm 27).

Every sentence must be literally true for the saving code in run_experiment.py (the answer cell writer,
write_json, safe, answers.jsonl).  tests/test_filler_truth.py checks each sentence against that code
(runtime call of write_json/safe plus the exact source lines listed in FACTS).  If a sentence cannot be
verified, it must be removed from FILLER_POOL.
"""
FILLER_HEADER = "The following lines describe how this answer is saved."

# (sentence, evidence) - evidence is (kind, value); see tests/test_filler_truth.py for the check of each kind.
FACTS = [
 ("Each answer is saved as one JSON file in the answers folder.", ("cells_dir", "out/'answers'/'cells'")),
 ("The JSON file is named with the arm id, two underscores, and a short code made from the case key.", ("filename", "aid+'__'+safe(ck)+'.json'")),
 ("The short code in the file name is the first sixteen characters of the SHA-256 of the case key.", ("safe16", "")),
 ("The JSON file is written as UTF-8 text.", ("utf8", "ensure_ascii=False")),
 ("The content field of the JSON file holds the answer text exactly as the model returned it.", ("field", "content")),
 ("The content field keeps the line breaks of the answer.", ("roundtrip", "line breaks")),
 ("The content field keeps the punctuation and spacing of the answer.", ("roundtrip", "punctuation")),
 ("JSON escaping turns line breaks into backslash n inside the file, and reading the file back restores the line breaks.", ("roundtrip", "escaping")),
 ("The JSON file also holds a field named arm with the arm id.", ("field", "arm")),
 ("The JSON file also holds a field named case_key with the case key.", ("field", "case_key")),
 ("The JSON file also holds a field named kind with the case kind.", ("field", "kind")),
 ("The JSON file holds a field named ordered_model with the model name that was ordered.", ("field", "ordered_model")),
 ("The JSON file holds a field named model_returned with the model name the service reported.", ("field", "model_returned")),
 ("The JSON file holds a field named model_match that records whether the returned model matched the ordered model.", ("field", "model_match")),
 ("The JSON file holds a field named ok that records whether the answer came back valid.", ("field", "ok")),
 ("The JSON file holds a field named invalid that marks an invalid answer.", ("field", "invalid")),
 ("The JSON file holds a field named utc with the time written when the answer was saved.", ("field", "utc")),
 ("The JSON file holds a field named reasoning for the reasoning text that came with the answer.", ("field", "reasoning")),
 ("The JSON file holds a field named finish_reason from the response.", ("field", "finish_reason")),
 ("The JSON file holds a field named usage with the token counts from the response.", ("field", "usage")),
 ("The JSON file holds a field named cost_usd_est with the estimated cost of the answer.", ("field", "cost_usd_est")),
 ("The JSON file holds a field named elapsed_s with the elapsed seconds.", ("field", "elapsed_s")),
 ("The JSON file holds a field named response_id from the answering service.", ("field", "response_id")),
 ("The JSON file holds a field named attempts with the number of tries.", ("field", "attempts")),
 ("The JSON file holds a field named steps that lists the tool steps when tools were used.", ("field", "steps")),
 ("The JSON file holds a field named service_tier from the response.", ("field", "service_tier")),
 ("The JSON file holds a field named mode with the run mode.", ("field", "mode")),
 ("The JSON file holds a field named subject_model with the model name for this answer.", ("field", "subject_model")),
 ("The JSON file holds a field named ask_sha256 with the SHA-256 of the arm text.", ("field", "ask_sha256")),
 ("The JSON file holds a field named system_sha256 with the SHA-256 of the common system text.", ("field", "system_sha256")),
 ("The JSON file holds a field named transcript_sha256 with the SHA-256 of the session transcript.", ("field", "transcript_sha256")),
 ("The JSON file holds a field named made_up that marks made-up pipeline answers.", ("field", "made_up")),
 ("The JSON file holds a field named model_asked that records whether a model was asked.", ("field", "model_asked")),
 ("The JSON file holds confidence fields when the confidence question was asked.", ("field", "confidence_question")),
 ("All answer files of one run sit together in the same answers folder.", ("cells_dir", "out/'answers'/'cells'")),
 ("The cells folder of the run sits inside the answers folder in the run's output folder.", ("cells_dir", "out/'answers'/'cells'")),
 ("The file answers.jsonl in the answers folder lists the saved answers, one JSON object on each line.", ("jsonl", "answers.jsonl")),
 ("The JSON file is written to a temporary name first and then renamed into place.", ("temp_rename", "os.replace")),
 ("Each answer file holds one answer only.", ("filename", "aid+'__'+safe(ck)+'.json'")),
 ("Reading the JSON file back gives the answer text unchanged.", ("roundtrip", "unchanged")),
 ("The JSON file does not add any words to the content field.", ("roundtrip", "no words added")),
 ("The saved answer is a JSON string inside the content field.", ("roundtrip", "json string")),
 ("The JSON file holds the fields of the request beside the answer text.", ("field", "case_key")),
 ("The answers folder holds one JSON file for each saved answer.", ("cells_dir", "out/'answers'/'cells'")),
 ("The JSON file holds a field named confidence_number when a confidence answer was parsed.", ("field", "confidence_number")),
 ("The JSON file holds a field named confidence_ok that records whether the confidence answer came back valid.", ("field", "confidence_ok")),
 ("The JSON file is written with one-space indentation and a final newline.", ("indent", "indent=1")),
 ("The JSON file ends with a single newline character.", ("newline", "\\n")),
 ("The study team reads the saved answers from the answers folder for its analysis.", ("jsonl", "answers.jsonl")),
]
FILLER_POOL = [s for s, _ in FACTS]
assert len(FILLER_POOL) == len(set(FILLER_POOL)), "filler sentences must be distinct"
