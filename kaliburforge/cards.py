# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""This computer's graphics cards, and which suits which model. Needs nothing but Python.

Cards are listed by asking NVIDIA's own nvidia-smi program (it comes with the driver). Each card has a number;
it is the number nvidia-smi gives, which is also the number the models' programs use when they are told to
count cards "in PCI bus order" (this is done wherever a model is started: llama.py, painter.py).

Two things decide what a card suits:
- how much memory it has (the drawing model, at full precision, wants the most);
- whether it does half-precision sums quickly ("fp16"). Cards from NVIDIA's RTX line and later do; the GTX 10
  line and the Quadro P line (the "Pascal" generation) do not, so models are run at full precision on them,
  which takes about twice the memory.

A pick is only a suggestion: every model's card can be set by hand in the Forge's settings.
"""
import re
import subprocess

SLOW_HALF = re.compile(r"GTX\s*(9|10)\d\d|GTX\s*TITAN|TITAN\s*X\b|TITAN\s*Xp|Quadro\s*[KMP]\d|Tesla\s*[KMP]\d", re.I)


class Card:
    __slots__ = ("number", "name", "total_mb", "used_mb")

    def __init__(self, number, name, total_mb, used_mb=0):
        self.number, self.name = int(number), str(name).strip()
        self.total_mb, self.used_mb = int(total_mb), int(used_mb)

    @property
    def quick_half(self):
        """Whether half-precision sums are quick on it."""
        return not SLOW_HALF.search(self.name)

    @property
    def free_mb(self):
        return max(self.total_mb - self.used_mb, 0)

    def describe(self):
        kind = "quick at half precision" if self.quick_half else "full precision only"
        return (f"card {self.number}: {self.name}, {self.total_mb / 1024:.0f} GB "
                f"({self.used_mb / 1024:.1f} GB in use; {kind})")


def read(text):
    """Cards from nvidia-smi's answer to --query-gpu=index,name,memory.total,memory.used (csv, no header)."""
    cards = []
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 3 and parts[0].isdigit():
            try:
                cards.append(Card(parts[0], parts[1], float(parts[2]), float(parts[3]) if len(parts) > 3 else 0))
            except ValueError:
                continue
    return cards


def look(program="nvidia-smi", run=subprocess.run):
    """(cards, problem): this computer's NVIDIA cards, or none and why in plain words."""
    try:
        done = run([program, "--query-gpu=index,name,memory.total,memory.used", "--format=csv,noheader,nounits"],
                   capture_output=True, text=True, timeout=20,
                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except FileNotFoundError:
        return [], "nvidia-smi was not found, so no NVIDIA graphics card (or no driver for one) is on this computer."
    except (OSError, subprocess.SubprocessError) as e:
        return [], f"nvidia-smi could not be asked about the graphics cards ({e})."
    if done.returncode != 0:
        return [], f"nvidia-smi answered with a problem: {(done.stderr or done.stdout).strip()[:200]}"
    cards = read(done.stdout)
    return cards, ("" if cards else "nvidia-smi listed no graphics cards.")


def pick(cards):
    """{"secretary", "brain", "finish"}: the number of the card suggested for each, or None when there is none.
    The brain goes on the card with the most memory; the secretary beside it when both fit, else on the other;
    the finishing touches on a card that is quick at half precision, another than the brain's when there is one."""
    if not cards:
        return {"secretary": None, "brain": None, "finish": None}
    big = max(cards, key=lambda c: (c.total_mb, -c.number))
    quick = [c for c in cards if c.quick_half]
    others = [c for c in quick if c.number != big.number]
    finish = (others or quick or [big])[0]
    return {"secretary": big.number, "brain": big.number, "finish": finish.number}
