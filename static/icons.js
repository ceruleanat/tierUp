// static/icons.js
// One set of line icons on a 24px grid, by procedure id; a procedure not named here gets the checklist.
const LAPTOP = '<rect x="4" y="4.5" width="16" height="11.5" rx="1.5"/><path d="M2 19.5h20"/>';
const CHECKLIST = '<rect x="5" y="4.5" width="14" height="16.5" rx="2"/><path d="M9.5 3h5v3h-5zM8.5 11l1 1 1.7-2M8.5 16l1 1 1.7-2M13.5 11.5h2.5M13.5 16.5h2.5"/>';
const ICONS = {
    'blocked-ai': '<path d="M10.5 4l1.9 5.1 5.1 1.9-5.1 1.9-1.9 5.1-1.9-5.1L3.500 11l5.1-1.9zM18.500 3v4M16.500 5h4M18.500 16v5M16 18.500h5"/>',
    'canvas-lti': '<rect x="3.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="7" rx="1.5"/><rect x="3.5" y="13.5" width="7" height="7" rx="1.5"/><path d="M17 13.5v7M13.5 17h7"/>',
    'cart-chromebooks': `${LAPTOP}<circle cx="12" cy="10.250" r="3.250"/><circle cx="12" cy="10.250" r="1"/>`,
    'one-class-site': '<rect x="3" y="4" width="18" height="16.5" rx="2"/><path d="M3 8.500h18M6 6.250h.01M8.500 6.250h.01M10 13.500v-1a2 2 0 0 1 4 0v1"/><rect x="8.750" y="13.500" width="6.500" height="4.250" rx=".8"/>',
    'returned-laptop': `${LAPTOP}<path d="M11 7.250L8.750 9.500 11 11.750M8.750 9.500h4.750a1.750 1.750 0 0 1 0 3.500"/>`,
    'zoom-canvas': '<rect x="2.500" y="6" width="12.500" height="12" rx="2"/><path d="M15 10.750l6.500-3.750v10L15 13.250"/>',
};

// The places and things a lesson names on its doors.
const ART = {
    laptop: LAPTOP,
    scanner: '<path d="M3.500 8.500v-3a2 2 0 0 1 2-2h3M15.500 3.500h3a2 2 0 0 1 2 2v3M20.500 15.500v3a2 2 0 0 1-2 2h-3M8.500 20.500h-3a2 2 0 0 1-2-2v-3M7.500 8v8M10.500 8v8M13.500 8v8M16.500 8v8"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.600 5.600l2.200 2.200M16.200 16.200l2.200 2.200M18.400 5.600l-2.200 2.200M7.800 16.200l-2.200 2.200"/>',
    terminal: '<rect x="3" y="4.500" width="18" height="15" rx="2"/><path d="M7 9.500l3 2.500-3 2.500M12.500 15h4.500"/>',
    sheet: '<rect x="4" y="3.500" width="16" height="17" rx="2"/><path d="M4 9h16M4 14.500h16M10 9v11.500"/>',
    video: ICONS['zoom-canvas'],
    apps: ICONS['canvas-lti'],
    site: ICONS['one-class-site'],
    key: '<circle cx="8" cy="15.500" r="4.500"/><path d="M11.200 12.300L20 3.500M16 7.500l3 3M13.500 10l2 2"/>',
    course: '<path d="M12 6.500c-2-1.700-4.800-2.200-8-2v14c3.200-.2 6 .3 8 2 2-1.700 4.800-2.200 8-2v-14c-3.200-.2-6 .3-8 2zM12 6.500v14"/>',
    people: '<circle cx="9" cy="8" r="3.500"/><path d="M2.500 20c0-4 3-6 6.500-6s6.500 2 6.500 6M16 5a3.500 3.500 0 0 1 0 6.500M18 14.500c2.200.8 3.500 2.700 3.500 5.500"/>',
    spark: '<path d="M12 3l1.900 5.600 5.600 1.900-5.600 1.900L12 18l-1.900-5.600L4.500 10.500l5.600-1.900zM19 16v5M16.500 18.500h5"/>',
};

const draw = (shape, size) => `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${shape}</svg>`;
export const iconOf = (id) => draw(ICONS[id] ?? CHECKLIST, 24);
export const artOf = (name) => draw(ART[name] ?? CHECKLIST, 44);
