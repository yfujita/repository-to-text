"""Main entry point for repository-to-text tool.

This module reads a repository path from REPO_PATH environment variable,
processes the repository structure and content, and outputs a formatted
text representation suitable for AI prompts, either to stdout or to files.
"""
import argparse
import os
import sys
from typing import List
from reader.repository_reader import RepositoryReader
from builder.content_builder import ContentBuilder
from writer.output_writer import parse_size, write_output

def main() -> None:
    """Main entry point for the repository-to-text tool."""
    args = parse_args()
    repo_path = os.getenv('REPO_PATH', '')
    if repo_path == '':
        print('REPO_PATH is not set.', file=sys.stderr)
        exit(1)
    ignore_dirs = [d for d in os.getenv('IGNORE_DIRS', '').split(',') if d]
    reader = RepositoryReader(repo_path, ignore_dirs=ignore_dirs)
    whole_structure: list = reader.get_whole_structure()

    builder = ContentBuilder(whole_structure)
    blocks = build_repository_prompt_blocks(builder)
    # Same trailing newline as print(), so files match redirected stdout
    blocks[-1] += '\n'

    if args.output:
        write_output(blocks, args.output, args.split_size)
    else:
        sys.stdout.write(''.join(blocks))

def parse_args() -> argparse.Namespace:
    """Parse command line options, falling back to environment variables."""
    parser = argparse.ArgumentParser(description='Convert a repository into text.')
    parser.add_argument('-o', '--output', default=os.getenv('OUTPUT_PATH', ''),
                        help='output file (default: stdout)')
    parser.add_argument('-s', '--split-size', default=os.getenv('SPLIT_SIZE', ''),
                        help='max size per output file, e.g. 50000, 100K, 2M')
    args = parser.parse_args()

    if args.split_size:
        if not args.output:
            parser.error('--split-size requires --output')
        try:
            args.split_size = parse_size(args.split_size)
        except ValueError as e:
            parser.error(str(e))
    else:
        args.split_size = 0
    return args

def build_repository_prompt_blocks(content_builder: ContentBuilder) -> List[str]:
    """Build the prompt text from repository content as indivisible blocks.

    Args:
        content_builder: ContentBuilder instance with repository structure.

    Returns:
        The header with the project tree, followed by one block per file.
    """
    header = ''.join([
        'The following shows the file structure and code text of the project.\n\n',
        '# Project Tree\n',
        content_builder.build_project_tree_text(),
        '\n',
        '# Code List\n',
    ])
    return [header] + content_builder.build_code_blocks()

if __name__ == '__main__':
    main()