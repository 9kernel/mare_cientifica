document.documentElement.classList.add("js");

function setupMobileMenu() {
    const toggle = document.querySelector(".menu-toggle");
    const navigation = document.querySelector(".main-nav");

    if (!toggle || !navigation) return;

    const closeMenu = () => {
        navigation.classList.remove("is-open");
        toggle.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.setAttribute("aria-label", "Abrir menu");
        document.body.classList.remove("menu-open");
    };

    toggle.addEventListener("click", () => {
        const isOpen = navigation.classList.toggle("is-open");
        toggle.classList.toggle("is-open", isOpen);
        toggle.setAttribute("aria-expanded", String(isOpen));
        toggle.setAttribute("aria-label", isOpen ? "Fechar menu" : "Abrir menu");
        document.body.classList.toggle("menu-open", isOpen);
    });

    navigation.querySelectorAll("a").forEach((link) => link.addEventListener("click", closeMenu));
    window.addEventListener("resize", () => {
        if (window.innerWidth > 900) closeMenu();
    });
}

function setupRevealAnimation() {
    const items = document.querySelectorAll(".reveal");
    if (!("IntersectionObserver" in window) || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        items.forEach((item) => item.classList.add("is-visible"));
        return;
    }

    const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
        });
    }, { threshold: 0.1, rootMargin: "0px 0px -36px" });

    items.forEach((item) => observer.observe(item));
}

function updateFooterYear() {
    const year = document.getElementById("current-year");
    if (year) year.textContent = String(new Date().getFullYear());
}

function setupSectionWaves() {
    const canvases = document.querySelectorAll(".wave-divider canvas[data-wave]");
    if (!canvases.length || !("ResizeObserver" in window)) return;

    // Each profile sets the number of swells, their height and offset.
    const profiles = {
        hero: { cycles: 1.1, amplitude: .23, offset: .15 },
        about: { cycles: 1.6, amplitude: .32, offset: .55 },
        contents: { cycles: .8, amplitude: .27, offset: .34 },
        observatory: { cycles: 2.2, amplitude: .24, offset: .7 },
        conecta: { cycles: 1.3, amplitude: .3, offset: .82 },
        participate: { cycles: 2.6, amplitude: .18, offset: .08 },
        contact: { cycles: 1.8, amplitude: .2, offset: .42 },
        footer: { cycles: .65, amplitude: .34, offset: .9 },
    };
    const waves = new Map();

    const draw = ({ canvas, context, profile, boat, travelMargin }, time = 0) => {
        const { width, height } = canvas;
        const phase = profile.offset * 2 * Math.PI + time * .65;
        const heightAt = (ratio) => {
            const angle = ratio * profile.cycles * 2 * Math.PI + phase;
            const swell = Math.sin(angle) + .18 * Math.sin(angle * 2 + ratio * Math.PI);
            return .49 + profile.amplitude * swell;
        };

        context.clearRect(0, 0, width, height);
        context.beginPath();
        for (let step = 0; step <= 96; step += 1) {
            const ratio = step / 96;
            context.lineTo(ratio * width, height * heightAt(ratio));
        }
        context.lineTo(width, height);
        context.lineTo(0, height);
        context.closePath();
        context.fill();

        if (boat) {
            const progress = (.24 + travelMargin + time / 22) % (1 + 2 * travelMargin) - travelMargin;
            const slope = (heightAt(progress + .01) - heightAt(progress - .01)) * height;
            const angle = Math.atan2(slope, width * .02) * 180 / Math.PI;
            boat.style.left = `${progress * 100}%`;
            boat.style.top = `${heightAt(progress) * 100}%`;
            boat.style.transform = `translate(-50%, -88%) rotate(${Math.max(-12, Math.min(12, angle))}deg)`;
        }
    };

    const resize = (wave) => {
        const { canvas, context, boat } = wave;
        const scale = Math.min(window.devicePixelRatio || 1, 2);
        canvas.width = Math.round(canvas.clientWidth * scale);
        canvas.height = Math.round(canvas.clientHeight * scale);
        context.fillStyle = getComputedStyle(canvas).color;
        if (boat) wave.travelMargin = boat.offsetWidth / (canvas.clientWidth || 1);
        draw(wave);
    };

    const sizes = new ResizeObserver((entries) => {
        entries.forEach(({ target }) => resize(waves.get(target)));
    });

    canvases.forEach((canvas) => {
        const context = canvas.getContext("2d");
        const baseProfile = profiles[canvas.dataset.wave];
        if (!context || !baseProfile) return;

        // Keep this variation when the canvas is resized.
        const profile = {
            ...baseProfile,
            amplitude: baseProfile.amplitude * (.9 + Math.random() * .2),
            offset: baseProfile.offset + (Math.random() - .5) * .4,
        };
        const boat = canvas.parentElement.querySelector(".footer-wave-boat");
        const wave = { canvas, context, profile, boat };
        waves.set(canvas, wave);
        resize(wave);
        canvas.parentElement.classList.add("is-drawn");
        sizes.observe(canvas);
    });

    const footer = [...waves.values()].find((wave) => wave.boat);
    if (!footer || !("IntersectionObserver" in window)) return;

    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let visible = false;
    let frame = null;
    let start = null;

    const animate = (time) => {
        start ??= time;
        draw(footer, (time - start) / 1000);
        frame = window.requestAnimationFrame(animate);
    };

    const updateMotion = () => {
        if (visible && !motion.matches) {
            if (frame === null) frame = window.requestAnimationFrame(animate);
        } else {
            if (frame !== null) window.cancelAnimationFrame(frame);
            frame = null;
            start = null;
            if (motion.matches) draw(footer);
        }
    };

    const visibility = new IntersectionObserver(([entry]) => {
        visible = entry.isIntersecting;
        updateMotion();
    });
    visibility.observe(footer.canvas);
    motion.addEventListener("change", updateMotion);
}

function setupVoyageMotion() {
    const wave = document.querySelector(".voyage-wave");
    const track = document.querySelector(".voyage-track");
    const route = document.querySelector(".voyage-boat-route");
    const boat = route?.querySelector("img");
    const sailingPath = wave?.querySelector(".voyage-sailing-path");
    if (!wave || !track || !route || !boat || !sailingPath) return;

    const motionPreference = window.matchMedia("(prefers-reduced-motion: reduce)");
    let animationFrame = null;

    const getPointAtX = (targetX) => {
        const totalLength = sailingPath.getTotalLength();
        let start = 0;
        let end = totalLength;

        for (let iteration = 0; iteration < 18; iteration += 1) {
            const middle = (start + end) / 2;
            if (sailingPath.getPointAtLength(middle).x < targetX) start = middle;
            else end = middle;
        }

        const length = (start + end) / 2;
        return { point: sailingPath.getPointAtLength(length), length, totalLength };
    };

    const renderBoat = () => {
        const boatWidth = route.offsetWidth;
        const boatHeight = boat.offsetHeight;
        const trackBox = track.getBoundingClientRect();
        const waveBox = wave.getBoundingClientRect();
        const routeBox = route.getBoundingClientRect();
        const centerViewportX = routeBox.left + (boatWidth / 2);
        const svgX = Math.max(0, Math.min(1440, ((centerViewportX - waveBox.left) / waveBox.width) * 1440));
        const sample = getPointAtX(svgX);
        const previous = sailingPath.getPointAtLength(Math.max(0, sample.length - 4));
        const next = sailingPath.getPointAtLength(Math.min(sample.totalLength, sample.length + 4));
        const slopeX = (next.x - previous.x) * (waveBox.width / 1440);
        const slopeY = (next.y - previous.y) * (waveBox.height / 150);
        const angle = Math.max(-8, Math.min(8, Math.atan2(slopeY, slopeX) * (180 / Math.PI)));
        const top = (waveBox.top - trackBox.top) + (sample.point.y * (waveBox.height / 150)) - (boatHeight * .91);

        boat.style.transform = `translateY(${top}px) rotate(${angle}deg)`;
        animationFrame = window.requestAnimationFrame(renderBoat);
    };

    const updateMotion = () => {
        if (animationFrame) window.cancelAnimationFrame(animationFrame);

        if (motionPreference.matches) {
            wave.pauseAnimations?.();
            track.classList.remove("is-motion-driven");
            boat.style.removeProperty("transform");
            return;
        }

        wave.unpauseAnimations?.();
        track.classList.add("is-motion-driven");
        animationFrame = window.requestAnimationFrame(renderBoat);
    };

    updateMotion();
    motionPreference.addEventListener?.("change", updateMotion);
}

document.addEventListener("DOMContentLoaded", () => {
    setupMobileMenu();
    setupRevealAnimation();
    setupSectionWaves();
    setupVoyageMotion();
    updateFooterYear();
});
