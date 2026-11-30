# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""Springs: what gives the avatar's motion its follow-through and overshoot. Needs nothing but Python.

A spring chases a target: it is pulled toward it (stiffness, "omega": how quick) and slowed by damping
("zeta": below 1 it overshoots and swings, 1 settles without overshoot). Each step adds the pull to the speed
and the speed to the position (the usual step-by-step way of moving a damped spring). Long steps are cut
into short ones, so a stiff spring stays steady whatever the picture rate.

Moved from PostHawk's plugins/studio/kalibur_worker.py (our own code, 2026-11-20); behaviour unchanged.
"""
import math

LONGEST_SUBSTEP = 0.35      # a sub-step is at most this much of one radian of the spring's own motion


class Spring:
    """A damped spring that chases a target. x is where it is, v how fast it moves."""

    __slots__ = ("x", "v", "w", "z")

    def __init__(self, omega, zeta, x=0.0):
        self.x, self.v, self.w, self.z = x, 0.0, omega, zeta

    def step(self, target, dt):
        """Move on by dt seconds toward target; gives the new position."""
        n = max(1, int(math.ceil(dt * self.w / LONGEST_SUBSTEP)))     # small steps keep stiff springs steady
        h = dt / n
        for _ in range(n):
            a = self.w * self.w * (target - self.x) - 2 * self.z * self.w * self.v
            self.v += a * h
            self.x += self.v * h
        return self.x

    def kick(self, velocity):
        """A sudden push (a twitch, a flick)."""
        self.v += velocity
