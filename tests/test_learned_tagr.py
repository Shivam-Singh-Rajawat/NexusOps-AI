import unittest
from nexusops.learned_tagr import fit_router,choose_route
class RouterTests(unittest.TestCase):
    def test_learns_two_route_classes(self):
        examples=[([1,0,0],0),([1,.1,.1],0),([1,1,1],1),([1,.9,1],1)]
        model=fit_router(examples)
        self.assertEqual(model["kind"],"logistic")
        self.assertEqual(choose_route(model,[1,0,0],True),"hybrid")
        self.assertEqual(choose_route(model,[1,1,1],True),"graph_hybrid")
        self.assertEqual(choose_route(model,[1,1,1],False),"hybrid")
    def test_single_class_is_explicit_constant_not_learned(self):
        model=fit_router([([1,0,0],1),([1,1,1],1)])
        self.assertEqual(model["kind"],"constant")
        self.assertEqual(choose_route(model,[1,0,0],True),"graph_hybrid")
