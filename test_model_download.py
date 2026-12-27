import unittest
from unittest.mock import Mock
import requests
from relaxation.model_download import load_model

class ModelDownloadTests(unittest.TestCase):
 def test_connection_failure_recovers_without_changing_request(self):
  model=object();operation=Mock(side_effect=[requests.ConnectionError('private URL'),model]);pause=Mock()
  self.assertIs(load_model(operation,pause),model);self.assertEqual(operation.call_count,2)
 def test_cache_miss_retries_are_bounded(self):
  error=type('LocalEntryNotFoundError',(OSError,),{})('not in cache');operation=Mock(side_effect=error)
  with self.assertRaises(OSError):load_model(operation,lambda _:None)
  self.assertEqual(operation.call_count,4)
 def test_permanent_403_does_not_retry(self):
  response=Mock(status_code=403);error=requests.HTTPError(response=response);operation=Mock(side_effect=error)
  with self.assertRaises(requests.HTTPError):load_model(operation,lambda _:None)
  operation.assert_called_once()
 def test_configuration_error_does_not_retry(self):
  operation=Mock(side_effect=ValueError('bad configuration'))
  with self.assertRaises(ValueError):load_model(operation,lambda _:None)
  operation.assert_called_once()

 def test_wrapped_rate_limit_honors_retry_after(self):
  response=Mock(status_code=429,headers={'Retry-After':'120'})
  error=OSError('cache unavailable');error.__cause__=requests.HTTPError(response=response)
  operation=Mock(side_effect=[error,object()]);pause=Mock()
  load_model(operation,pause)
  self.assertGreaterEqual(pause.call_args.args[0],120)
  self.assertEqual(operation.call_count,2)
