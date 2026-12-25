(() => {
    const selection = document.querySelector('[data-product-selection]');

    if (!(selection instanceof HTMLElement)) {
        return;
    }

    const contactLink = document.querySelector('[data-product-contact]');
    const optionButtons = Array.from(selection.querySelectorAll('[data-variant-choice]'));
    const gallery = document.querySelector('[data-product-gallery]');
    const status = selection.querySelector('[data-variant-status]');

    let contactData = null;

    if (contactLink instanceof HTMLAnchorElement) {
        const initialUrl = new URL(contactLink.href);
        const initialLines = (initialUrl.searchParams.get('text') || '').split('\n');

        contactData = {
            link: contactLink,
            initialUrl,
            publishedSizes: initialLines.find((line) => line.startsWith('• *Tallas publicadas:*')),
            publishedColors: initialLines.find((line) => line.startsWith('• *Colores:*')),
            question: initialLines.find((line) => line.startsWith('¿Tienen'))
                || '¿Tienen disponibilidad y valor en tienda?',
            fixedLines: initialLines.filter((line) => (
                !line.startsWith('• *Tallas publicadas:*')
                && !line.startsWith('• *Colores:*')
                && !line.startsWith('¿Tienen')
            )),
        };
    }

    const selectedValue = (group) => optionButtons.find((button) => (
        button instanceof HTMLButtonElement
        && button.dataset.variantGroup === group
        && button.getAttribute('aria-pressed') === 'true'
    ))?.dataset.variantValue || '';

    function updateSelection() {
        const selectedSize = selectedValue('talla');
        const selectedColor = selectedValue('color');
        const modelButtons = gallery instanceof HTMLElement
            ? Array.from(gallery.querySelectorAll('[data-gallery-select]'))
            : [];
        const selectedModelButton = modelButtons.length > 1
            ? modelButtons.find((button) => button.getAttribute('aria-pressed') === 'true')
            : null;
        const selectedModel = selectedModelButton?.dataset.label || '';

        if (contactData) {
            const variantLines = [
                selectedSize
                    ? `• *Talla elegida:* ${selectedSize}`
                    : contactData.publishedSizes,
                selectedColor
                    ? `• *Color elegido:* ${selectedColor}`
                    : contactData.publishedColors,
                selectedModel ? `• *Modelo elegido:* ${selectedModel}` : '',
            ].filter(Boolean);

            const updatedUrl = new URL(contactData.initialUrl);
            updatedUrl.searchParams.set(
                'text',
                [...contactData.fixedLines, ...variantLines, contactData.question].join('\n'),
            );
            contactData.link.href = updatedUrl.toString();
        }

        if (status instanceof HTMLElement) {
            const choices = [
                selectedSize && `Talla ${selectedSize}`,
                selectedColor && `Color ${selectedColor}`,
                selectedModel,
            ].filter(Boolean);

            status.textContent = choices.length
                ? `Opciones seleccionadas: ${choices.join(' · ')}.`
                : '';
        }
    }

    optionButtons.forEach((button) => {
        if (!(button instanceof HTMLButtonElement)) {
            return;
        }

        button.addEventListener('click', () => {
            const group = button.dataset.variantGroup;
            if (!group) {
                return;
            }

            const wasSelected = button.getAttribute('aria-pressed') === 'true';
            optionButtons.forEach((option) => {
                if (option instanceof HTMLButtonElement && option.dataset.variantGroup === group) {
                    option.setAttribute('aria-pressed', String(option === button && !wasSelected));
                }
            });
            updateSelection();
        });
    });

    if (gallery instanceof HTMLElement) {
        gallery.addEventListener('click', (event) => {
            const target = event.target;
            if (target instanceof Element && target.closest('[data-gallery-select]')) {
                updateSelection();
            }
        });
    }

    updateSelection();
})();
