# Terminology Retrieval and Audio Retry

## Scope

The shared backend ASR path now retrieves relevant terms after its first pass and
can use those terms as hints when re-transcribing suspicious audio chunks. Web,
Android and iOS requests using this backend receive the same behavior; no native
SDK or vector database is required. This does not affect the Gemini-only fallback
path or the separate meeting-speaker attribution pass.

This first version is **lexical, Korean-jamo similarity and context retrieval**,
not embedding-based semantic document retrieval or model fine-tuning. It uses
the existing shared dictionary and the authenticated user's active glossary
(the existing 100-term account limit). It does not index the training directory,
other users' transcripts or unreviewed reference text.

## Controls

Configure the backend and worker consistently:

```dotenv
TERMINOLOGY_RAG_MODE=shadow
TERMINOLOGY_RAG_TOP_K=6
TERMINOLOGY_RAG_MAX_EXTRA_RETRIES=4
```

- `off`: original ASR behavior without retrieval.
- `shadow` (default): retrieve and record candidate counts, with no extra audio
  calls or changes to transcript selection.
- `on`: use retrieved hints in existing quality retries, plus bounded term-only
  retries. Requires `WHISPER_SELECTIVE_RETRY_ENABLED=true`.
- Extra term-only retries are capped at the smaller of the configured maximum
  and `ceil(number_of_chunks * 0.25)`. Existing quality retries and provider
  fallbacks are separate, so this is not a cap on total API requests or spend.
- `TERMINOLOGY_RAG_MAX_EXTRA_RETRIES=0` disables extra term-only calls, but existing quality
  retries may still receive retrieved hints when mode is `on`.

Deploying code with the default `shadow` does **not** enable RAG corrections.
After representative reviewed evaluation, explicitly set `on` and redeploy the
services that execute transcription. Roll back by setting `off` and redeploying.
Changing the variable does not alter jobs already running.

## Guardrails

1. Build an uncached, request-local index. Fetch glossary rows with both
   `user_id` and `is_active` filters.
2. Query from a frozen first-pass chunk and its preceding context. Context alone
   cannot nominate an unheard term. Fuzzy Korean candidates require context and
   sufficient jamo similarity; short terms rely on explicit aliases.
3. An existing canonical term cannot be treated as another term's alias.
   Competing ambiguous aliases are withheld. WIO and WIOS remain distinct.
4. Known person names and glossary entries identified as names require full-name
   evidence; partial names are not expanded. The glossary currently has no
   dedicated person-kind UI, so describe new people as names in the meaning field.
5. Re-send the original audio chunk with a small candidate list. Retrieval never
   directly replaces the output text. Term-only retries may change only supported
   spellings. Existing quality retries also check confidence, length, similarity,
   repeated text and unsupported term additions before adopting a candidate.
6. Preserve the primary text if retrieval or retry fails. Unresolved retried
   chunks receive the existing timestamped review marker. Candidates deferred by
   the extra-call budget retain their original transcript and are recorded as
   `budget_deferred`, not automatically marked as verified.
7. Chunk manifests store mode, candidate counts and retry outcome, not glossary
   contents. Timestamp-audit selection is identified separately.

These are regression guardrails, not proof that the audio was recognized
correctly. A conservative rejection can retain an existing error, and an accepted
candidate still needs evaluation. Intentional repeated speech must remain in the
reference. Existing upstream/downstream correction rules are unchanged.

## Evaluation

The current `학습` TXT files are summarized, rewritten or unreviewed. **Do not use
them as recognition ground truth.** No defensible before/after accuracy figure is
available from those pairs alone.

Create a private JSONL manifest, with paths relative to that manifest. Each
reference must transcribe only the specified interval verbatim, including spoken
fillers, repetitions and partial names. Do not put the reference or terms mined
from it into the retrieval glossary for the same test.

```json
{"id":"sample-01","audio":"audio.mp3","start_seconds":30,"duration_seconds":60,"language":"ko","type":"sermon","reference":"reviewed-00m30-01m30.txt","reference_verified":true,"glossary":"glossary.json","terms_of_interest":["렘넌트","WIOS"]}
```

`glossary.json` is an optional list of objects with `term`, `aliases`, `contexts`
and `meaning`, selected independently of the test reference. For diagnostic runs
without a reviewed transcript, omit `reference` and set `reference_verified:false`.
Unreviewed reference files are never read and receive `scores:null`.

```sh
python backend/scripts/check_terminology_rag.py
# Validate inputs and budgets only; no credentials or API call required.
python backend/scripts/evaluate_terminology_rag.py /path/to/cases.jsonl
# Billable: sends selected audio intervals to the existing OpenAI provider.
python backend/scripts/evaluate_terminology_rag.py /path/to/cases.jsonl --run
```

The evaluator refuses to access the service database and creates no server jobs.
Only use recordings approved for transmission to this provider. Default budget:
120 seconds of unique source audio, 12 API calls per arm per case. Off and on each
process the selected audio; retries increase billed audio beyond source duration.
The SDK retry count is zero and primary chunk attempts are one in both arms;
provider fallback, opening guards and quality audits remain enabled. These limits
are recorded in the report and differ from an unrestricted production run.

Results are local under ignored `backend/rag_evaluations/`: one raw transcript
per successful arm, a JSON report, model/call counts, successful processed audio
seconds, elapsed time, retrieval outcomes and review markers. Failed runs have
no scores, never zero error. Partial results are saved after each case.

For verified references the tool reports CER and whitespace-tokenized WER with
substitution/deletion/insertion counts, plus exact terminology mention counts.
Normalization is NFKC + casefold, ignores punctuation, and removes spaces for CER.
Term mention counts do not establish correct time alignment. Negative CER delta
means fewer character errors; CER can exceed 100% due to insertions and should
not be presented as `100 - CER` recognition accuracy.

Off/on are independent provider calls, even at temperature zero. Alternate run
order, repeat cases and review the transcripts to distinguish model variation
from retrieval benefit. Measure ASR before document correction. Include held-out
speakers, new names, similar acronyms, clean speech, slurred speech, noise and
chunk boundaries. An unchanged transcript or a passing unit test is not evidence
of improved recognition.

Do not enable `on` solely on the basis of synthetic tests or one short example.
Compare aggregate and per-case CER, missing/extra words, term mistakes, latency
and audio/API usage on reviewed held-out samples. Reject deployment if gains come
with more invented names, lost sentences or false term substitutions.
