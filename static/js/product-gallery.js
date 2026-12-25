(() => {
    const gallery = document.querySelector('[data-product-gallery]');
    const dialog = document.querySelector('[data-gallery-dialog]');

    if (!(gallery instanceof HTMLElement) || !(dialog instanceof HTMLDialogElement)) {
        return;
    }

    const openButton = gallery.querySelector('[data-gallery-open]');
    const mainImage = gallery.querySelector('[data-gallery-main]');
    const closeButton = dialog.querySelector('[data-gallery-close]');
    const lightboxImage = dialog.querySelector('[data-gallery-lightbox-image]');
    const caption = dialog.querySelector('[data-gallery-caption]');
    const previousButton = dialog.querySelector('[data-gallery-prev]');
    const nextButton = dialog.querySelector('[data-gallery-next]');
    const thumbnailButtons = Array.from(gallery.querySelectorAll('[data-gallery-select]'));

    if (
        !(openButton instanceof HTMLButtonElement)
        || !(mainImage instanceof HTMLImageElement)
        || !(closeButton instanceof HTMLButtonElement)
        || !(lightboxImage instanceof HTMLImageElement)
        || !(caption instanceof HTMLElement)
        || !(previousButton instanceof HTMLButtonElement)
        || !(nextButton instanceof HTMLButtonElement)
    ) {
        return;
    }

    const photos = thumbnailButtons.length
        ? thumbnailButtons.map((button) => ({
            src: button.dataset.src,
            alt: button.dataset.alt,
            label: button.dataset.label,
        }))
        : [{ src: mainImage.src, alt: mainImage.alt, label: 'Foto 1' }];
    let activeIndex = 0;

    function selectPhoto(index) {
        activeIndex = (index + photos.length) % photos.length;
        const photo = photos[activeIndex];

        mainImage.src = photo.src;
        mainImage.alt = photo.alt;
        openButton.setAttribute('aria-label', `Ampliar ${photo.label.toLowerCase()} de ${mainImage.alt.split(' — ')[0]}`);
        lightboxImage.classList.remove('is-visible');
        lightboxImage.src = photo.src;
        lightboxImage.alt = photo.alt;
        caption.textContent = photos.length > 1
            ? `${photo.label} de ${photos.length}`
            : photo.label;

        thumbnailButtons.forEach((button, buttonIndex) => {
            button.setAttribute('aria-pressed', String(buttonIndex === activeIndex));
        });

        previousButton.hidden = photos.length < 2;
        nextButton.hidden = photos.length < 2;
        requestAnimationFrame(() => lightboxImage.classList.add('is-visible'));
    }

    thumbnailButtons.forEach((button, index) => {
        button.addEventListener('click', () => selectPhoto(index));
    });

    openButton.addEventListener('click', () => {
        selectPhoto(activeIndex);
        document.body.classList.add('gallery-open');
        dialog.showModal();
        closeButton.focus();
    });

    closeButton.addEventListener('click', () => dialog.close());
    previousButton.addEventListener('click', () => selectPhoto(activeIndex - 1));
    nextButton.addEventListener('click', () => selectPhoto(activeIndex + 1));

    dialog.addEventListener('click', (event) => {
        if (event.target === dialog) {
            dialog.close();
        }
    });

    dialog.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            event.preventDefault();
            dialog.close();
        } else if (event.key === 'ArrowLeft' && photos.length > 1) {
            event.preventDefault();
            selectPhoto(activeIndex - 1);
        } else if (event.key === 'ArrowRight' && photos.length > 1) {
            event.preventDefault();
            selectPhoto(activeIndex + 1);
        }
    });

    dialog.addEventListener('close', () => {
        document.body.classList.remove('gallery-open');
        openButton.focus();
    });
    selectPhoto(0);
})();
