import json
import unittest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import generation
from app import app, documents


class GenerationTests(unittest.TestCase):
    def fake_response(self, answer):
        client = MagicMock()
        client.__enter__.return_value = client
        client.post.return_value.json.return_value = {'response': json.dumps(answer)}
        return client

    @patch.dict('os.environ', {'OLLAMA_MODEL': 'test-model'})
    def test_valid_citations(self):
        with patch('generation.httpx.Client', return_value=self.fake_response({'supported': True, 'answer': '14 days', 'citations': [1]})):
            self.assertEqual(generation.generate('Duration?', [{'page': 2, 'text': '14 days'}])['citations'], [1])

    @patch.dict('os.environ', {'OLLAMA_MODEL': 'test-model'})
    def test_reject_out_of_range_citations(self):
        with patch('generation.httpx.Client', return_value=self.fake_response({'supported': True, 'answer': '14 days', 'citations': [99]})):
            with self.assertRaises(ValueError):
                generation.generate('Duration?', [{'page': 2, 'text': '14 days'}])

    @patch.dict('os.environ', {'OLLAMA_MODEL': 'test-model'})
    def test_abstention_suppresses_generated_text(self):
        with patch('generation.httpx.Client', return_value=self.fake_response({'supported': False, 'answer': 'unsupported guess', 'citations': []})):
            self.assertIsNone(generation.generate('Duration?', [{'page': 2, 'text': '14 days'}])['answer'])

    @patch.dict('os.environ', {'OLLAMA_MODEL': ''})
    def test_no_model_does_not_call_provider(self):
        with patch('generation.httpx.Client') as client:
            self.assertIsNone(generation.generate('Question', [{'page': 1, 'text': 'text'}]))
            client.assert_not_called()

    def test_missing_semantic_model_is_explicit(self):
        documents.clear()
        client = TestClient(app)
        identifier = client.post('/api/documents', files={'file': ('test.txt', b'hello')}).json()['id']
        with patch('app.semantic.available', return_value=False):
            result = client.post('/api/ask', json={'document_id': identifier, 'question': 'hello', 'mode': 'semantic'})
        self.assertEqual(result.status_code, 503)

    def test_invalid_mode_is_rejected(self):
        result = TestClient(app).post('/api/ask', json={'document_id': 'unknown', 'question': 'hello', 'mode': 'magic'})
        self.assertEqual(result.status_code, 422)
