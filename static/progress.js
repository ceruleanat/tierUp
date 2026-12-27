// static/progress.js
// What this browser remembers about each procedure. Nothing here is ever sent anywhere but back to the run.
const KEY = 'dry-run';
export const ROUNDS = { spot: 'Spot it', fix: 'Fix it' };
export const NOT_STARTED = 'Not started';

const plain = (value) => (value && typeof value === 'object' && !Array.isArray(value) ? value : {});

function read() {
    try {
        return plain(JSON.parse(localStorage.getItem(KEY)));
    } catch {
        return {};
    }
}

function write(kept) {
    try {
        localStorage.setItem(KEY, JSON.stringify(kept));
    } catch {
        // A browser that refuses to store still plays; it only can't continue later.
    }
}

/** One procedure's progress: its runs, marks and slips, the last whole job, what was finished, and if its lesson was seen. */
export function progress(sop) {
    const { runs, marks, slips, whole, cleanWhole, learned, taught } = plain(read()[sop]);
    return {
        runs: plain(runs), marks: plain(marks), slips: plain(slips), whole: whole?.total ? whole : null,
        cleanWhole: Boolean(cleanWhole), learned: Boolean(learned), taught: Boolean(taught),
    };
}

function keep(sop, changes) {
    write({ ...read(), [sop]: { ...progress(sop), ...changes } });
}

/** The lesson was played through or skipped. */
export function keepTaught(sop) {
    keep(sop, { taught: true });
}

/** Whether this browser has been through no procedure's lesson yet. */
export const isNewcomer = () => !Object.values(read()).some((kept) => plain(kept).taught);

/** The run saved for this starting point: {version, moves, step, done}, or null. */
export function savedRun(sop, start) {
    const saved = progress(sop).runs[start];
    return saved && Array.isArray(saved.moves) ? saved : null;
}

export function saveRun(sop, start, saved) {
    keep(sop, { runs: { ...progress(sop).runs, [start]: saved } });
}

export function dropRun(sop, start) {
    const { [start]: dropped, ...runs } = progress(sop).runs;
    if (dropped) keep(sop, { runs });
}

export function clear(sop) {
    const { [sop]: cleared, ...others } = read();
    if (cleared) write(others);
}

/** Takes in what one move just did: new slips, a round's mark, or a finished job. */
export function record(sop, before, view) {
    const { marks, slips, ...rest } = progress(sop);
    let at = Math.max(0, ...Object.values(slips).map((slip) => slip?.at ?? 0));
    for (const { edge, did } of view.slips.slice(before.slips.length)) {
        at += 1;
        slips[edge] = { did, at };
    }
    if (view.round) {
        const { edge } = view.round;
        marks[edge] = { ...marks[edge] };
        if (view.slips.length || view.hints) marks[edge][view.mode] = false;
        else if (view.done) marks[edge][view.mode] = true;
    }
    if (view.done && view.mode === 'guided') rest.learned = true;
    if (view.done && view.mode === 'whole') {
        const { total, right, clean } = view.end;
        rest.whole = { total, right, slips: view.slips.length, fixed: view.slips.filter((slip) => slip.fixed).length, hints: view.hints };
        rest.cleanWhole ||= clean;
    }
    keep(sop, { marks, slips, ...rest });
}

export const isMastered = (kept, edge) => Object.keys(ROUNDS).every((kind) => kept.marks[edge]?.[kind] === true);

/** The round of a rough edge still without its mark, as a run's start, or null. */
export function openRound(kept, edge) {
    const kind = Object.keys(ROUNDS).find((each) => kept.marks[edge]?.[each] !== true);
    return kind ? `${kind}:${edge}` : null;
}

/** What to practice: the last thing slipped on, then anything tried, then anything not, then the whole job, else null. */
export function practiceNext(sop, kept = progress(sop.id)) {
    const rank = ({ id }) => (kept.slips[id] ? kept.slips[id].at : kept.marks[id] ? 0 : -1);
    const [edge] = sop.edges.filter(({ id }) => !isMastered(kept, id)).sort((one, other) => rank(other) - rank(one));
    if (edge) return { start: openRound(kept, edge.id), edge };
    return kept.cleanWhole ? null : { start: 'whole', edge: null };
}

/** A share of a job as a ring shows it: anything begun starts at a tenth, since a thinner slice can't be seen. */
const inRing = (share) => 0.1 + 0.9 * share;

/** Where the guided run stands: if one is under way, its step, how full its ring is, if the procedure changed, if it was ever finished. */
export function guidedRun(sop) {
    const saved = savedRun(sop.id, 'guided');
    const changed = Boolean(saved) && saved.version !== sop.version;
    const going = Boolean(saved) && !changed && !saved.done;
    const { learned } = progress(sop.id);
    // The lesson before the first step counts as a step of its own.
    const share = learned ? 1 : going ? saved.step / (sop.steps + 1) : 0;
    return { going, step: going ? saved.step : 1, share, filled: share && inRing(share), changed, learned };
}

/** How far along the learner is: half of it the guided run, half the two rounds for each skill and one clean whole job. */
export function standing(sop) {
    const kept = progress(sop.id);
    const { share } = guidedRun(sop);
    const left = sop.edges.filter(({ id }) => !isMastered(kept, id)).length;
    if (!practiceNext(sop, kept)) return { status: 'Mastered', percent: 100, left };
    const kinds = Object.keys(ROUNDS);
    const rounds = sop.edges.flatMap(({ id }) => kinds.filter((kind) => kept.marks[id]?.[kind] === true)).length;
    const practiced = (rounds + (kept.cleanWhole ? 1 : 0)) / (sop.edges.length * kinds.length + 1);
    const tried = share || practiced || kept.whole || Object.keys(kept.marks).length > 0;
    if (!tried) return { status: NOT_STARTED, percent: 0, left };
    return { status: 'In progress', percent: Math.min(99, Math.ceil(inRing((share + practiced) / 2) * 100)), left };
}
