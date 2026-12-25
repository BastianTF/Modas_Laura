(() => {
    const canvas = document.querySelector('[data-flow-field]');
    const hero = document.querySelector('.hero');
    const header = document.querySelector('.site-header');

    if (
        !(canvas instanceof HTMLCanvasElement)
        || !(hero instanceof HTMLElement)
        || !(header instanceof HTMLElement)
    ) {
        return;
    }

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        return;
    }

    const context = canvas.getContext('2d');
    if (!context) {
        return;
    }

    let width = 0;
    let height = 0;
    let particles = [];
    let animationFrameId;
    let mouse = { x: -1000, y: -1000 };
    const maxDevicePixelRatio = 1.75;

    class Particle {
        constructor() {
            this.reset();
        }

        reset() {
            this.x = Math.random() * width;
            this.y = Math.random() * height;
            this.previousX = this.x;
            this.previousY = this.y;
            this.vx = 0;
            this.vy = 0;
            this.age = 0;
            this.life = Math.random() * 180 + 120;
        }

        update() {
            const angle = (Math.cos(this.x * 0.005) + Math.sin(this.y * 0.005)) * Math.PI;
            this.vx += Math.cos(angle) * 0.12;
            this.vy += Math.sin(angle) * 0.12;

            const dx = mouse.x - this.x;
            const dy = mouse.y - this.y;
            const distance = Math.hypot(dx, dy);
            const interactionRadius = 130;

            if (distance > 0 && distance < interactionRadius) {
                const force = (interactionRadius - distance) / interactionRadius;
                this.vx -= (dx / distance) * force * 0.16;
                this.vy -= (dy / distance) * force * 0.16;
            }

            this.previousX = this.x;
            this.previousY = this.y;
            this.x += this.vx;
            this.y += this.vy;
            this.vx *= 0.96;
            this.vy *= 0.96;

            this.age += 1;
            if (this.age > this.life) {
                this.reset();
                return;
            }

            if (this.x < 0 || this.x > width || this.y < 0 || this.y > height) {
                this.x = (this.x + width) % width;
                this.y = (this.y + height) % height;
                this.previousX = this.x;
                this.previousY = this.y;
            }
        }

        draw() {
            const fade = 1 - Math.abs(this.age / this.life - 0.5) * 2;
            context.globalAlpha = fade * 0.48;
            context.strokeStyle = '#f5c77d';
            context.lineWidth = 0.8;
            context.beginPath();
            context.moveTo(this.previousX, this.previousY);
            context.lineTo(this.x, this.y);
            context.stroke();
            context.globalAlpha = fade * 0.72;
            context.fillStyle = '#d79443';
            context.fillRect(this.x - 0.7, this.y - 0.7, 1.4, 1.4);
        }
    }

    const resizeCanvas = () => {
        const bounds = hero.getBoundingClientRect();
        width = document.documentElement.clientWidth;
        height = bounds.bottom + window.scrollY;

        if (!width || !height) {
            return;
        }

        canvas.style.height = `${height}px`;
        const pixelRatio = Math.min(window.devicePixelRatio || 1, maxDevicePixelRatio);
        canvas.width = Math.round(width * pixelRatio);
        canvas.height = Math.round(height * pixelRatio);
        context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);

        const particleCount = Math.min(Math.max(Math.round((width * height) / 3300), 70), 240);
        particles = Array.from({ length: particleCount }, () => new Particle());
    };

    const animate = () => {
        context.globalCompositeOperation = 'destination-out';
        context.fillStyle = 'rgba(0, 0, 0, 0.12)';
        context.fillRect(0, 0, width, height);
        context.globalCompositeOperation = 'source-over';

        for (const particle of particles) {
            particle.update();
            particle.draw();
        }

        context.globalAlpha = 1;
        animationFrameId = window.requestAnimationFrame(animate);
    };

    const handlePointerMove = (event) => {
        const bounds = canvas.getBoundingClientRect();
        mouse = {
            x: event.clientX - bounds.left,
            y: event.clientY - bounds.top,
        };
    };

    const resetPointer = () => {
        mouse = { x: -1000, y: -1000 };
    };

    resizeCanvas();
    animate();
    window.addEventListener('resize', resizeCanvas);
    document.addEventListener('pointermove', handlePointerMove);
    document.documentElement.addEventListener('pointerleave', resetPointer);
    const resizeObserver = new ResizeObserver(resizeCanvas);
    resizeObserver.observe(header);
    resizeObserver.observe(hero);

    window.addEventListener('pagehide', () => {
        window.cancelAnimationFrame(animationFrameId);
        window.removeEventListener('resize', resizeCanvas);
        document.removeEventListener('pointermove', handlePointerMove);
        document.documentElement.removeEventListener('pointerleave', resetPointer);
        resizeObserver.disconnect();
    }, { once: true });
})();
