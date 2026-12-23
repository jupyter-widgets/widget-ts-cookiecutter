
import os
import sys

import pytest

HERE = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.dirname(HERE)

pytest_plugins = "pytester"

use_shell = os.name == 'nt'


@pytest.fixture(scope='session')
def example_instance(tmpdir_factory):
    from cookiecutter.main import cookiecutter
    import pip

    tmpdir = tmpdir_factory.mktemp('example_instance')

    with tmpdir.as_cwd():
        cookiecutter(PROJECT_ROOT, no_input=True, config_file=os.path.join(HERE, 'testconfig.yaml'))
        instance_path = tmpdir.join('jupyter-widget-testwidgets')
        with instance_path.as_cwd():
            print(str(instance_path))
            try:
                pip.main(['install', '-v', '-e', '.[test]'])
                yield instance_path
            finally:
                try:
                    pip.main(['uninstall', 'jupyter_widget_testwidgets', '-y'])
                except Exception:
                    pass


def test_python_tests(example_instance, testdir):
    with example_instance.as_cwd():
        testdir.runpytest()


def test_js_tests(example_instance):
    from subprocess import check_call

    cmd = ['npm', 'test']
    with example_instance.as_cwd():
        check_call(cmd, stdout=sys.stdout, stderr=sys.stderr, shell=use_shell)


def test_tbump(tmp_path):
    tbump_cli = pytest.importorskip('tbump.cli')
    import tomlkit
    from cookiecutter.main import cookiecutter

    cookiecutter(
        PROJECT_ROOT,
        no_input=True,
        config_file=os.path.join(HERE, 'testconfig.yaml'),
        output_dir=str(tmp_path),
    )
    instance_path = tmp_path / 'jupyter-widget-testwidgets'
    version_file = instance_path / 'jupyter_widget_testwidgets' / '_version.py'
    pyproject_file = instance_path / 'pyproject.toml'

    for new_version, expected_info in [
        ('0.1.0', (0, 1, 0)),
        ('0.2.0.dev0', (0, 2, 0, '.dev0')),
        ('0.2.0a1', (0, 2, 0, 'a1')),
    ]:
        tbump_cli.run(['--only-patch', '--non-interactive', '-C', str(instance_path), new_version])
        namespace = {}
        exec(version_file.read_text(), namespace)
        assert namespace['__version__'] == new_version
        assert namespace['version_info'] == expected_info

        pyproject_data = tomlkit.loads(pyproject_file.read_text())
        assert pyproject_data['project']['version'] == new_version
        assert pyproject_data['tool']['tbump']['version']['current'] == new_version
