import hashlib
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from R01.pipeline import Index,load_chunks,answer,gate,augmented,agentic_search,NOT_FOUND,MANIFEST,ROOT


class RetrievalTests(TestCase):
    def setUp(self): self.index=Index()
    def test_provenance(self):
        self.assertGreater(len(self.index.chunks),10)
        for c in self.index.chunks:
            lines=(ROOT/c.path).read_text(encoding="utf-8-sig").splitlines()
            self.assertEqual(c.text,"\n".join(lines[c.start-1:c.end]).strip())
            self.assertEqual(c.sha256,hashlib.sha256(c.text.encode()).hexdigest())
        self.assertLessEqual(len(self.index.search("AUTO_320 plateau dừng bao nhiêu vòng?")),3)
        with TemporaryDirectory() as tmp:
            manifest=Path(tmp)/"manifest.json"
            meta=json.loads(MANIFEST.read_text())
            meta["documents"][0]["range_sha256"]="0"*64
            manifest.write_text(json.dumps(meta))
            with self.assertRaises(ValueError): load_chunks(manifest=manifest)

    def test_grounded_prompt_and_bad_quotes(self):
        q="AUTO_320 plateau dừng sau bao nhiêu vòng?"
        chunks=self.index.search(q)
        prompt=augmented(q,chunks)
        self.assertIn("Prefer the most recent",prompt[0]["content"])
        self.assertEqual(json.loads(prompt[1]["content"])["chunks"][0]["id"],chunks[0].id)
        self.assertEqual(gate(q,chunks,{"quotes":[{"id":"bad","quote":"fake"}]}),[])
        self.assertEqual(gate(q,chunks,{"quotes":[{"id":chunks[0].id,"quote":"Made up unsupported score 100%."}]}),[])
        self.assertTrue(answer(q,self.index)["claims"])

    def test_role_and_scope(self):
        q="AUTO_320 plateau dừng sau bao nhiêu vòng?"
        self.assertEqual(self.index.search(q,role="guest"),[])
        self.assertEqual(answer(q,self.index,role="guest")["answer"],NOT_FOUND)
        self.assertTrue(answer("What is final test AUROC score?",self.index)["abstained"])

    def test_latest_same_topic_only(self):
        c=self.index.search("AUTO_320 plateau dừng sau bao nhiêu vòng?")[0]
        newer=replace(c,id="newer",date="2027-01-01")
        old=replace(c,id="older",date="2026-01-01")
        self.assertEqual([x.id for x in Index([old,newer]).search("AUTO_320 plateau")],["newer"])

    def test_vector_hybrid_and_stop(self):
        def embedded(texts): return [[float(len(t)),1.] for t in texts]
        i=Index(self.index.chunks,embed=embedded)
        self.assertTrue(i.search("AUTO_320 plateau dừng"))
        result=agentic_search([["AUTO_320 status JSON","DenseNet121 scratch best.pth"],
                               ["GroupKFold validation thresholds"]],self.index,budget=2)
        self.assertEqual(sum(r["searches"] for r in result["outcomes"]),2)
        self.assertEqual(result["remaining"],0)
        self.assertEqual(result["outcomes"][1]["stop"],"budget_spent")


    def test_agentic_two_sources_and_per_question_budget(self):
        c=self.index.search("AUTO_320 plateau dừng sau bao nhiêu vòng?")[0]
        other=replace(c,id="other",path="README.md",topic="other")
        i=Index([c,other])
        result=agentic_search([["AUTO_320 plateau","AUTO_320 status"]],i,budget=4)
        self.assertEqual(result["outcomes"][0]["stop"],"two_sources")
        self.assertEqual(result["remaining"],3)
        result=agentic_search([["AUTO_320 plateau"]],Index([c]),budget=4)
        self.assertEqual(result["outcomes"][0]["stop"],"subquestion_budget_spent")
