"""Where the dossier comes from.

The interface never talks to the analysis code directly and never reads evidence:
it asks this module for one thing - a Dossier, plus progress while it is being
built - and renders whatever comes back. That keeps the renderer unable to
invent a fact, and it means the interface keeps working when the pipeline moves.

Resolution order, first that exists wins:
  1. `thousand_eyes.core.run.investigate` - the same engine the command line runs, and the
     same Dossier object. One engine, one renderer: the interface used to run the old
     pipeline, so every improvement in the new engine was invisible at the one door most
     people walk through.
  2. `thousand_eyes.pipeline.run_email` - the classic engine, kept behind an explicit
     engine="classic" flag for comparison, never as a silent third path.
  3. the engine plus its proof ledger - only when neither of the above exists.
  4. the sample dossier - only when explicitly asked for, for demos and tests.
If none of them can produce a dossier the interface says so in one calm line
rather than rendering an empty report, because an empty report reads as
"we looked and there is nothing", which would be a lie.
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect

from .model import Progress

# How often the progress view is told about a change it has not seen.
TICK_MIN_SECONDS = 0.05


class NotWired(RuntimeError):
    """No path to a Dossier exists in this build."""


def _thin_dossier(seed: str = "subject12345@gmail.com"):
    """The shape a real run produces today: two proved sections, two lines.

    Modelled on tonight's live output - a name from the GitHub author-email search
    and the account that proved it - so the layout can be judged against the real
    case instead of against a full one.
    """
    from ..dossier_model import Dossier, Line, Section

    return Dossier(seed_email=seed, sections=[
        Section(1, "Who they are", [
            Line(text="Full name: Harsha N",
                 proofs=["https://github.com/search?q=subject12345%40gmail.com&type=commits"],
                 note="author-email match on a public commit"),
        ]),
        Section(9, "Accounts", [
            Line(text="GitHub: harshaxyZ",
                 proofs=["https://github.com/harshaxyZ", "https://api.github.com/users/harshaxyZ"],
                 note="profile exists, email keyed"),
        ]),
    ], meta={"sample": True})


def _long_dossier(seed: str = "subject12345@gmail.com", n: int = 400):
    """A dossier the size of a real 3000-platform sweep, to see how it scrolls."""
    from ..dossier_model import Dossier, Line, Section

    accounts = [Line(text="Account %03d: handle%03d" % (i, i),
                     proofs=["https://platform%02d.example/u/handle%03d" % (i % 40, i),
                             "https://github.com/harshaxyZ"])
                for i in range(n)]
    return Dossier(seed_email=seed, sections=[
        Section(1, "Who they are", [Line("Full name: Harsha N",
                                         ["https://github.com/search?q=x&type=commits"])]),
        Section(9, "Accounts", accounts),
    ], meta={"sample": True})


def _sample_dossier(seed: str = ""):
    """A hand-made dossier. Every line here is invented for the demo, and the
    document says so in its meta line - the interface's own sample, not a run."""
    from ..dossier_model import Dossier, Line, Section

    def L(text, *proofs):
        return Line(text=text, proofs=list(proofs))

    sections = [
        Section(1, "Who they are", [
            L("Full name: Asha Rao",
              "https://github.com/asha-rao", "https://gravatar.com/asha.rao",
              "https://keybase.io/asha_rao"),
            L("What they are: student, undergraduate, Bengaluru",
              "https://www.linkedin.com/in/asha-rao", "https://github.com/asha-rao"),
        ]),
        Section(2, "The email", [
            L("Email: asha.rao@example.org",
              "https://gravatar.com/asha.rao", "https://haveibeenpwned.com/"),
        ]),
        Section(3, "Phone", [
            L("Phone: +91 98xxx 41xxx (India, mobile)",
              "https://github.com/asha-rao", "https://keybase.io/asha_rao"),
        ]),
        Section(4, "Gender", [
            L("Gender: she/her, stated on profile",
              "https://github.com/asha-rao", "https://mastodon.social/@asha_rao"),
        ]),
        Section(5, "Age and date of birth", [
            L("Date of birth: 2004-03-11",
              "https://github.com/asha-rao", "https://www.reddit.com/user/asha_rao"),
            L("Age: 22",
              "https://github.com/asha-rao", "https://www.reddit.com/user/asha_rao"),
        ]),
        Section(6, "Work and study", [
            L("School / university: RV College of Engineering, Bengaluru",
              "https://www.linkedin.com/in/asha-rao", "https://github.com/asha-rao"),
            L("Role / occupation: software engineering intern",
              "https://www.linkedin.com/in/asha-rao", "https://dev.to/asha_rao"),
        ]),
        Section(7, "Social", [
            L("Instagram: @asha.rao",
              "https://www.instagram.com/asha.rao/", "https://github.com/asha-rao"),
            L("Reddit: u/asha_rao",
              "https://www.reddit.com/user/asha_rao", "https://github.com/asha-rao"),
            L("Mastodon: @asha_rao@mastodon.social",
              "https://mastodon.social/@asha_rao", "https://keybase.io/asha_rao"),
        ]),
        Section(8, "Professional networks", [
            L("LinkedIn: /in/asha-rao",
              "https://www.linkedin.com/in/asha-rao", "https://github.com/asha-rao"),
            L("GitHub: asha-rao, 41 public repositories",
              "https://github.com/asha-rao", "https://api.github.com/users/asha-rao"),
        ]),
        Section(9, "Accounts", [
            L("Codeberg: asha_rao",
              "https://codeberg.org/asha_rao", "https://keybase.io/asha_rao"),
            L("Hacker News: asha_rao",
              "https://news.ycombinator.com/user?id=asha_rao", "https://github.com/asha-rao"),
            L("npm: asha-rao",
              "https://www.npmjs.com/~asha-rao", "https://github.com/asha-rao"),
            L("Steam: asha_rao",
              "https://steamcommunity.com/id/asha_rao", "https://github.com/asha-rao"),
        ]),
        Section(10, "Where they are", [
            L("Country: India",
              "https://github.com/asha-rao", "https://www.linkedin.com/in/asha-rao"),
            L("City: Bengaluru, Karnataka",
              "https://github.com/asha-rao", "https://mastodon.social/@asha_rao"),
        ]),
        Section(11, "History", [
            L("Handle asha_rao first seen 2016, asha.rao from 2021",
              "https://web.archive.org/web/2016/https://github.com/asha-rao",
              "https://web.archive.org/web/2021/https://github.com/asha-rao"),
        ]),
        Section(12, "Leaks and exposed logins", [
            L("Exposed data: email, password hash, in one 2019 breach",
              "https://haveibeenpwned.com/account/asha.rao@example.org",
              "https://xposedornot.com/"),
            L("Exposed login: asha.rao@example.org, reused password",
              "https://haveibeenpwned.com/account/asha.rao@example.org",
              "https://xposedornot.com/"),
        ]),
    ]
    return Dossier(seed_email=seed or "asha.rao@example.org", sections=sections,
                   meta={"sample": True}, leads_held=3)


# The sample run, so the progress view has something real to draw in a demo.
_SAMPLE_ARMS = [
    ("gravatar", 2), ("github_user", 1), ("github_commits", 3), ("keybase", 1),
    ("bluesky", 0), ("mastodon", 1), ("hackernews", 1), ("npm_user", 1),
    ("codeberg", 1), ("steam", 1), ("wmn_sweep", 6), ("xposedornot", 2),
    ("leakcheck", 1), ("dorks", 4), ("wayback", 2), ("crtsh", 0),
]


async def run_sample(seed: str, progress: Progress, thin: bool = False) -> "object":
    if thin == "long":
        progress.total = 1
        progress.observe("wmn_sweep", "ok", 400)
        progress.advance(400)
        progress.finished = True
        return _long_dossier(seed or "subject12345@gmail.com")
    if thin:
        progress.total = 3
        for name, found in (("gravatar", 0), ("github_user", 1), ("github_commits", 1)):
            await asyncio.sleep(0.06)
            progress.observe(name, "ok", found)
            progress.advance(found)
        progress.finished = True
        return _thin_dossier(seed or "subject12345@gmail.com")
    progress.total = len(_SAMPLE_ARMS) + 9
    for name, found in _SAMPLE_ARMS:
        await asyncio.sleep(0.06)
        progress.observe(name, "ok", found)
        progress.advance(found)
    for name in ("sherlock", "maigret", "urlscan", "searx", "ahmia", "wikidata",
                 "orcid", "circadian", "phone_meta"):
        await asyncio.sleep(0.04)
        progress.observe(name, "skipped" if name == "ahmia" else "ok", 0)
        progress.advance(0)
    progress.finished = True
    return _sample_dossier(seed)


def _call_with_progress(fn, seed: str, on_tick, budget=None):
    """Call a pipeline entry point with a progress hook, whichever way it takes one.

    The pipeline is being written by someone else tonight; rather than freeze an
    argument name in two places, this reads the signature and passes the hook the
    way that function actually accepts it.
    """
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        params = {}
    # The engine calls its progress hook with (arm, state, node); the interface's own hook
    # takes nothing. Adapting here keeps the engine's signature honest instead of forcing
    # the interface to know how the engine reports progress.
    hook = on_tick
    try:
        if not inspect.signature(on_tick).parameters:
            hook = lambda *a, **k: on_tick()
    except (TypeError, ValueError):
        pass
    extra = {}
    if budget and "budget" in params:
        # The interface's budget knob has to reach the run, or the interface silently runs
        # on whatever the pipeline's own default happens to be.
        extra["budget"] = float(budget)
    for name in ("on_progress", "progress", "on_event", "callback"):
        if name in params:
            return fn(seed, **{name: hook, **extra})
    return fn(seed, **extra)


@contextlib.contextmanager
def _tap_tracker(progress: Progress, on_tick):
    """Watch the engine's own counters without the engine knowing.

    The engine builds its progress Tracker internally and keeps it local, so the
    only place its live numbers surface is that object. This swaps in a subclass
    that forwards every update here and then stays silent on the terminal, so the
    interface can draw the numbers the engine is already computing. If the engine
    changes shape, this degrades to no live numbers instead of breaking the run.
    """
    try:
        from .. import engine as engine_mod
        original = engine_mod.Tracker
    except Exception:
        yield
        return

    class _Tap(original):  # type: ignore[misc, valid-type]
        def __init__(self, stats, quiet: bool = False):
            super().__init__(stats, quiet=True)   # silent: the view owns the screen
            self.stats = stats
            progress.sync(stats)

        def update(self, last: str = "") -> None:
            progress.sync(self.stats)
            if last:
                name = str(last).split(" · ")[0].strip()
                progress.current = str(last)[:160]
                if name and name not in ("lead",) and not name.startswith("new lead"):
                    if any(w.name == name for w in progress.workers):
                        pass
                    else:
                        progress.observe(name, "running", 0)
            on_tick()

    engine_mod.Tracker = _Tap
    try:
        yield
    finally:
        engine_mod.Tracker = original


async def run_engine(seed: str, progress: Progress, budget: float = 120.0) -> "object":
    """Engine path: run the scan, then read the dossier the run produced."""
    from ..dossier_model import Dossier
    from ..engine import Engine

    ticks = {"n": 0.0}
    loop = asyncio.get_running_loop()

    def on_tick():
        ticks["n"] += 1

    with _tap_tracker(progress, on_tick):
        engine = Engine(budget=budget, quiet=True)
        result = await engine.run(seed, "email")

    progress.finished = True
    dossier = getattr(result, "dossier", None)
    if dossier is not None:
        return dossier
    ledger = getattr(result, "ledger", None)
    if ledger is not None:
        return Dossier.from_ledger(ledger, seed_email=seed,
                                   meta={"elapsed": result.stats.get("elapsed")})
    raise NotWired("the scan finished but produced no dossier")


async def run_pipeline(seed: str, progress: Progress, budget: float = 120.0,
                       engine: str = "v2"):
    """The run the interface makes: the same one the command line makes.

    engine="v2" (the default) is core.run.investigate, the graph engine the command line
    uses. engine="classic" is the old pipeline, kept for comparison only.
    """
    fn = None
    if engine != "classic":
        from ..core.run import investigate as fn  # noqa: F811
    if fn is None:
        from .. import pipeline  # noqa: F401  (import guarded by the caller)
        fn = getattr(pipeline, "run_email", None)
    if fn is None:
        raise NotWired("neither core.run.investigate nor pipeline.run_email is available")

    def on_tick(*event):
        """Translate the engine's progress event into what the view draws.

        The engine reports (arm, state, node) as each job starts and finishes. The view
        wants a name and a count, so this is the one place the two vocabularies meet - and
        without it the interface sat on "working" at 0% for the whole run, because the old
        path read the classic engine's own counters and the new one has none.
        """
        arm = str(event[0]) if event else ""
        state = str(event[1]) if len(event) > 1 else ""
        if arm:
            progress.current = arm
        if state == "start":
            progress.observe(arm, "running")
        elif arm:
            progress.observe(arm, "ok")
            progress.advance()

    if inspect.iscoroutinefunction(fn):
        dossier = _call_with_progress(fn, seed, on_tick, budget)
        return await dossier
    # A synchronous pipeline would block the view, so it runs off the loop.
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: _call_with_progress(fn, seed, on_tick, budget))


def resolve(seed: str, progress: Progress, *, sample: bool = False,
            budget: float = 120.0, engine: str = "v2"):
    """The coroutine the interface should await for this run."""
    if sample:
        return run_sample(seed, progress, thin=("long" if sample == "long" else bool(sample == "thin")))
    try:
        from ..core.run import investigate  # noqa: F401
        have_v2 = True
    except Exception:
        have_v2 = False
    if engine != "classic" and have_v2:
        return run_pipeline(seed, progress, budget=budget, engine="v2")
    try:
        from .. import pipeline  # noqa: F401
    except Exception:
        pipeline = None
    if pipeline is not None and getattr(pipeline, "run_email", None) is not None:
        return run_pipeline(seed, progress, budget=budget, engine="classic")
    return run_engine(seed, progress, budget=budget)
