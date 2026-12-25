(() => {
    const header = document.querySelector('[data-site-header]');
    const detailsMenus = Array.from(document.querySelectorAll('details.mobile-menu, details.filter-menu, details.category-menu'));

    if (header instanceof HTMLElement) {
        const updateHeader = () => {
            header.classList.toggle('is-scrolled', window.scrollY > 18);
        };

        updateHeader();
        window.addEventListener('scroll', updateHeader, { passive: true });
    }

    const closeMenu = (menu) => {
        if (menu instanceof HTMLDetailsElement) {
            menu.open = false;
        }
    };

    detailsMenus.forEach((menu) => {
        menu.addEventListener('click', (event) => {
            const target = event.target;
            if (target instanceof Element && target.closest('a')) {
                closeMenu(menu);
            }
        });
    });

    document.addEventListener('click', (event) => {
        const target = event.target;
        if (!(target instanceof Node)) {
            return;
        }
        detailsMenus.forEach((menu) => {
            if (menu.open && !menu.contains(target)) {
                closeMenu(menu);
            }
        });
    });

    document.addEventListener('keydown', (event) => {
        if (event.key !== 'Escape') {
            return;
        }
        detailsMenus.forEach((menu) => {
            if (menu.open) {
                closeMenu(menu);
            }
        });
    });
})();
