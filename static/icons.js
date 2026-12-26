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

export const iconOf = (id) => `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${ICONS[id] ?? CHECKLIST}</svg>`;
