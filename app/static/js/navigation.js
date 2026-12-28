(() => {
    const menu = document.querySelector('#sw-menu');
    const sidebar = document.querySelector('#sw-sidebar');
    const toggle = document.querySelector('#sw-toggle');
    const compact = matchMedia('(max-width: 900px)');
    const body = document.body;
    const expanded = value => toggle.setAttribute('aria-expanded', String(value));
    function layout() {
        if (menu.open) menu.close();
        body.classList.remove('sw-hidden');
        if (compact.matches) menu.append(sidebar);
        else menu.after(sidebar);
        expanded(!compact.matches);
    }
    compact.addEventListener('change', layout);
    layout();
    body.classList.add('sw-ready');
    toggle.addEventListener('click', () => {
        if (compact.matches) {
            menu.showModal();
            expanded(true);
        } else expanded(!body.classList.toggle('sw-hidden'));
    });
    menu.addEventListener('close', () => expanded(!compact.matches));
    sidebar.addEventListener('click', e => {
        if (menu.open && e.target.closest('a')) menu.close();
    });
    for (const dialog of document.querySelectorAll('#sw-menu,#sw-detail')) {
        dialog.querySelector('.sw-close').onclick = () => dialog.close();
        dialog.addEventListener('click', e => {
            const box = dialog.getBoundingClientRect();
            if (e.target === dialog && (e.clientX < box.left || e.clientX > box.right)) dialog.close();
        });
    }
    const detail = document.querySelector('#sw-detail');
    if (!detail) return;
    for (const card of document.querySelectorAll('.topic-item')) {
        card.addEventListener('click', e => {
            if (e.target.closest('a,form') || window.getSelection().toString()) return;
            const title = card.querySelector('.sw-topic');
            if (!title) return;
            title.focus({preventScroll:true});
            detail.querySelector('h2').textContent = title.textContent.trim().replace(/›$/, '').trim();
            const fields = card.querySelectorAll('.topic-course,.topic-details,.topic-badge,.topic-progress-info,.topic-progress-track,.topic-information,.sw-library');
            detail.querySelector('#sw-details').replaceChildren(...Array.from(fields, el => el.cloneNode(true)));
            detail.showModal();
            detail.scrollTop = 0;
        });
    }
})();
