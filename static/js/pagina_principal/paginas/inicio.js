document.body.dataset.pageEnhanced = "inicio";

const coverCarousel = document.querySelector("[data-cover-carousel]");

if (coverCarousel) {
    const slides = Array.from(coverCarousel.querySelectorAll("[data-cover-slide]"));
    const controls = coverCarousel.querySelector(".cover-carousel-controls");
    const toggleButton = coverCarousel.querySelector("[data-cover-toggle]");
    const dots = Array.from(coverCarousel.querySelectorAll("[data-cover-slide-to]"));
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    if (slides.length > 1 && controls && toggleButton) {
        let activeIndex = slides.findIndex((slide) => slide.classList.contains("is-active"));
        let pausedByUser = reducedMotion.matches;
        let pointerOverCarousel = false;
        let timerId = null;
        const title = coverCarousel.querySelector("[data-cover-title]");
        const author = coverCarousel.querySelector("[data-cover-author]");
        const license = coverCarousel.querySelector("[data-cover-license]");
        const toggleIcon = toggleButton.querySelector("i");

        const renderSlide = (index) => {
            activeIndex = (index + slides.length) % slides.length;
            const activeSlide = slides[activeIndex];

            slides.forEach((slide, slideIndex) => {
                slide.classList.toggle("is-active", slideIndex === activeIndex);
            });
            dots.forEach((dot, dotIndex) => {
                if (dotIndex === activeIndex) {
                    dot.setAttribute("aria-current", "true");
                } else {
                    dot.removeAttribute("aria-current");
                }
            });

            if (title) title.textContent = activeSlide.dataset.title;
            if (author) {
                author.textContent = activeSlide.dataset.author;
                author.href = activeSlide.dataset.source;
            }
            if (license) {
                license.textContent = activeSlide.dataset.license;
                license.href = activeSlide.dataset.licenseUrl;
            }
        };

        const syncPlayback = () => {
            window.clearInterval(timerId);
            toggleButton.setAttribute("aria-pressed", String(pausedByUser));
            toggleButton.setAttribute(
                "aria-label",
                pausedByUser ? "Reanudar carrusel" : "Pausar carrusel",
            );
            toggleButton.title = pausedByUser ? "Reanudar carrusel" : "Pausar carrusel";
            if (toggleIcon) {
                toggleIcon.classList.toggle("fa-play", pausedByUser);
                toggleIcon.classList.toggle("fa-pause", !pausedByUser);
            }

            if (!pausedByUser && !pointerOverCarousel && !document.hidden) {
                timerId = window.setInterval(() => renderSlide(activeIndex + 1), 6000);
            }
        };

        dots.forEach((dot) => {
            dot.addEventListener("click", () => {
                renderSlide(Number(dot.dataset.coverSlideTo));
                syncPlayback();
            });
        });
        toggleButton.addEventListener("click", () => {
            pausedByUser = !pausedByUser;
            syncPlayback();
        });
        coverCarousel.addEventListener("pointerenter", () => {
            pointerOverCarousel = true;
            syncPlayback();
        });
        coverCarousel.addEventListener("pointerleave", () => {
            pointerOverCarousel = false;
            syncPlayback();
        });
        document.addEventListener("visibilitychange", syncPlayback);
        reducedMotion.addEventListener("change", (event) => {
            if (event.matches) pausedByUser = true;
            syncPlayback();
        });

        controls.hidden = false;
        renderSlide(Math.max(activeIndex, 0));
        syncPlayback();
    }
}
