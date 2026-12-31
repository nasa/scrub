import re
import pathlib
import logging
from scrub.tools.parsers import translate_results

WARNING_LEVEL = 'Low'
ID_PREFIX = 'gcc'
WARNING_REGEX = re.compile(r'^(?P<file>\S.*?):(?P<line>\d+):(?P<column>\d+:)?\s*warning:', re.IGNORECASE)


def parse_warnings(analysis_dir, tool_config_data, raw_input_file=None, parsed_output_file=None):
    """This function parses the raw GCC compiler warnings into the SCRUB format.

    Inputs:
        - analysis_dir: Absolute path to the raw SonarQube output file directory [string]
        - tool_config_data: Dictionary of scrub configuration data [dict]
    """

    # Initialize the variables
    warning_count = 1
    warning_list = []
    raw_warnings = []
    warning_message = None
    context_found = False

    # Set the input file
    if raw_input_file is None:
        raw_input_file = analysis_dir.joinpath('gcc_build.log')

    # Set the output file
    if parsed_output_file is None:
        parsed_output_file = tool_config_data.get('raw_results_dir').joinpath('gcc_compiler_raw.scrub')

    # Print a status message
    logging.info('')
    logging.info('\tParsing results...')
    logging.info('\t>> Executing command: get_gcc_warnings.parse_warnings(%s, %s)', str(raw_input_file),
                 str(parsed_output_file))
    logging.info('\t>> From directory: %s', str(pathlib.Path().absolute()))

    # Read in the input data
    with open(raw_input_file, 'r') as input_fh:
        input_data = input_fh.readlines()

    # Iterate through every line of the input file
    for line in input_data:
        location = WARNING_REGEX.match(line)

        # Other tools, such as make, also print <file>:<line>: warnings. Without a column number, only accept the
        # warning once GCC has printed the context of a finding.
        if location and (location.group('column') or context_found):
            # Split the line and store the data
            warning_message = ['GCC Compiler Warning:', '\t' + line.rstrip()]
            warning_list.append([pathlib.Path(location.group('file')).resolve(), int(location.group('line')),
                                 warning_message])

        elif warning_message and line.startswith(' '):
            warning_message.append('\t' + line.rstrip())

        else:
            # Any other line marks the end of the current warning
            warning_message = None
            if 'in function' in line.lower() or 'in file' in line.lower():
                context_found = True

    # Create the warnings, skipping any that have been reported before
    reported_warnings = set()
    for warning_file, warning_line, warning_message in warning_list:
        warning = (warning_file, warning_line, tuple(warning_message))
        if warning in reported_warnings:
            logging.info('\t>> Duplicate warning omitted.')
            continue

        reported_warnings.add(warning)
        warning_id = ID_PREFIX + str(warning_count).zfill(3)
        raw_warnings.append(translate_results.create_warning(warning_id, warning_file, warning_line,
                                                             warning_message, ID_PREFIX, WARNING_LEVEL))

        # Increment the warning count
        warning_count = warning_count + 1

    # Create the SCRUB output file
    translate_results.create_scrub_output_file(raw_warnings, parsed_output_file)
