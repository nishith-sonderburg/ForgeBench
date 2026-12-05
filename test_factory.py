import ast
import unittest
from operators import RULES
from policy import compose
from verify import score

class Invariants(unittest.TestCase):
    def test_signatures(self):
        for row in RULES:
            method,contract,body,tests = row[3:]
            rich = compose(method,contract,body,tests)
            self.assertNotEqual(body,rich[1])
            for spec,impl,probes in [(contract,body,tests),rich]:
                self.assertIn(method,spec)
                fn = ast.parse(impl).body[0]
                self.assertEqual(method,fn.name)
                compile(probes,"test_feature.py","exec")
                for arg in fn.args.kwonlyargs:
                    self.assertIn(arg.arg,spec)

    def test_rewards(self):
        def grade(reg,feat):
            return score(reg, feat, ["r"],["skip"],["a","b"])
        clean = {"r":"passed","skip":"skipped"}
        good = {"a":"passed","b":"passed"}
        self.assertEqual(grade(clean,good),1)
        self.assertEqual(grade(clean,dict(good,b="failed")),0.5)
        self.assertEqual(grade(clean,dict(good,b="skipped")),0.5)
        for broken in ("skipped","failed","error"):
            self.assertEqual(grade(dict(clean,r=broken),good),0)
        self.assertEqual(grade({},good),0)
        self.assertEqual(grade(clean,{"a":"passed"}),0)
        self.assertEqual(grade(dict(clean,skip="failed"),good),0)

if __name__=="__main__":
    unittest.main()
