// Site-wide behaviour: dark-mode toggle, mobile menu, navbar elevation and tabs.
// Loaded with `defer` from base.html.
// (The initial dark-mode class is set by a tiny inline script in <head> so
// the page never flashes the wrong theme.)
(function () {
    const root = document.documentElement;

    // Dark mode toggle
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        const sync = () => themeToggle.setAttribute('aria-pressed', root.classList.contains('dark-mode'));
        sync();
        themeToggle.addEventListener('click', () => {
            root.classList.toggle('dark-mode');
            try { localStorage.setItem('darkMode', root.classList.contains('dark-mode')); } catch (e) { /* storage blocked */ }
            sync();
        });
    }

    // Mobile menu
    const menuButton = document.getElementById('mobile-menu');
    const navMenu = document.getElementById('nav-menu');
    const setMenu = (open) => {
        menuButton.classList.toggle('is-active', open);
        navMenu.classList.toggle('active', open);
        menuButton.setAttribute('aria-expanded', open);
    };
    if (menuButton && navMenu) {
        menuButton.addEventListener('click', () => setMenu(!navMenu.classList.contains('active')));
        document.querySelectorAll('.nav-link').forEach(link => link.addEventListener('click', () => setMenu(false)));
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && navMenu.classList.contains('active')) {
                setMenu(false);
                menuButton.focus();
            }
        });
    }

    // Sticky navbar elevation on scroll
    const navbar = document.getElementById('navbar');
    if (navbar) {
        const setNavElevation = () => navbar.classList.toggle('is-scrolled', window.scrollY > 8);
        setNavElevation();
        window.addEventListener('scroll', setNavElevation, { passive: true });
    }

    // Tabs: [data-tabs] holds a role="tablist" of buttons, each controlling a
    // role="tabpanel". The open tab follows the URL hash (#patents), so a tab
    // can be linked to directly. Arrow keys, Home and End move between tabs.
    document.querySelectorAll('[data-tabs]').forEach((tabs) => {
        const buttons = Array.from(tabs.querySelectorAll('[role="tab"]'));
        const panels = buttons.map(b => document.getElementById(b.getAttribute('aria-controls')));
        if (!buttons.length || panels.includes(null)) return;

        const select = (index, { focus = false, updateHash = false } = {}) => {
            buttons.forEach((button, i) => {
                const on = i === index;
                button.setAttribute('aria-selected', on);
                button.tabIndex = on ? 0 : -1;
                panels[i].hidden = !on;
            });
            if (focus) buttons[index].focus();
            if (updateHash) history.replaceState(null, '', '#' + panels[index].id);
        };
        const indexFromHash = () => panels.findIndex(p => '#' + p.id === window.location.hash);

        select(Math.max(indexFromHash(), 0));
        tabs.classList.add('is-ready');

        buttons.forEach((button, i) => {
            button.addEventListener('click', () => select(i, { updateHash: true }));
            button.addEventListener('keydown', (e) => {
                const last = buttons.length - 1;
                const next = { ArrowRight: i === last ? 0 : i + 1, ArrowLeft: i === 0 ? last : i - 1, Home: 0, End: last }[e.key];
                if (next === undefined) return;
                e.preventDefault();
                select(next, { focus: true, updateHash: true });
            });
        });
        window.addEventListener('hashchange', () => {
            const i = indexFromHash();
            if (i >= 0) select(i);
        });
    });
})();
