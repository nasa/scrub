"""Tests for the 'scrub diff' utility."""
import json
import sys

from scrub import scrub_cli
from scrub.tools.parsers import translate_results


def create_results(scrub_root, tool_names, warning_count):
    """Create a SARIF results file containing the requested number of warnings for each tool."""
    sarif_dir = scrub_root.joinpath('sarif_results')
    sarif_dir.mkdir(parents=True)

    for tool_name in tool_names:
        warnings = [
            translate_results.create_warning(
                f'{tool_name}{index}',
                scrub_root.joinpath('example.c'),
                index,
                [f'warning {index}'],
                tool_name,
                query=f'RULE{index}'
            )
            for index in range(1, warning_count + 1)
        ]
        translate_results.create_sarif_output_file(
            warnings, '2.1.0', sarif_dir.joinpath(tool_name + '.sarif'), scrub_root, tool_name
        )


def run_diff(monkeypatch, tmp_path):
    """Run 'scrub diff' and return the number of new warnings found in each output file."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['scrub', 'diff', '--baseline-scrub', 'baseline',
                                      '--comparison-scrub', 'comparison'])

    assert scrub_cli.main() == 0

    return {
        output_file.name: json.loads(output_file.read_text())['all']['+']
        for output_file in tmp_path.glob('diff_*.json')
    }


def test_diff_compares_every_tool(monkeypatch, tmp_path):
    """Every tool with results in both directories is compared."""
    create_results(tmp_path.joinpath('baseline'), ['codeql', 'coverity', 'gcc'], 1)
    create_results(tmp_path.joinpath('comparison'), ['codeql', 'coverity', 'gcc'], 3)

    assert run_diff(monkeypatch, tmp_path) == {
        'diff_codeql.sarif.json': 2,
        'diff_coverity.sarif.json': 2,
        'diff_gcc.sarif.json': 2
    }


def test_diff_skips_tools_without_matching_results(monkeypatch, tmp_path):
    """Tools with results in only one of the directories are not compared."""
    create_results(tmp_path.joinpath('baseline'), ['codeql', 'coverity', 'gcc'], 1)
    create_results(tmp_path.joinpath('comparison'), ['coverity', 'gcc', 'pylint'], 2)

    assert run_diff(monkeypatch, tmp_path) == {
        'diff_coverity.sarif.json': 1,
        'diff_gcc.sarif.json': 1
    }
