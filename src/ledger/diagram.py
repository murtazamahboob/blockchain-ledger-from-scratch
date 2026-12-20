"""Deterministic SVG chain diagram (no external assets)."""

from __future__ import annotations

import html
from typing import Sequence

from .chain import Block


def chain_svg(blocks: Sequence[Block], width: int = 880) -> str:
    box_w, box_h, gap, top = 180, 92, 36, 36
    height = top + box_h + 30
    needed = len(blocks) * (box_w + gap) + gap
    width = max(width, needed)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" font-family="monospace">',
        f'<rect width="{width}" height="{height}" fill="#0d1117"/>',
        f'<text x="{gap}" y="22" fill="#e6edf3" font-size="14">Blockchain ledger — {len(blocks)} blocks</text>',
    ]
    for i, block in enumerate(blocks):
        x = gap + i * (box_w + gap)
        parts.append(
            f'<rect x="{x}" y="{top}" width="{box_w}" height="{box_h}" rx="8" '
            f'fill="#161b22" stroke="#30363d"/>'
        )
        lines = [
            f"block {block.index}",
            f"txs: {len(block.transactions)}",
            f"nonce: {block.nonce}",
            f"hash: {block.hash[:10]}…",
            f"prev: {block.previous_hash[:10]}…",
        ]
        for j, line in enumerate(lines):
            parts.append(
                f'<text x="{x + 10}" y="{top + 22 + j * 15}" fill="#e6edf3" '
                f'font-size="11">{html.escape(line)}</text>'
            )
        if i + 1 < len(blocks):
            ax = x + box_w + 4
            ay = top + box_h // 2
            parts.append(
                f'<line x1="{ax}" y1="{ay}" x2="{ax + gap - 8}" y2="{ay}" stroke="#58a6ff" stroke-width="2"/>'
            )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"
