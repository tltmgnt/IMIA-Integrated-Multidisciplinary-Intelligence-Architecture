import unittest
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from imia.literature_retrieval import CrossrefLiteratureRetriever, LiteratureRetrievalError


def work(doi="10.1000/a", title="A paper on thermal transport", abstract="<jats:p>Abstract evidence.</jats:p>"):
    return {"DOI":doi,"title":[title],"URL":"https://doi.org/"+doi,
        "published-print":{"date-parts":[[2024,2,1]]},"abstract":abstract,
        "subject":["Materials Science","Physics"],"type":"journal-article",
        "author":[{"given":"Ada","family":"Example"}]}


class CrossrefRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        def transport(url, timeout):
            self.calls.append((url, timeout))
            query = parse_qs(urlparse(url).query)
            cursor = query["cursor"][0]
            if query["query.bibliographic"][0] == "fail":
                raise TimeoutError("provider timeout")
            items = [work()] if cursor == "*" else [work(doi="10.1000/b", title="Second thermal paper")]
            return {"message":{"items":items,"total-results":2,"next-cursor":"cursor-2"}}
        self.engine = CrossrefLiteratureRetriever(transport=transport)

    def tearDown(self):
        self.engine.close()

    def test_retrieves_and_normalizes_crossref_record(self):
        report = self.engine.search(retrieval_id="r1",queries=["thermal transport"],
            now=datetime(2026,1,1,tzinfo=timezone.utc))
        record = report["records"][0]
        self.assertEqual(record["source_id"],"doi:10.1000/a")
        self.assertEqual(record["publication_year"],2024)
        self.assertEqual(record["abstract"],"Abstract evidence.")
        self.assertTrue(record["novelty_assessment_eligible"])
        self.assertEqual(len(report["novelty_assessment_records"]),1)

    def test_cursor_pagination_and_query_provenance(self):
        report = self.engine.search(retrieval_id="r2",queries=["thermal transport"],
            rows_per_page=1,max_pages=2)
        self.assertEqual(report["queries"][0]["pages_retrieved"],2)
        self.assertEqual(len(report["records"]),2)
        self.assertEqual(report["queries"][0]["status"],"COMPLETED")
        self.assertIn("cursor",self.calls[1][0])

    def test_duplicate_doi_across_queries_is_merged(self):
        report = self.engine.search(retrieval_id="r3",queries=["thermal transport","heat transfer"],
            rows_per_page=1,max_pages=1)
        self.assertEqual(report["unique_records"],1)
        self.assertEqual(report["duplicate_records_removed"],1)
        self.assertEqual(len(report["records"][0]["retrieval_queries"]),2)

    def test_missing_abstract_retained_but_not_sent_to_novelty(self):
        def no_abstract(url, timeout):
            return {"message":{"items":[work(abstract=None)],"total-results":1}}
        engine = CrossrefLiteratureRetriever(transport=no_abstract)
        try:
            report = engine.search(retrieval_id="r4",queries=["topic"])
            self.assertEqual(report["records_missing_abstract"],1)
            self.assertEqual(report["novelty_assessment_records"],[])
        finally:
            engine.close()

    def test_provider_failure_is_reported_not_silently_ignored(self):
        report = self.engine.search(retrieval_id="r5",queries=["fail"])
        self.assertEqual(report["queries"][0]["status"],"FAILED")
        self.assertEqual(report["coverage"]["failed_queries"],["fail"])

    def test_incomplete_pagination_is_marked_partial(self):
        def one_page(url, timeout):
            return {"message":{"items":[work()],"total-results":99,"next-cursor":"next"}}
        engine = CrossrefLiteratureRetriever(transport=one_page)
        try:
            report = engine.search(retrieval_id="r6",queries=["topic"],rows_per_page=1,max_pages=1)
            self.assertEqual(report["queries"][0]["status"],"PARTIAL")
            self.assertTrue(report["queries"][0]["pagination_cap_reached"])
        finally:
            engine.close()

    def test_invalid_page_limits_rejected(self):
        with self.assertRaises(LiteratureRetrievalError):
            self.engine.search(retrieval_id="r7",queries=["topic"],rows_per_page=101)

    def test_bad_provider_payload_reported_as_failed(self):
        engine = CrossrefLiteratureRetriever(transport=lambda url, timeout: {})
        try:
            report = engine.search(retrieval_id="r8",queries=["topic"])
            self.assertEqual(report["queries"][0]["status"],"FAILED")
        finally:
            engine.close()

    def test_ledger_hash_chain(self):
        self.engine.search(retrieval_id="r9",queries=["topic"])
        result = self.engine.verify_ledger()
        self.assertTrue(result["valid"])
        self.assertEqual(result["records_checked"],1)

    def test_timezone_is_required(self):
        with self.assertRaises(LiteratureRetrievalError):
            self.engine.search(retrieval_id="r10",queries=["topic"],now=datetime(2026,1,1))


if __name__ == "__main__":
    unittest.main()
