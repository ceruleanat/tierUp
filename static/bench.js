// static/bench.js
/** What is in place on a bench now, the things its drawing hides at the moment included. */
export const standing = (panel) => new Set(panel.querySelector('[data-placed]')?.dataset.placed.split(' '));

/** Moves only what was not in place before, once: leaving the bench and coming back never plays it again. */
export function moveArrivals(panel, before) {
    for (const each of panel.querySelectorAll('[data-arrive]')) {
        if (before.has(each.dataset.arrive)) continue;
        each.classList.add('arriving');
        for (const over of ['animationend', 'animationcancel']) each.addEventListener(over, () => each.classList.remove('arriving'));
    }
}

/** The thing in the learner's hand, for the job tag: a copy of the bench's own words and button. */
export function drawHand(benches) {
    const hand = benches.querySelector('.bench-hand')?.cloneNode(true);
    if (hand) hand.className = 'hand';
    return hand ?? null;
}
