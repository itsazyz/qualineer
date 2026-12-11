// Shared by the server layout (inline script) and the client theme toggle. Not a client module on purpose:
// a string exported from a "use client" file would reach server components as a reference, not as text.
export type ThemePref = "system" | "light" | "dark";
export const THEME_KEY = "q-theme";

/**
 * Runs before first paint (inlined in the layout): applies the saved theme and enables scroll motion.
 * With "reduce motion" on, motion is toned down rather than removed (see globals.css): fades without movement, and the
 * scroll-linked progress bar still follows the visitor's own scrolling.
 */
export const THEME_SCRIPT = `(function(){var d=document.documentElement;try{var p=localStorage.getItem('${THEME_KEY}')||'system';if(p!=='light'&&p!=='dark')p='system';var r=p==='system'?(window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):p;d.setAttribute('data-theme',r);d.setAttribute('data-theme-pref',p);d.style.colorScheme=r;}catch(e){}try{d.classList.add('q-motion');setTimeout(function(){if(!d.getAttribute('data-motion-ready'))d.classList.remove('q-motion');},3000);}catch(e){}})();`;
