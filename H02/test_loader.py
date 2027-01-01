from unittest import TestCase
from H02.loader import Registry


class SkillTests(TestCase):
    def setUp(self):
        self.events=[]
        self.registry=Registry(lambda kind,**data:self.events.append(dict(kind=kind,**data)))

    def test_progressive(self):
        self.assertEqual(len(self.registry.metadata()),3)
        self.assertEqual({r["kind"] for r in self.events},{"skill_discovered"})
        self.assertTrue(all(r["level"]==1 for r in self.events))
        self.assertIsNone(self.registry.body)
        self.registry.activate("xray-preflight",["xray-preflight"])
        self.assertEqual(self.events[-1]["level"],2)
        self.assertNotIn("resource_loaded",[e["kind"] for e in self.events])
        result=self.registry.preflight({"pretrained":False,"patient_overlap":1,"num_outputs":14},5)
        self.assertEqual(result,{"decision":"BLOCK","issues":["SPLIT"]})
        self.assertEqual(self.events[-1]["level"],3)

    def test_failed_selection_trace(self):
        for name in ("xray-planner","missing","../../etc"):
            with self.assertRaises(ValueError): self.registry.activate(name,["xray-preflight"])
            self.assertEqual(self.events[-1]["kind"],"skill_denied")
        self.assertNotIn("skill_loaded",[e["kind"] for e in self.events])

    def test_no_resource_before_activation(self):
        with self.assertRaises(ValueError): self.registry.preflight({},1)
