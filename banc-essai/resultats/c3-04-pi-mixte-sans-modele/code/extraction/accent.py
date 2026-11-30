#!/usr/bin/env python3
"""Put the accents back into text typed without them, with a Claví model.

Needs only ``torch`` and ``safetensors``, and runs on the CPU.

Each language folder of this repository holds one model:

    <language>/model.safetensors   the weights
    <language>/config.json         the architecture (layer count, sizes) and
                                   the language's demo phrase
    <language>/vocab.json          the characters the model reads and writes,
                                   and the accent family of each letter

Command line::

    python restore_accents.py --model-dir fr-FR          # the language's demo phrase
    python restore_accents.py --model-dir fr-FR --text "Le cafe est deja pret."
    python restore_accents.py --model-dir vi-VN --stdin < input.txt > output.txt

Python::

    from restore_accents import AccentRestorer
    restorer = AccentRestorer("fr-FR")
    restorer.restore("Le cafe est deja pret.")

This is the bare model. The Claví app adds confidence thresholds, corrects a
word only once it is complete, and writes the result back into the text field
being typed in; none of that is here, so this script changes every character
the model is asked about, however unsure it is.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
import torch.nn as nn
from safetensors.torch import load_file

FORMAT_VERSION = 1


class AccentRestorationBiLSTM(nn.Module):
    """Character embedding, a bidirectional LSTM, and one output per character.

    The attribute names (``embedding``, ``encoder``, ``head``) are the tensor
    names inside ``model.safetensors``.
    """

    def __init__(self, vocab_size: int, embedding_dim: int, hidden_dim: int, num_layers: int, pad_id: int) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding_dim, padding_idx=pad_id)
        self.encoder = nn.LSTM(
            input_size=embedding_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
        )
        self.head = nn.Linear(hidden_dim * 2, vocab_size)

    def forward(self, input_ids: torch.Tensor, lengths: torch.Tensor) -> torch.Tensor:
        packed = nn.utils.rnn.pack_padded_sequence(
            self.embedding(input_ids),
            lengths.cpu(),
            batch_first=True,
            enforce_sorted=False,
        )
        packed_out, _ = self.encoder(packed)
        encoded, _ = nn.utils.rnn.pad_packed_sequence(packed_out, batch_first=True, padding_value=0.0)
        return self.head(encoded)


class AccentRestorer:
    """Load one language folder and restore accents in text."""

    def __init__(self, model_dir: str | Path) -> None:
        model_dir = Path(model_dir)
        config = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))
        vocab_file = json.loads((model_dir / "vocab.json").read_text(encoding="utf-8"))
        if config.get("format_version") != FORMAT_VERSION:
            raise ValueError(f"{model_dir}: unsupported format_version {config.get('format_version')!r}")

        self.language = config["language"]
        self.demo_phrase: str | None = config.get("demo_phrase")
        self.vocab: list[str] = list(vocab_file["vocab"])
        if len(self.vocab) != config["vocab_size"]:
            raise ValueError(f"{model_dir}: vocab.json has {len(self.vocab)} entries, config.json says {config['vocab_size']}")
        self.char_to_id = {ch: index for index, ch in enumerate(self.vocab)}
        self.pad_id = self.char_to_id[vocab_file["pad_token"]]
        self.unk_id = self.char_to_id[vocab_file["unk_token"]]

        # Constrained decoding: a character may only become a member of its own
        # accent family (the first family that lists it); every other character
        # may only stay itself. Disallowed outputs get -inf before the argmax.
        self.families: list[list[str]] = [list(members) for members in vocab_file["accent_families"].values()]
        self.candidate_mask = torch.full((len(self.vocab), len(self.vocab)), float("-inf"))
        for index, ch in enumerate(self.vocab):
            candidates = self._family(ch)
            self.candidate_mask[index, [self.char_to_id[candidate] for candidate in candidates]] = 0.0

        self.model = AccentRestorationBiLSTM(
            vocab_size=config["vocab_size"],
            embedding_dim=config["embedding_dim"],
            hidden_dim=config["hidden_dim"],
            num_layers=config["num_layers"],
            pad_id=self.pad_id,
        )
        self.model.load_state_dict(load_file(str(model_dir / "model.safetensors")), strict=True)
        self.model.eval()

    def _family(self, ch: str) -> list[str]:
        return next((members for members in self.families if ch in members), [ch])

    def strip_accents(self, text: str) -> str:
        """Replace every letter by the plain letter of its accent family."""
        return "".join(self._family(ch)[0] for ch in text)

    def demo(self) -> tuple[str, str]:
        """The language's demo phrase with its accents stripped, and the restoration."""
        if not self.demo_phrase:
            raise ValueError("this model folder carries no demo_phrase in config.json")
        stripped = self.strip_accents(self.demo_phrase)
        return stripped, self.restore(stripped)

    def _encode(self, text: str) -> list[int]:
        return [self.char_to_id.get(ch, self.unk_id) for ch in text]

    @torch.no_grad()
    def _restore_batch(self, texts: list[str]) -> list[str]:
        encoded = [self._encode(text) for text in texts]
        input_ids = torch.full((len(texts), max(len(ids) for ids in encoded)), self.pad_id, dtype=torch.long)
        for row, ids in enumerate(encoded):
            input_ids[row, : len(ids)] = torch.tensor(ids, dtype=torch.long)
        lengths = torch.tensor([len(ids) for ids in encoded], dtype=torch.long)

        logits = self.model(input_ids, lengths) + self.candidate_mask[input_ids]
        predictions = logits.argmax(dim=-1).tolist()

        restored = []
        for text, ids, prediction in zip(texts, encoded, predictions):
            out = []
            for ch, source_id, predicted_id in zip(text, ids, prediction):
                # Characters the model does not know pass through unchanged.
                if source_id == self.unk_id or predicted_id in (self.unk_id, self.pad_id):
                    out.append(ch)
                else:
                    out.append(self.vocab[predicted_id])
            restored.append("".join(out))
        return restored

    def restore_lines(self, lines: list[str], batch_size: int = 128) -> list[str]:
        """Restore each line independently; empty lines come back empty."""
        restored = list(lines)
        pending = [index for index, line in enumerate(lines) if line]
        for start in range(0, len(pending), batch_size):
            batch = pending[start : start + batch_size]
            for index, text in zip(batch, self._restore_batch([lines[index] for index in batch])):
                restored[index] = text
        return restored

    def restore(self, text: str) -> str:
        """Restore a text of one or more lines."""
        return "\n".join(self.restore_lines(text.split("\n")))


def main() -> int:
    parser = argparse.ArgumentParser(description="Restore accents with a Claví model (CPU).")
    parser.add_argument("--model-dir", required=True, type=Path, help="A language folder, e.g. fr-FR")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text", help="Text to restore (default: the language's demo phrase)")
    source.add_argument("--input-file", type=Path, help="UTF-8 file to restore, line by line")
    source.add_argument("--stdin", action="store_true", help="Restore standard input, line by line")
    parser.add_argument("--batch-size", type=int, default=128)
    args = parser.parse_args()

    restorer = AccentRestorer(args.model_dir)
    if args.text is not None:
        print(restorer.restore(args.text))
        return 0
    if args.input_file is None and not args.stdin:
        stripped, restored = restorer.demo()
        print(f"input:    {stripped}")
        print(f"restored: {restored}")
        return 0
    text = args.input_file.read_text(encoding="utf-8") if args.input_file else sys.stdin.read()
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for line in restorer.restore_lines(lines, batch_size=args.batch_size):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
