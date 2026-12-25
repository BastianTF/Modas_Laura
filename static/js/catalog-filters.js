(() => {
    const sortSelect = document.querySelector('[data-catalog-sort]');
    if (sortSelect instanceof HTMLSelectElement) {
        sortSelect.addEventListener('change', () => sortSelect.form?.requestSubmit());
    }

    const productFilters = document.querySelector('.product-filters');
    const mobileFilters = window.matchMedia('(max-width: 800px)');

    const syncFiltersDisclosure = () => {
        if (!(productFilters instanceof HTMLDetailsElement)) {
            return;
        }

        if (mobileFilters.matches) {
            if (productFilters.dataset.filtersActive !== 'true') {
                productFilters.open = false;
            }
            return;
        }

        // En escritorio el panel lateral debe permanecer siempre visible.
        productFilters.open = true;
    };

    syncFiltersDisclosure();
    if (typeof mobileFilters.addEventListener === 'function') {
        mobileFilters.addEventListener('change', syncFiltersDisclosure);
    }

    const minimum = document.querySelector('[data-price-min]');
    const maximum = document.querySelector('[data-price-max]');

    if (!(minimum instanceof HTMLInputElement) || !(maximum instanceof HTMLInputElement)) {
        return;
    }

    const minimumOutput = document.querySelector('[data-price-output="min"]');
    const maximumOutput = document.querySelector('[data-price-output="max"]');
    const formatPrice = (value) => new Intl.NumberFormat('es-CL', {
        style: 'currency',
        currency: 'CLP',
        maximumFractionDigits: 0,
    }).format(Number(value));

    function updatePrice(changedInput) {
        if (Number(minimum.value) > Number(maximum.value)) {
            if (changedInput === minimum) {
                maximum.value = minimum.value;
            } else {
                minimum.value = maximum.value;
            }
        }

        if (minimumOutput instanceof HTMLOutputElement) {
            minimumOutput.textContent = formatPrice(minimum.value);
        }
        if (maximumOutput instanceof HTMLOutputElement) {
            maximumOutput.textContent = formatPrice(maximum.value);
        }
    }

    minimum.addEventListener('input', () => updatePrice(minimum));
    maximum.addEventListener('input', () => updatePrice(maximum));
})();
