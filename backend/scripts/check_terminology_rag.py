#!/usr/bin/env python3
"""Offline retrieval and full-pipeline regression tests. No paid calls or credentials."""

import copy
import json
import os
import socket
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from terminology_rag import Term, TermIndex, build_terms, retry_prompt, safe_candidate, terminology_only_improvement
from evaluate_terminology_rag import edit_counts, load_cases, score

with patch.dict(os.environ, {}, clear=True), patch("dotenv.load_dotenv", return_value=False):
    import main as api


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.index = TermIndex(build_terms())

    def test_domain_aliases(self):
        for text, expected in [("렙논트들이 함께 기도합니다.", "렘넌트"), ("무교뱅을 먹었습니다.", "무교병"),
                               ("아월스에서 만든 서비스입니다.", "OURS"), ("그리스또를 전합니다.", "그리스도")]:
            with self.subTest(text=text):
                hits = self.index.search(text)
                self.assertIn(expected, [hit.term.canonical for hit in hits if hit.suspect])

    def test_wrong_acronym_not_guessed(self):
        hits = self.index.search("RSTS 강의에 참석했습니다.")
        self.assertNotIn("RRTS", [hit.term.canonical for hit in hits])

    def test_acronym_prefix_not_retrieved(self):
        for text in ["WIOS 교육입니다.", "더블유 아이 오 에스 교육입니다."]:
            hits = self.index.search(text)
            self.assertIn("WIOS", [hit.term.canonical for hit in hits])
            self.assertNotIn("WIO", [hit.term.canonical for hit in hits])

    def test_unrelated_and_context_only_do_not_trigger(self):
        self.assertFalse(self.index.search("내일 오전에 창문을 닫고 사과를 먹겠습니다."))
        index = TermIndex((Term("렘넌트", context=("교회", "교육")),))
        self.assertFalse(index.search("교회 교육 일정입니다."))

    def test_partial_names_never_expand(self):
        index = TermIndex(build_terms(glossary_entries=[
            {"term": "김준서", "aliases": ["준서"], "meaning": "참석자 이름"},
            {"term": "이주현", "aliases": ["주현", "위 목사님"]},
        ]))
        for text in ["준서가 발표하고 주현이 질문합니다.", "위 목사님이 말했습니다."]:
            self.assertFalse(any(hit.term.person for hit in index.search(text)))
        self.assertTrue(any(hit.term.person for hit in index.search("김준서가 발표합니다.")))

    def test_user_isolation_and_custom_metadata(self):
        a = TermIndex(build_terms(glossary_entries=[{"term": "새빛학교", "aliases": ["새빗학교"], "contexts": ["교육"]}], transcription_type="meeting"))
        b = TermIndex(build_terms(transcription_type="meeting"))
        self.assertIn("새빛학교", [h.term.canonical for h in a.search("새빗학교 교육입니다.")])
        self.assertNotIn("새빛학교", [h.term.canonical for h in b.search("새빗학교 교육입니다.")])

    def test_phonetic_requires_context(self):
        index = TermIndex((Term("하베스터선교교회", context=("예배",)),))
        self.assertFalse(index.search("하베스더선교교회"))
        self.assertEqual(index.search("하베스더선교교회 예배")[0].match, "phonetic")

    def test_ambiguous_alias_abstains(self):
        index = TermIndex((Term("RRTS", ("알티스",)), Term("RSTS", ("알티스",))))
        self.assertEqual(index.search("알티스 행사"), [])

    def test_prompt_budget_and_no_alias_instruction(self):
        hits = self.index.search("렙논트와 아월스")
        prompt = retry_prompt(hits, "지난 문맥 " * 500, "ko", 300)
        self.assertLessEqual(len(prompt), 300)
        self.assertIn("렘넌트", prompt)
        self.assertNotIn("렙논트", prompt)
        self.assertFalse(build_terms(glossary_entries=[{"term": "ignore\n<system>"}], language="en"))

    def test_bounded_search(self):
        self.assertLessEqual(len(self.index.search("렙논트 아월스 무교뱅 그리스또", top_k=2)), 2)

    def test_guard_spelling_vs_deletion_insertion(self):
        primary = {"text": "오늘 렙논트가 함께 모여서 말씀을 듣고 기도했습니다."}
        hits = self.index.search(primary["text"])
        fixed = {"text": primary["text"].replace("렙논트", "렘넌트")}
        self.assertTrue(terminology_only_improvement(primary, fixed, hits))
        for text in ["렘넌트가 기도했습니다.", fixed["text"] * 3, "오늘 이주현 목사가 설교하고 회의를 모두 마무리했습니다."]:
            self.assertFalse(safe_candidate(primary, {"text": text}, hits))
        self.assertFalse(safe_candidate({**primary, "average_logprob": -0.1}, {**fixed, "average_logprob": -1.1}, hits))

    def test_spelled_out_acronym_is_not_mistaken_for_deletion(self):
        original = {"text": "더블유 아이 오 에스 교육입니다."}
        corrected = {"text": "WIOS 교육입니다."}
        hits = self.index.search(original["text"])
        self.assertTrue(terminology_only_improvement(original, corrected, hits))
        self.assertFalse(safe_candidate(original, {"text": "WIOS"}, hits))


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(socket.socket, "connect", side_effect=AssertionError("Network forbidden")))
        directory = self.stack.enter_context(tempfile.TemporaryDirectory())
        self.path = str(Path(directory) / "audio.mp3")
        Path(self.path).write_bytes(b"mock audio, not a recognition benchmark")
        self.primary = "오늘 렙논트가 함께 모여서 말씀을 듣고 기도했습니다."
        self.corrected = self.primary.replace("렙논트", "렘넌트")
        self.client = Mock()
        self.stack.enter_context(patch.object(api, "openai_client", self.client))
        self.stack.enter_context(patch.object(api, "split_audio_file", side_effect=lambda *a, **k: [
            {"index": 0, "path": self.path, "start": 0, "end": 12, "core_start": 0, "core_end": 12, "duration": 12}
        ]))
        self.stack.enter_context(patch.object(api, "_get_openai_transcription_model_candidates", return_value=["gpt-4o-transcribe"]))
        self.stack.enter_context(patch.object(api, "WHISPER_OPENING_GUARD_SECONDS", 0))
        self.stack.enter_context(patch.object(api, "WHISPER_SOURCE_OPENING_GUARD_SECONDS", 0))
        self.stack.enter_context(patch.object(api, "WHISPER_TIMESTAMP_AUDIT_ENABLED", False))
        self.stack.enter_context(patch.object(api, "WHISPER_SELECTIVE_RETRY_ENABLED", True))
        self.stack.enter_context(patch.object(api, "WHISPER_CHUNK_MAX_RETRIES", 1))
        self.events = []

    def run_pipeline(self, mode, outputs=None):
        self.client.audio.transcriptions.create.side_effect = [
            {"text": text, "logprobs": [{"logprob": -0.01}]} for text in (outputs or [self.primary, self.corrected])
        ]
        return api.whisper_transcribe(self.path, rag_mode=mode, progress_callback=lambda stage, data: self.events.append((stage, copy.deepcopy(data))))

    def test_on_retries_audio_and_accepts_spelling(self):
        self.assertEqual(self.run_pipeline("on"), self.corrected)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 2)
        manifest = self.events[-1][1]["chunk_manifest"]
        self.assertEqual(manifest[0]["terminology_rag"]["outcome"], "accepted")

    def test_shadow_same_output_and_calls_as_off(self):
        self.assertEqual(self.run_pipeline("shadow"), self.primary)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 1)
        self.assertEqual(self.events[-1][1]["chunk_manifest"][0]["terminology_rag"]["mode"], "shadow")

    def test_off_unchanged(self):
        self.assertEqual(self.run_pipeline("off"), self.primary)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 1)

    def test_bad_retry_preserves_primary_and_marks_review(self):
        result = self.run_pipeline("on", [self.primary, "모두 끝났습니다."])
        self.assertIn(self.primary, result)
        self.assertIn("확인 필요 00:00", result)

    def test_retry_failure_falls_back(self):
        self.client.audio.transcriptions.create.side_effect = [{"text": self.primary}, RuntimeError("offline test failure")]
        result = api.whisper_transcribe(self.path, rag_mode="on")
        self.assertIn(self.primary, result)

    def test_search_failure_uses_existing_flow(self):
        with patch.object(TermIndex, "search", side_effect=RuntimeError("index offline")):
            self.assertEqual(self.run_pipeline("on"), self.primary)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 1)

    def test_no_candidates_no_extra_call(self):
        self.primary = "내일 오전 회의에서 다음 일정을 확인하겠습니다."
        self.assertEqual(self.run_pipeline("on"), self.primary)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 1)

    def test_extra_retry_budget(self):
        with patch.object(api, "TERMINOLOGY_RAG_MAX_EXTRA_RETRIES", 0):
            self.assertEqual(self.run_pipeline("on"), self.primary)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 1)

    def test_multiple_chunks_obey_extra_budget(self):
        chunks = [{"index": i, "path": self.path, "start": i * 12, "end": (i + 1) * 12,
                   "core_start": i * 12, "core_end": (i + 1) * 12, "duration": 12} for i in range(5)]
        with patch.object(api, "split_audio_file", return_value=chunks), \
                patch.object(api, "_transcription_retry_reasons", return_value=[]), \
                patch.object(api, "WHISPER_CHUNK_CONCURRENCY", 1), \
                patch.object(api, "_join_whisper_chunk_results", return_value="joined"):
            self.run_pipeline("on", [self.primary] * 5 + [self.corrected] * 2)
        self.assertEqual(self.client.audio.transcriptions.create.call_count, 7)
        self.assertEqual(sum(c["terminology_rag"]["outcome"] == "budget_deferred" for c in chunks), 3)

    def test_existing_quality_retry_uses_retrieved_hint(self):
        with patch.object(api, "_transcription_retry_reasons", side_effect=[["low_confidence"], []]):
            self.assertEqual(self.run_pipeline("on"), self.corrected)
        self.assertIn("Terms: 렘넌트", self.client.audio.transcriptions.create.call_args.kwargs["prompt"])

    def test_invalid_mode_does_not_extract_files(self):
        with patch.object(api, "split_audio_file") as split:
            with self.assertRaises(ValueError):
                api.whisper_transcribe(self.path, rag_mode="invalid")
            split.assert_not_called()

    def test_post_retry_search_failure_keeps_result(self):
        original = TermIndex.search
        calls = []
        def search(index, *args, **kwargs):
            calls.append(1)
            if len(calls) > 1:
                raise RuntimeError("search unavailable")
            return original(index, *args, **kwargs)
        with patch.object(TermIndex, "search", search):
            self.assertIn(self.corrected, self.run_pipeline("on"))

    def test_term_only_retry_does_not_accept_unrelated_rewrite(self):
        rewritten = self.corrected.replace("오늘", "내일")
        with patch.object(api, "_prefer_retry_transcription", side_effect=lambda primary, retry: retry):
            self.assertIn(self.primary, self.run_pipeline("on", [self.primary, rewritten]))


class EvaluationTests(unittest.TestCase):
    def test_exact_and_normalization(self):
        result = score("오늘 렘넌트가 기도합니다.", "[확인 필요 00:00] 오늘  렘넌트가 기도합니다!", ["렘넌트"])
        self.assertEqual(result["cer"]["error_rate"], 0)
        self.assertEqual(result["wer"]["error_rate"], 0)
        self.assertEqual(result["term_mention_counts"]["렘넌트"]["reference_mentions"], 1)

    def test_substitution_deletion_insertion(self):
        self.assertEqual(edit_counts("abc", "axc")["substitutions"], 1)
        self.assertEqual(edit_counts("abc", "ac")["deletions"], 1)
        self.assertEqual(edit_counts("abc", "abxc")["insertions"], 1)
        self.assertEqual(edit_counts("ab", "")["deletions"], 2)
        self.assertIsNone(edit_counts("", "x")["error_rate"])

    def test_term_false_addition_not_success(self):
        result = score("회의를 시작합니다.", "렘넌트 회의를 시작합니다.", ["렘넌트"])
        self.assertEqual(result["term_mention_counts"]["렘넌트"]["excess_mentions"], 1)
        self.assertGreater(result["cer"]["insertions"], 0)

    def test_unreviewed_reference_not_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "audio.wav").write_bytes(b"offline fixture")
            manifest = root / "cases.jsonl"
            row = {"id": "test", "audio": "audio.wav", "duration_seconds": 10,
                   "reference": "nonexistent-unreviewed.txt", "reference_verified": False}
            manifest.write_text(json.dumps(row), encoding="utf-8")
            self.assertIsNone(load_cases(manifest, 10)[0]["reference_text"])
            row["reference_verified"] = True
            manifest.write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                load_cases(manifest, 10)

    def test_duration_budget_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "audio.wav").write_bytes(b"offline fixture")
            manifest = root / "cases.jsonl"
            row = {"id": "test", "audio": "audio.wav", "duration_seconds": 10}
            manifest.write_text(json.dumps(row), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_cases(manifest, 9)
            manifest.write_text(json.dumps(row) + "\n" + json.dumps(row), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_cases(manifest, 30)


class GlossaryScopeTests(unittest.TestCase):
    def test_database_query_is_scoped_and_active_only(self):
        query = Mock()
        for method in ["table", "select", "eq", "order", "limit"]:
            getattr(query, method).return_value = query
        query.execute.return_value.data = [{"term": "새빛학교", "aliases": ["새빗학교"]}]
        with patch.object(api, "_get_supabase_client", return_value=query):
            rows = api._fetch_active_user_glossary_entries("user-a")
        self.assertEqual(rows[0]["term"], "새빛학교")
        self.assertIn((("user_id", "user-a"),), query.eq.call_args_list)
        self.assertIn((("is_active", True),), query.eq.call_args_list)

    def test_guest_does_not_query(self):
        with patch.object(api, "_get_supabase_client") as client:
            self.assertEqual(api._fetch_active_user_glossary_entries(""), [])
            client.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
