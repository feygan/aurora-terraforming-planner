const iconPaths = {
  sliders: '<path d="M4 6h5m4 0h7M4 12h8m4 0h4M4 18h2m4 0h10"/><circle cx="11" cy="6" r="2"/><circle cx="14" cy="12" r="2"/><circle cx="8" cy="18" r="2"/>',
  planet: '<circle cx="12" cy="12" r="6.5"/><path d="M6.3 9C3 10.6 1.2 12.6 2 14.1c1 2 6.1 1.6 11.5-.9s8.9-6.1 7.9-8.1c-.6-1.1-2.4-1.4-4.8-1"/>',
  terraforming: '<path d="M4 16h16M6 12c3-2.5 9-2.5 12 0M9 8c1.7-1.2 4.3-1.2 6 0M12 3v2"/><path d="M6 20a9 9 0 0 1-3-7m15 7a9 9 0 0 0 3-7"/>',
};

const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export function escapeText(value) {
  return String(value ?? '').replace(/[&<>"']/g, symbol => entities[symbol]);
}

export function icon(name, size = 20) {
  return `<svg aria-hidden="true" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.55" stroke-linecap="round" stroke-linejoin="round">${iconPaths[name] || ''}</svg>`;
}
