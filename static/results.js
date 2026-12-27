// static/results.js
// One procedure opened on the list: its guide, each skill's rounds, the whole job, and how each one went.
import { begin, wentText } from './challenge.js';
import { byId, counted, el, say } from './page.js';
import { clear, guidedRun, isMastered, NOT_STARTED, practiceNext, progress, ROUNDS, savedRun } from './progress.js';
import { CHANGED } from './run.js';

const press = (text, onclick, props = {}) => el('button', { type: 'button', onclick, ...props }, text);

/** A ring filled as a pie from 0 to 1, and a green tick once it is full. */
export function drawRing(filled, label) {
    const angle = filled * 2 * Math.PI;
    const [x, y] = [10 + 7 * Math.sin(angle), 10 - 7 * Math.cos(angle)].map((each) => each.toFixed(2));
    const pie = filled > 0 ? `<path d="M10 10V3A7 7 0 ${filled > 0.5 ? 1 : 0} 1 ${x} ${y}Z"/>` : '';
    const ring = el('span', { class: filled >= 1 ? 'ring full' : 'ring', role: 'img', 'aria-label': label, title: label });
    ring.innerHTML = `<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="9"/>${filled >= 1 ? '<path d="M6 10.300l2.800 2.800L14 7.600"/>' : pie}</svg>`;
    return ring;
}

const isMarked = (kept, edge, round) => kept.marks[edge]?.[round] === true;

function standing(kept, edge) {
    if (isMastered(kept, edge)) return ['Mastered', 1];
    if (Object.keys(ROUNDS).some((round) => isMarked(kept, edge, round))) return ['Half done', 0.5];
    return [kept.marks[edge] || kept.slips[edge] ? 'Not mastered' : 'Not tried', 0];
}

/** The one start to point at: the guide until it is finished or skipped, then what to practice, else null. */
function nextStart(sop, kept) {
    const skipped = kept.whole || Object.keys({ ...kept.marks, ...kept.slips }).length > 0;
    if (!kept.learned && (guidedRun(sop).step > 1 || !skipped)) return 'guided';
    return practiceNext(sop, kept)?.start ?? null;
}

function drawPart(id, ring, name, note, ...buttons) {
    return el('li', { class: 'part' }, ring, el('div', {}, el('h3', { id: `part-${id}` }, name), note && el('p', { class: 'soft' }, note)),
        el('div', { class: 'actions' }, ...buttons));
}

function drawGuide(sop, kept, next) {
    const { step, changed } = guidedRun(sop);
    const going = step > 1;
    const about = { 'aria-describedby': 'part-guided' };
    const filled = kept.learned ? 1 : (step - 1) / sop.steps;
    return drawPart('guided', drawRing(filled, kept.learned ? 'Finished' : going ? `At step ${step} of ${sop.steps}` : NOT_STARTED),
        'Guided mode', changed ? CHANGED : null,
        going ? press('Start over', () => begin(sop, 'guided', true), { class: 'link', ...about }) : null,
        press(going ? `Continue at step ${step}` : kept.learned ? 'Learn it again' : 'Start', () => begin(sop, 'guided'),
            { id: `learn-${sop.id}`, class: next === 'guided' ? 'main' : null, ...about }));
}

function drawSkill(sop, kept, next, { id, name }) {
    const [stands, filled] = standing(kept, id);
    const { [id]: slip } = kept.slips;
    return drawPart(id, drawRing(filled, stands), name, slip ? `Last slip: ${slip.did}.` : null,
        ...Object.entries(ROUNDS).map(([round, label]) => {
            const marked = isMarked(kept, id, round);
            const start = `${round}:${id}`;
            return press(marked ? `✓ ${label}` : label, () => begin(sop, start),
                { id: `${round}-${id}`, class: marked ? 'marked' : next === start ? 'main' : null, 'aria-describedby': `part-${id}` });
        }));
}

function drawWhole(sop, kept, next) {
    const saved = savedRun(sop.id, 'whole');
    const going = saved && !saved.done && saved.version === sop.version;
    const about = { 'aria-describedby': 'part-whole' };
    const note = kept.whole ? `${kept.whole.right} of ${kept.whole.total} steps right first time. ${wentText(kept.whole)}` : null;
    return drawPart('whole', drawRing(kept.cleanWhole ? 1 : 0, kept.cleanWhole ? 'Done cleanly' : kept.whole ? 'Not clean yet' : 'Not tried'),
        'Whole job, no guide', note,
        going ? press('Start over', () => begin(sop, 'whole', true), { class: 'link', ...about }) : null,
        press(going ? 'Continue' : kept.whole ? 'Do it again' : 'Try it', () => begin(sop, 'whole', !going),
            { id: 'whole', class: next === 'whole' ? 'main' : null, ...about }));
}

function drawClear(sop, redraw, asking) {
    const turn = (next) => {
        byId('clear').replaceWith(drawClear(sop, redraw, next));
        byId('clear').querySelector(next ? '[data-keep]' : 'button').focus();
    };
    if (!asking) return el('div', { id: 'clear', class: 'clear' }, press('Clear these results', () => turn(true), { class: 'link' }));
    const wipe = () => {
        clear(sop.id);
        redraw();
        byId(`pick-${sop.id}`).focus();
        say('Cleared.');
    };
    return el('div', { id: 'clear', class: 'clear', role: 'group', 'aria-labelledby': 'clear-words' },
        el('p', { id: 'clear-words' }, `Clear every mark and run for ${sop.title}? You can’t undo this.`),
        press('✕ Clear', wipe, { class: 'danger' }), press('Keep them', () => turn(false), { 'data-keep': true, 'aria-describedby': 'clear-words' }));
}

export function drawCourse(sop, redraw) {
    const kept = progress(sop.id);
    const next = nextStart(sop, kept);
    const any = kept.learned || kept.whole || [kept.runs, kept.marks, kept.slips].some((each) => Object.keys(each).length);
    return el('section', { id: 'course', class: 'course', 'aria-label': sop.title },
        el('div', { class: 'top' }, el('h2', {}, sop.title), el('p', { class: 'soft' }, `${counted(sop.steps, 'step')} at ${sop.place}`)),
        practiceNext(sop, kept) ? null : el('p', { class: 'can' }, 'You can do this job. Come back any time to stay sharp.'),
        el('ul', {}, drawGuide(sop, kept, next), ...sop.edges.map((edge) => drawSkill(sop, kept, next, edge)), drawWhole(sop, kept, next)),
        any ? drawClear(sop, redraw, false) : null);
}
