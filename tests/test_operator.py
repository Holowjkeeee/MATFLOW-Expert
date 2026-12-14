import unittest
from itertools import product
from http.client import HTTPConnection
from threading import Thread
from urllib.parse import urlencode
from http.server import ThreadingHTTPServer
from app import Handler
from judge_knowledge import VOTES, RULES
from operator_advice import score_advice, clock_advice

class OperatorTests(unittest.TestCase):
    def test_referee_only_wait(self):
        r=score_advice(8,0,"red2","pending","pending")
        self.assertEqual(r["facts"]["decision"],"wait")
        self.assertEqual(r["proposed"],[8,0])
    def test_disagree_no_points(self):
        r=score_advice(8,0,"red2","zero","zero")
        self.assertEqual(r["facts"]["score_action"],"keep")
        self.assertEqual(r["proposed"],[8,0])
        self.assertEqual([x["id"] for x in r["trace"]],["J03","J08","J10","J16"])
    def test_disagree_points_threshold(self):
        r=score_advice(8,0,"red2","zero","red2")
        self.assertEqual(r["proposed"],[10,0])
        self.assertEqual(r["facts"]["bout_action"],"alert")
    def test_different_sides(self):
        r=score_advice(3,3,"red2","blue4","blue4")
        self.assertEqual(r["proposed"],[3,7])
        self.assertEqual(r["facts"]["bout_action"],"continue")
    def test_equal_but_unannounced(self):
        r=score_advice(2,2,"red2","red2","pending")
        self.assertEqual(r["facts"]["score_action"],"hold")
    def test_equal_announced(self):
        r=score_advice(1,2,"blue4","blue4","blue4")
        self.assertEqual(r["proposed"],[1,6])
    def test_chair_third_option(self):
        r=score_advice(2,3,"red2","blue4","red1")
        self.assertEqual(r["facts"]["decision"],"clarify")
        self.assertEqual(r["proposed"],[2,3])
    def test_expired_clock(self):
        self.assertEqual(clock_advice(0,"yes","none")["facts"]["clock_action"],"gong")
    def test_start_clock(self):
        self.assertEqual(clock_advice(42,"no","start")["facts"]["clock_action"],"start")
    def test_stop_clock(self):
        self.assertEqual(clock_advice(42,"yes","stop")["facts"]["clock_action"],"stop")
    def test_invalid_input(self):
        with self.assertRaises(ValueError):score_advice(-1,0,"red2","zero","zero")
        with self.assertRaises(ValueError):score_advice(1,0,"invalid","zero","zero")
        with self.assertRaises(ValueError):clock_advice(3601,"yes","none")
    def test_exhaustive_operator(self):
        seen=set()
        for scores in [(0,0),(8,0),(0,8)]:
            for a,b,c in product(VOTES,repeat=3):
                r=score_advice(*scores,a,b,c);f=r["facts"]
                self.assertIn(f["score_action"],{"add","keep","hold"})
                expected = list(scores)
                if "pending" not in (a,b,c) and c in (a,b):
                    if c != "zero":expected[0 if c.startswith("red") else 1]+=int(c[-1])
                self.assertEqual(r["proposed"],expected)
                seen.update(x["id"] for x in r["trace"])
        for remaining, running, signal in product([0,1],["yes","no"],["start","stop","none"]):
            s=clock_advice(remaining,running,signal)
            self.assertIn("clock_action",s["facts"])
            seen.update(x["id"] for x in s["trace"])
        self.assertEqual(seen,{r["id"] for r in RULES})
    def test_http_operator(self):
        srv=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=Thread(target=srv.serve_forever,daemon=True);thread.start()
        try:
            def request(method,path,fields=None):
                c=HTTPConnection("127.0.0.1",srv.server_port)
                c.request(method,path,body=urlencode(fields) if fields else None,
                          headers={"Content-Type":"application/x-www-form-urlencoded"})
                r=c.getresponse();out=r.read().decode();c.close();return r.status,out
            status,html=request("GET","/operator")
            self.assertEqual(status,200);self.assertIn("Согласование оценок",html)
            status,html=request("POST","/operator/score",{"red":8,"blue":0,"referee":"red2","side":"zero","chair":"red2"})
            self.assertEqual(status,200);self.assertIn("J15",html);self.assertIn("Разница: 10",html)
            status,html=request("POST","/operator/clock",{"remaining":0,"running":"yes","signal":"none"})
            self.assertEqual(status,200);self.assertIn("C01",html)
        finally:
            srv.shutdown();srv.server_close()
