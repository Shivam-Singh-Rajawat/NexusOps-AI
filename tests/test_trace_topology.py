import unittest
from nexusops.trace_topology import edges_at_cutoff
class TraceTopologyTests(unittest.TestCase):
    def test_only_observed_parent_child_edges(self):
        def span(id,parent,service,time,trace="t"):
            return {"traceID":trace,"spanID":id,"parentSpanID":parent,"serviceName":service,"startTimeMillis":time*1000}
        rows=[span("p","","front",80),span("c","p","db",90),span("x","c","cache",101),span("z","p","wrong",90,"other"),span("q","p","front",95)]
        self.assertEqual(edges_at_cutoff(rows,100),[{"source":"front","target":"db","valid_from":100,"valid_to":101,"observed_at":90.0,"count":1}])
    def test_duplicate_spans_do_not_inflate_counts(self):
        p={"traceID":"t","spanID":"p","parentSpanID":"","serviceName":"a","startTimeMillis":1000}
        c=dict(p,spanID="c",parentSpanID="p",serviceName="b",startTimeMillis=2000)
        self.assertEqual(edges_at_cutoff([p,c,c],3)[0]["count"],1)
