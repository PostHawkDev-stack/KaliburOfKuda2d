# KaliburOfKuda: original code, MIT licence (see LICENSE and PROVENANCE.md).
"""The maker's own kind of problem."""


class ForgeError(Exception):
    """Something the maker could not do, said in plain words (the words are meant to be shown as they are).
    said: what a model or program itself said, kept for the log."""

    def __init__(self, words, said=""):
        super().__init__(words)
        self.said = str(said or "")
