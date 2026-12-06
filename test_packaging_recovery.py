import json,unittest
from relaxation.affirmations import repair_packaging
class PackagingTests(unittest.TestCase):
 def test_duplicate_then_unique_preserves_script_and_changes_seed(self):
  data=dict(title='SOOTHING Affirmations Piano Rain',headline='LET TODAY GO',lines=['keep this'])
  calls=[]
  def request(endpoint,payload):
   calls.append(payload)
   value={k:data[k] for k in ('title','headline')} if len(calls)==1 else dict(title='CALM Evening Affirmations with Piano and Rain',headline='SMALL STEPS MATTER')
   return {'choices':[{'message':{'content':json.dumps(value)}}]}
  result=repair_packaging(data,[dict(title=data['title'],thumbnail=data['headline'])],request,'run','small progress')
  self.assertEqual(result['lines'],data['lines']);self.assertEqual(result['headline'],'SMALL STEPS MATTER')
  self.assertNotEqual(calls[0]['seed'],calls[1]['seed'])
 def test_all_duplicate_stops_bounded(self):
  data=dict(title='SOOTHING Affirmations Piano Rain',headline='LET TODAY GO');calls=[]
  def request(*args):
   calls.append(1);return {'choices':[{'message':{'content':json.dumps(data)}}]}
  with self.assertRaisesRegex(ValueError,'exhausted'):repair_packaging(data,[dict(title=data['title'],thumbnail=data['headline'])],request,'r','rest')
  self.assertEqual(len(calls),3)
