# Tier Up: SOP Runthrough

**Practice the ticket before it's real.** You press the buttons, make the usual mistakes safely, and learn how to put
them right.

Try it at [tier-up.natalie-farrell.com](https://tier-up.natalie-farrell.com).

This is a training demo with a made-up school, and real admin screens may look different. The people, companies,
devices and data are all made up too. Nothing here connects to a real account.

## What's in it

| Procedure | You practice |
|---|---|
| **Set up a returned laptop** | Wiping and handing over a laptop, on a made-up device manager and a workbench |
| **Add an app to a Canvas course** | Installing an LTI app by its client ID, and showing it to students |
| **Fix Zoom in a Canvas course** | Helping three callers: a lost class, a school sign-in, and an outsider in a meeting |
| **Find out why a blocked AI app still opens** | Finding the group that turns an app back on, in the Google Admin console |
| **Open a blocked site for one class** | Getting it approved, then opening one site without opening the rest |
| **Borrow 60 cart Chromebooks for an exam** | Moving Chromebooks in bulk with a sheet and GAM, and putting each one back |

The Canvas, Zoom and Google steps are based on public help pages, by Instructure, Zoom, MIT Sloan, Google and the GAM
team, and they link to those pages. The screens are simplified drawings, not the products themselves. Tier Up isn't
connected with Instructure, Zoom, Google, the GAM team or MIT.

## How you learn

1. **The basics** come first in every course: a few short cards from Mitis, the dog with the headset, with things to
   click and guess. Skip them if you know the job. In your first course, Mitis also says how every course works.
2. **Guided mode** shows one step at a time, with Mitis beside the screen saying what to look for. Try things: a wrong
   click gets a friendly answer, and if you slip, you see what the mistake does and how to undo it.
3. **Spot it** and **Fix it** practice each common mistake: first avoid it, then repair it after somebody else made it.
4. **Whole job** gives you the goal and no guide.

You earn marks only by doing a round without a slip or a hint. Your progress stays in your browser.

## Run it on your computer

You need Python 3.13. From this folder, in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn tierup_app:app --port 8000
```

Then open http://127.0.0.1:8000. Press Ctrl+C to stop it.

On a Mac or Linux, use `.venv/bin/python` in place of `.venv\Scripts\python`.

## Add or change a procedure

Copy the folder `sops/returned-laptop/` and change its five parts:

- `notes.md`: where the steps come from. Use made-up names only.
- `sop.json`: the steps, the mistakes and what each button does. Every step quotes a line of `notes.md`.
- `teach.json`: the basics, and what Mitis says at each step.
- `screens/`: the drawn screens.
- `look.css`: their look.

Then check it:

```powershell
.venv\Scripts\python check_sop.py sops\returned-laptop
```

It plays every step, mistake and challenge, and names anything that can't be finished.

## Run the tests

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
.venv\Scripts\python -m pytest tests
```

## How it works

- `sops/` holds one folder for each procedure: its notes, steps, lesson, screens and look.
- `trainer/engine.py` plays a procedure, `trainer/teach.py` finds what Mitis says, and `trainer/checker.py` tries every
  way through.
- `tierup_app.py` serves the page and `POST /run/<procedure>`.
- `static/shelf.js` draws the list and `static/results.js` the procedure you pick. `static/lesson.js` draws the
  basics, `static/coach.js` Mitis, `static/run.js` the run and `static/challenge.js` the rounds.

The server saves nothing. The page sends its list of moves each time, and the server replays them from the start.
