import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from test_relaxation_preview import package
from relaxation.planning import validate,generate,INITIAL_HISTORY,normalize
from relaxation.preview import seed

class ValidationRecoveryTests(unittest.TestCase):
 def test_shared_seo_wording_does_not_reject_a_different_setting(self):
  data=package();old=copy.deepcopy(data)
  data.update(title='CALM Highland Forest Piano — 1 Minute of Gentle Rain',idea='Gentle piano beside a misty forest in soft rain',environment='Redwood forest clearing',concept_id='redwood-clearing-rain')
  validate(data,[old])
 def test_exact_repeated_idea_remains_rejected_with_different_label(self):
  data=package();old=copy.deepcopy(data);data.update(environment='Different label',concept_id='new-slug',title='PEACEFUL Rain Piano — 1 Minute')
  with self.assertRaisesRegex(ValueError,'Idea'):validate(data,[old])
 def test_repeated_anchor_views_are_repaired_without_another_model_call(self):
  data=package();data['scenes']=[copy.deepcopy(data['scenes'][0]) for _ in range(6)]
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story') as ai:
   store.return_value.load.side_effect=[INITIAL_HISTORY,None]
   ai.return_value={'choices':[{'message':{'content':json.dumps(data)}}]}
   result=generate(Path(tmp),'123',seed)
   self.assertEqual(ai.call_count,1);self.assertEqual(len({normalize(x['view']) for x in result['scenes']}),6)
 def test_json_errors_have_actionable_saved_diagnostics(self):
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story') as ai:
   store.return_value.load.side_effect=[INITIAL_HISTORY,None]
   ai.return_value={'choices':[{'message':{'content':'broken json'}}]}
   with self.assertRaisesRegex(ValueError,'not valid JSON'):generate(Path(tmp),'123',seed)
   reports=json.loads((Path(tmp)/'planning-diagnostics.json').read_text())
   self.assertEqual(len(reports),3);self.assertTrue(all(not r['accepted'] for r in reports))
 def test_duplicate_concept_still_stops_with_specific_reason(self):
  data=package();old=copy.deepcopy(data)
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story') as ai:
   store.return_value.load.side_effect=[[old],None];ai.return_value={'choices':[{'message':{'content':json.dumps(data)}}]}
   with self.assertRaisesRegex(ValueError,'Repeated episode concept'):generate(Path(tmp),'123',seed)

class NovelConceptRecoveryTests(unittest.TestCase):
 def reply(self,value):return {'choices':[{'message':{'content':json.dumps(value)}}]}
 def test_same_niche_and_environment_can_have_different_visual_subjects(self):
  data=package();old=copy.deepcopy(data)
  old.update(idea='Gentle soft relaxing piano music with recorded rain beside giant kapok roots',environment='Rainforest',title='SOOTHING Piano and Rain at Giant Roots')
  data.update(idea='Gentle soft relaxing piano music with recorded rain beside orchid covered rock terraces',environment='Rainforest',title='SOOTHING Piano and Rain at Orchid Terraces',concept_id='orchid-rock-terraces')
  validate(data,[old])
 def test_duplicate_repairs_small_concept_then_locks_the_next_package(self):
  old=package();concept=dict(idea='Rain wet orchids over stepped mossy boulders',concept_id='orchid-rock-terraces',environment='Rainforest orchid terraces')
  repaired=dict(copy.deepcopy(old),**concept);repaired['title']='SOOTHING Orchid Terrace Piano and Rain'
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story',side_effect=[self.reply(old),self.reply(concept),self.reply(repaired)]) as ai:
   store.return_value.load.side_effect=[[old],None]
   result=generate(Path(tmp),'123',seed)
   self.assertEqual(result['concept_id'],concept['concept_id']);self.assertEqual(ai.call_count,3)
   self.assertEqual(ai.call_args_list[1].args[1]['max_completion_tokens'],500)
   for key,value in concept.items():
    self.assertEqual(ai.call_args_list[2].args[1]['response_format']['json_schema']['schema']['properties'][key]['enum'],[value])
   self.assertEqual(json.loads((Path(tmp)/'concept-recovery.json').read_text()),concept)
 def test_repeated_concept_repair_stops_without_accepting_duplicate(self):
  from relaxation.planning import fresh_concept
  old=package();concept={key:old[key] for key in ('idea','concept_id','environment')}
  with self.assertRaisesRegex(ValueError,'repeated a prior'):
   fresh_concept(lambda *args:self.reply(concept),[old],123,'South Asian monsoon forest')

class ConceptCandidateTests(unittest.TestCase):
 def test_rejected_concept_is_in_feedback_and_next_seed_changes(self):
  from relaxation.planning import fresh_concept
  old=package();calls=[]
  fresh=dict(idea='Orchid laden limestone arch above a shaded pool',concept_id='orchid-limestone-arch',environment='South Asian limestone forest')
  def request(endpoint,payload):
   calls.append(payload);value={k:old[k] for k in ('idea','concept_id','environment')} if len(calls)==1 else fresh
   return {'choices':[{'message':{'content':json.dumps(value)}}]}
  self.assertEqual(fresh_concept(request,[old],123,'South Asian forest'),fresh)
  self.assertEqual(len(calls),2);self.assertNotEqual(calls[0]['seed'],calls[1]['seed'])
  self.assertIn(old['concept_id'],calls[1]['messages'][0]['content'])

class ModelFailureRecoveryTests(unittest.TestCase):
 def test_schema_runtime_failure_retries_and_saves_measured_diagnostic(self):
  from lyrics_cpu import StoryGenerationError
  failure=StoryGenerationError('Invalid JSON',details={'constraint':'maxLength','field':'idea','bound':300,'actual_length':317},retryable=True)
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story',side_effect=[failure,{'choices':[{'message':{'content':json.dumps(package())}}]}]) as ai:
   store.return_value.load.side_effect=[INITIAL_HISTORY,None]
   result=generate(Path(tmp),'123',seed)
   reports=json.loads((Path(tmp)/'planning-diagnostics.json').read_text())
   self.assertEqual(len(reports),2);self.assertIn('317',reports[0]['reason'])
   self.assertIn('under 120 characters',ai.call_args.args[1]['messages'][0]['content'])
 def test_persistent_model_validation_failure_is_bounded_and_diagnosed(self):
  from lyrics_cpu import StoryGenerationError
  with tempfile.TemporaryDirectory() as tmp,patch('relaxation.store.Store') as store,patch('lyrics_cpu.request_story',side_effect=StoryGenerationError('Invalid JSON')) as ai:
   store.return_value.load.side_effect=[INITIAL_HISTORY,None]
   with self.assertRaisesRegex(ValueError,'failed validation'):generate(Path(tmp),'123',seed)
   self.assertEqual(ai.call_count,3)
   self.assertEqual(len(json.loads((Path(tmp)/'planning-diagnostics.json').read_text())),3)
