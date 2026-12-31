import re

import pytest

from scrub.tools.parsers import get_gcc_warnings

FINDING_REGEX = re.compile(r'^(gcc\d+) <Low> :.*:(\d+): \n    GCC Compiler Warning:\n\s+(.*)$', re.MULTILINE)


def parse(tmp_path, log):
    """Run the GCC parser on a build log and return the (id, line, first detail line) of every reported finding."""
    tmp_path.joinpath('gcc_build.log').write_text(log)
    output_file = tmp_path.joinpath('gcc.scrub')

    get_gcc_warnings.parse_warnings(tmp_path, {}, parsed_output_file=output_file)

    return [(finding_id, int(line), detail) for finding_id, line, detail in
            FINDING_REGEX.findall(output_file.read_text())]


def warning(line, name):
    return ("a.c:{0}:7: warning: unused variable '{1}' [-Wunused-variable]\n"
            "    {0} |   int {1};\n"
            "      |       ^\n").format(line, name)


def test_consecutive_warnings_are_all_reported(tmp_path):
    findings = parse(tmp_path, "gcc -Wall -c a.c\n"
                               "a.c: In function 'f':\n" + warning(3, 'x') + warning(4, 'y') + warning(5, 'z') +
                               "a.c: In function 'g':\n" + warning(9, 'w'))

    assert [finding[:2] for finding in findings] == [('gcc001', 3), ('gcc002', 4), ('gcc003', 5), ('gcc004', 9)]
    assert all("'{}'".format(name) in finding[2] for name, finding in zip('xyzw', findings))


def test_file_scope_warning_is_reported(tmp_path):
    findings = parse(tmp_path, "a.c:1:12: warning: 'f' defined but not used [-Wunused-function]\n")

    assert [finding[1] for finding in findings] == [1]


def test_duplicate_warnings_are_omitted(tmp_path):
    findings = parse(tmp_path, "a.c: In function 'f':\n" + warning(3, 'x') + warning(3, 'x') + warning(4, 'y'))

    assert [finding[:2] for finding in findings] == [('gcc001', 3), ('gcc002', 4)]


def test_warnings_without_column_numbers(tmp_path):
    findings = parse(tmp_path, "a.c: In function 'f':\na.c:3: warning: first\na.c:4: warning: second\n")

    assert [finding[1] for finding in findings] == [3, 4]


@pytest.mark.parametrize('line', ['Makefile:12: warning: overriding recipe for target',
                                  'cc1: warning: command-line option is not valid for C'])
def test_other_tool_warnings_are_ignored(tmp_path, line):
    assert parse(tmp_path, line + '\n') == []
