"""Write the generated text to files, optionally split by size."""
import re
import sys
from pathlib import Path
from typing import List

SIZE_UNITS = {'': 1, 'K': 1024, 'M': 1024 ** 2}


def parse_size(text: str) -> int:
    """Parse a size such as '50000', '100K', '100KB' or '2M' into bytes.

    Raises:
        ValueError: If the text is not a positive size.
    """
    match = re.fullmatch(r'(\d+)(?:([KM])B?)?', text.strip(), re.IGNORECASE)
    if not match or int(match.group(1)) == 0:
        raise ValueError(f'invalid size: {text!r} (examples: 50000, 100K, 2M)')
    return int(match.group(1)) * SIZE_UNITS[(match.group(2) or '').upper()]


def split_into_chunks(blocks: List[str], max_bytes: int) -> List[str]:
    """Pack blocks, in order, into chunks of at most max_bytes (UTF-8).

    A block is never divided. A block larger than max_bytes becomes
    a chunk of its own.
    """
    chunks: List[str] = []
    current: List[str] = []
    current_size = 0
    for block in blocks:
        size = len(block.encode('utf-8'))
        if current and current_size + size > max_bytes:
            chunks.append(''.join(current))
            current, current_size = [], 0
        current.append(block)
        current_size += size
    if current:
        chunks.append(''.join(current))
    return chunks


def write_output(blocks: List[str], output_path: str, max_bytes: int = 0) -> List[Path]:
    """Write blocks to output_path, or to numbered files when max_bytes is set.

    With max_bytes, 'out.txt' becomes 'out_001.txt', 'out_002.txt', ...

    Returns:
        Paths of the written files.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if max_bytes:
        chunks = split_into_chunks(blocks, max_bytes)
        # widen the number so that name order matches part order
        digits = max(3, len(str(len(chunks))))
        paths = [path.with_name(f'{path.stem}_{i:0{digits}d}{path.suffix}')
                 for i in range(1, len(chunks) + 1)]
    else:
        chunks = [''.join(blocks)]
        paths = [path]

    for chunk_path, chunk in zip(paths, chunks):
        # newline='' keeps the byte size identical to what was measured
        chunk_path.write_text(chunk, encoding='utf-8', newline='')
        print(f'Wrote {chunk_path.name} ({chunk_path.stat().st_size} bytes)', file=sys.stderr)

    if max_bytes:
        _warn_stale_parts(path, paths)
    return paths


def _warn_stale_parts(path: Path, written: List[Path]) -> None:
    """Warn about numbered files left over from an earlier run."""
    pattern = re.compile(re.escape(path.stem) + r'_\d{3,}' + re.escape(path.suffix))
    for other in sorted(path.parent.iterdir()):
        if pattern.fullmatch(other.name) and other not in written:
            print(f'Warning: {other.name} was not written by this run (left over?)', file=sys.stderr)
