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
        if (window.innerWidth > 820) closeMenu();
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
    setupVoyageMotion();
    updateFooterYear();
});
