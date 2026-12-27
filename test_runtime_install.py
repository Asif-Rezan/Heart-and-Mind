import subprocess
import unittest
from unittest.mock import patch
from runtime_install import install,VERSION


class RuntimeInstallTests(unittest.TestCase):
    def test_successful_wheel_does_not_build_source(self):
        with patch('runtime_install.Path.read_text',return_value='llama-cpp-python=='+VERSION),patch('runtime_install.subprocess.run') as run:
            install('requirements-story.txt')
        self.assertEqual(run.call_count,1)

    def test_failed_wheel_uses_same_pinned_official_source_with_build_limit(self):
        with patch('runtime_install.Path.read_text',return_value='llama-cpp-python=='+VERSION),patch('runtime_install.subprocess.run',side_effect=[subprocess.CalledProcessError(1,['pip']),None]) as run:
            install('requirements-lyrics.txt')
        command=run.call_args.args[0]
        self.assertIn('https://pypi.org/simple',command);self.assertIn('llama-cpp-python=='+VERSION,command)
        self.assertIn('--no-binary=llama-cpp-python',command)
        self.assertEqual(run.call_args.kwargs['env']['CMAKE_BUILD_PARALLEL_LEVEL'],'2')
        self.assertNotIn('--trusted-host',command)

    def test_failed_source_install_propagates_and_invalid_file_is_refused(self):
        with patch('runtime_install.Path.read_text',return_value='llama-cpp-python=='+VERSION),patch('runtime_install.subprocess.run',side_effect=subprocess.CalledProcessError(1,['pip'])) as run,self.assertRaises(subprocess.CalledProcessError):
            install('requirements-story.txt')
        self.assertEqual(run.call_count,2)
        with self.assertRaises(ValueError):install('other.txt')
