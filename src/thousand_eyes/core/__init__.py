"""The investigation engine: evidence, the graph it builds, the clock, and the queue.

This package is the new architecture, and it is deliberately independent of the old
pipeline: nothing here knows about arms, sections or terminals. An arm hands the graph a
claim with its evidence; the graph decides what is proved; the scheduler decides what to
ask next; the budget decides how long we have. The renderer only ever sees the graph's
snapshot, so a presentation bug cannot invent a fact.
"""

from .budget import Budget
from .evidence import Evidence, independent, proved
from .graph import Claim, Investigation, Node
from .scheduler import Job, Scheduler

__all__ = ["Budget", "Evidence", "independent", "proved", "Claim", "Investigation",
           "Node", "Job", "Scheduler"]
