import pytest

from scrub.utils.filtering import filter_results


@pytest.mark.parametrize(('tool', 'query', 'expected'), [
    ('gcc', '-Wunused-variable', True),
    ('gcc', '-Wshadow', False),
    ('coverity', '-Wunused-variable', False),
    ('sonarqube', 'python:S1234', True),
    ('sonarqube', 'python', False),
])
def test_ignore_query_check(tmp_path, tool, query, expected):
    ignore_file = tmp_path.joinpath('SCRUBExcludeQueries')
    ignore_file.write_text('GCC: -Wunused-variable\nsonarqube:python:S1234\n')

    assert filter_results.ignore_query_check(tool, query, ignore_file) is expected


@pytest.mark.parametrize('line', ['', '   ', '# noisy queries', '# gcc:-Wshadow', 'gcc', 'gcc:'])
def test_ignore_query_check_skips_lines_without_a_query(tmp_path, line):
    ignore_file = tmp_path.joinpath('SCRUBExcludeQueries')
    ignore_file.write_text(line + '\ngcc:-Wunused-variable\n')

    assert filter_results.ignore_query_check('gcc', '-Wunused-variable', ignore_file)
    assert not filter_results.ignore_query_check('gcc', '-Wshadow', ignore_file)
    assert not filter_results.ignore_query_check('gcc', '', ignore_file)
