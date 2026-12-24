import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from builder.content_builder import ContentBuilder
from main import build_repository_prompt_blocks
from writer.output_writer import split_into_chunks, write_output


class SplitIntoChunksTest(unittest.TestCase):
    def test_size_is_measured_in_utf8_bytes(self):
        # 'あ' is 3 bytes in UTF-8
        self.assertEqual(split_into_chunks(['ああ', 'ああ'], 11), ['ああ', 'ああ'])

    def test_exact_limit_fits_in_one_chunk(self):
        self.assertEqual(split_into_chunks(['ああ', 'ああ'], 12), ['ああああ'])

    def test_oversized_block_is_kept_alone_and_whole(self):
        self.assertEqual(split_into_chunks(['a', 'b' * 10, 'c'], 5), ['a', 'b' * 10, 'c'])


class WriteOutputTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, blocks, max_bytes=0):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            paths = write_output(blocks, str(self.dir / 'out.txt'), max_bytes)
        return paths, err.getvalue()

    def test_joined_parts_equal_unsplit_output(self):
        blocks = ['header\r\n', 'ファイル\n', 'x' * 50]
        parts, _ = self.write(blocks, 16)
        joined = b''.join(p.read_bytes() for p in parts)
        (whole,), _ = self.write(blocks)
        self.assertEqual(joined, whole.read_bytes())

    def test_empty_repository_produces_header_only(self):
        blocks = build_repository_prompt_blocks(ContentBuilder([]))
        parts, _ = self.write(blocks, 1024)
        self.assertEqual([p.name for p in parts], ['out_001.txt'])
        self.assertEqual(parts[0].read_text(encoding='utf-8'), blocks[0])

    def test_name_order_matches_part_order_beyond_999(self):
        parts, _ = self.write([f'{i}\n' for i in range(1001)], 1)
        self.assertEqual(parts[0].name, 'out_0001.txt')
        self.assertEqual(sorted(parts), parts)

    def test_left_over_parts_are_kept_and_reported(self):
        self.write(['a', 'b'], 1)
        _, err = self.write(['a'], 1)
        self.assertIn('out_002.txt was not written', err)
        self.assertTrue((self.dir / 'out_002.txt').exists())


if __name__ == '__main__':
    unittest.main()
