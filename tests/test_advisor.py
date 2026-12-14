import unittest
from itertools import product
from http.client import HTTPConnection
from threading import Thread
from urllib.parse import urlencode
from http.server import ThreadingHTTPServer
from engine import forward, Conflict
from knowledge import TOPICS, QUESTIONS, RULES, RESULTS
from consultation import evaluate, replay, topic_questions
from app import Handler

class ExpertTests(unittest.TestCase):
    def test_unique_rules(self):
        self.assertGreaterEqual(len(RULES),40)
        self.assertEqual(len(RULES),len({r["id"] for r in RULES}))
        for r in RULES:
            self.assertTrue(r["conditions"] and r["why"] and r["source"])
            self.assertIn(r["topic"],TOPICS)
            if r["fact"]=="advice":self.assertIn(r["value"],RESULTS)
            self.assertNotIn(r["fact"],QUESTIONS)
            for k,v in r["conditions"].items():
                if k in QUESTIONS:self.assertIn(v,QUESTIONS[k]["options"])
                else:self.assertTrue(any(x["topic"]==r["topic"] and x["fact"]==k and x["value"]==v for x in RULES))
    def test_complete_admission(self):
        a={k:"yes" for k in topic_questions("admission")}
        s=evaluate("admission",a)
        self.assertEqual(s["result"],"admit")
        self.assertEqual([r["id"] for r in s["trace"]],["A04","A06","A09","A10"])
    def test_admission_short_circuit(self):
        self.assertEqual(evaluate("admission",{"listed":"yes","medical":"no"})["result"],"medical_fail")
    def test_format_nordic(self):
        self.assertEqual(evaluate("format",{"roster":"yes","count":"nordic"})["result"],"nordic")
    def test_format_exact8(self):
        self.assertEqual(evaluate("format",{"roster":"yes","count":"eight"})["question"],"profile8")
        self.assertEqual(evaluate("format",{"roster":"yes","count":"eight","profile8":"no"})["result"],"format_review")
    def test_format_qualification(self):
        self.assertEqual(evaluate("format",{"roster":"yes","count":"large","power":"no"})["result"],"qualification")
    def test_start(self):
        self.assertEqual(evaluate("start",{"admission_done":"yes","draw":"yes","mat":"no"})["result"],"assign_mat")
    def test_absence_exception(self):
        s=evaluate("absence",{"called":"yes","organizer":"yes","next_round":"no"})
        self.assertEqual(s["result"],"redo_bout")
        self.assertEqual([r["id"] for r in s["trace"]],["N05","N06"])
    def test_absence_next_round(self):
        self.assertEqual(evaluate("absence",{"called":"yes","organizer":"yes","next_round":"yes"})["result"],"absence_review")
    def test_tie(self):
        s=evaluate("tie",{"time_end":"yes","quality":"equal","cautions":"equal","last":"blue"})
        self.assertEqual(s["result"],"blue_wins")
        self.assertEqual([r["id"] for r in s["trace"]],["T05","T09","T12"])
    def test_tie_quality_priority(self):
        self.assertEqual(evaluate("tie",{"time_end":"yes","quality":"red","cautions":"blue","last":"blue"})["result"],"red_wins")
    def test_points(self):
        self.assertEqual(evaluate("points",{"confirmed":"yes","method":"technical","scored":"yes"})["result"],"vsu1")
    def test_fall_no_extra_question(self):
        self.assertEqual(evaluate("points",{"confirmed":"yes","method":"fall"})["result"],"vfa")
    def test_protocol(self):
        a={k:"yes" for k in topic_questions("protocol")};a["approved"]="no"
        self.assertEqual(evaluate("protocol",a)["result"],"sign_doc")
        a["approved"]="yes"
        self.assertEqual(evaluate("protocol",a)["result"],"publish")
    def test_unknown(self):
        self.assertEqual(evaluate("admission",{"listed":"unknown"})["result"],"verify")
    def test_conflict_detected(self):
        r=[dict(id="1",conditions={"x":"yes"},fact="y",value="yes"),
           dict(id="2",conditions={"x":"yes"},fact="y",value="no")]
        with self.assertRaises(Conflict):forward(r,{"x":"yes"})
    def test_replay(self):
        with self.assertRaises(ValueError):replay("admission",[("medical","yes")])
        with self.assertRaises(ValueError):evaluate("admission",{"listed":"invalid"})
    def test_exhaustive_full_inputs(self):
        # Каждая комбинация полных допустимых входных значений должна дать вывод без конфликта.
        for topic in TOPICS:
            qs=topic_questions(topic)
            for values in product(*(q["options"] for q in qs.values())):
                s=evaluate(topic,dict(zip(qs,values)))
                self.assertIn("result",s,(topic,values,s))
    def test_all_dialogue_paths(self):
        activated=set();leaves=0
        def walk(topic,answers):
            nonlocal leaves
            s=evaluate(topic,answers)
            if "result" in s:
                leaves+=1;activated.update(r["id"] for r in s["trace"])
                return
            self.assertIn("question",s,(topic,answers))
            key=s["question"];self.assertNotIn(key,answers)
            for v in QUESTIONS[key]["options"]:
                walk(topic,{**answers,key:v})
        for topic in TOPICS:walk(topic,{})
        self.assertEqual(activated,{r["id"] for r in RULES})

class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close()
    def request(self,method,path,fields=None):
        c=HTTPConnection("127.0.0.1",self.server.server_port)
        c.request(method,path,body=urlencode(fields,doseq=True) if fields else None,
                  headers={"Content-Type":"application/x-www-form-urlencoded"})
        r=c.getresponse();out=r.read().decode();c.close();return r.status,out
    def test_home_and_rules(self):
        for path, phrase in [("/","Что нужно решить?"),("/rules","109 продукционных правил"),("/style.css","box-sizing")]:
            code,html=self.request("GET",path);self.assertEqual(code,200);self.assertIn(phrase,html)
    def test_dialogue_and_back(self):
        code,html=self.request("GET","/consult?topic=absence")
        self.assertIn("Вопрос 1",html)
        code,html=self.request("POST","/consult",{"topic":"absence","question":"called","answer":"yes"})
        self.assertIn("Вопрос 2",html)
        code,html=self.request("POST","/consult",{"topic":"absence","a":["called:yes"],"question":"organizer","answer":"yes"})
        self.assertIn("Вопрос 3",html)
        code,html=self.request("POST","/consult",{"topic":"absence","a":["called:yes","organizer:yes"],"question":"next_round","answer":"no"})
        self.assertIn("Отмените результат",html);self.assertIn("N05",html);self.assertIn("N06",html)
        code,html=self.request("POST","/consult",{"topic":"absence","a":["called:yes","organizer:yes","next_round:no"],"action":"back"})
        self.assertIn("Вопрос 3",html)
    def test_invalid_request(self):
        code,_=self.request("POST","/consult",{"topic":"absence","question":"next_round","answer":"no"})
        self.assertEqual(code,400)

if __name__=="__main__":unittest.main()
