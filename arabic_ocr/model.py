import torch
from torch import nn

from .text import ALPHABET


def block(inputs, outputs, pool):
    return nn.Sequential(nn.Conv2d(inputs, outputs, 3, padding=1, bias=False), nn.BatchNorm2d(outputs), nn.ReLU(inplace=True), nn.MaxPool2d(pool) if pool else nn.Identity())


class Reader(nn.Module):
    """Looks at the line in narrow columns from right to left, remembers what is on both sides of each, and names two letters per column.

    Alef can be thinner than one column, so a single answer per column would lose letters.
    """

    PER_COLUMN = 2

    def __init__(self, classes: int = len(ALPHABET) + 1, width: int = 192):
        super().__init__()
        self.eyes = nn.Sequential(
            block(1, 24, 2), block(24, 48, 2), block(48, 96, None), block(96, 128, (2, 1)), block(128, 160, None), block(160, 160, (2, 1)),
            nn.Conv2d(160, 224, (3, 3), padding=(0, 1), bias=False), nn.BatchNorm2d(224), nn.ReLU(inplace=True), nn.Dropout2d(0.1),
        )
        self.memory = nn.LSTM(224, width, num_layers=2, bidirectional=True, batch_first=True, dropout=0.15)
        self.answer = nn.Linear(2 * width, classes * self.PER_COLUMN)
        self.classes = classes

    def forward(self, lines: torch.Tensor) -> torch.Tensor:
        """Takes (batch, 1, 48, width) with ink near 1, and returns the log-probability of every letter at every step."""
        columns = self.eyes(lines.flip(-1).contiguous(memory_format=torch.channels_last)).squeeze(2).transpose(1, 2)
        remembered, _ = self.memory(columns)
        return self.answer(remembered).view(len(lines), -1, self.classes).log_softmax(-1)

    @classmethod
    def steps(cls, width):
        """How many answers a line of this many pixels gets."""
        return width // 4 * cls.PER_COLUMN
