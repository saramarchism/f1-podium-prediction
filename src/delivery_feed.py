"""Writable experimental cache seeded from integrity-checked delivery snapshots."""
import shutil
import tempfile
from pathlib import Path

from delivery_integrity import ROOT, verify_delivery
from experimental_feed import JolpicaFeed, FeedError


class DeliveryFeed(JolpicaFeed):
    def __init__(self, directory=None, clock=None):
        profile = verify_delivery()
        seed = ROOT / profile['experimental_cache']['immutable_seed']
        target = Path(directory) if directory is not None else ROOT / profile['experimental_cache']['runtime_directory']
        if target.resolve() == seed.resolve() or seed.resolve() in target.resolve().parents:
            raise FeedError('The immutable experimental seed cannot be used as a writable cache.')
        # Never reseed an existing runtime store: retain capture times and let
        # per-snapshot verification expose corruption rather than concealing it.
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.feed-seed-', dir=target.parent) as tmp:
                staged = Path(tmp) / 'cache'
                shutil.copytree(seed, staged)
                try:
                    staged.rename(target)
                except FileExistsError:
                    pass  # Another startup completed initialization first.
        super().__init__(directory=target, clock=clock)

    def _read(self, record):
        digest = record.get('sha256', '')
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest) or record.get('snapshot_file') != digest + '.json':
            raise FeedError('Invalid experimental snapshot identity.')
        return super()._read(record)
