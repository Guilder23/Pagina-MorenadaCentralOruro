document.body.dataset.pageEnhanced = "inicio";

const COVER_CAROUSEL_INTERVAL_MS = 4000;
const NEWS_CAROUSEL_INTERVAL_MS = 4000;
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
        const toggleIcon = toggleButton.querySelector("i");

        const renderSlide = (index) => {
            activeIndex = (index + slides.length) % slides.length;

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
                timerId = window.setInterval(() => renderSlide(activeIndex + 1), COVER_CAROUSEL_INTERVAL_MS);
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

const newsCarousel = document.querySelector("[data-news-carousel]");

if (newsCarousel) {
    const slides = Array.from(newsCarousel.querySelectorAll("[data-news-slide]"));
    const controls = newsCarousel.querySelector("[data-news-controls]");
    const previousButton = newsCarousel.querySelector("[data-news-previous]");
    const nextButton = newsCarousel.querySelector("[data-news-next]");
    const position = newsCarousel.querySelector("[data-news-position]");
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    if (slides.length > 1 && controls && previousButton && nextButton && position) {
        let activeIndex = slides.findIndex((slide) => !slide.hidden);
        let pointerOverCarousel = false;
        let focusWithinCarousel = false;
        let timerId = null;

        const renderSlide = (index) => {
            activeIndex = (index + slides.length) % slides.length;
            slides.forEach((slide, slideIndex) => {
                slide.hidden = slideIndex !== activeIndex;
            });
            position.textContent = `${activeIndex + 1} de ${slides.length}`;
        };

        const syncPlayback = () => {
            window.clearInterval(timerId);
            if (!reducedMotion.matches && !pointerOverCarousel && !focusWithinCarousel && !document.hidden) {
                timerId = window.setInterval(
                    () => renderSlide(activeIndex + 1),
                    NEWS_CAROUSEL_INTERVAL_MS,
                );
            }
        };

        previousButton.addEventListener("click", () => {
            renderSlide(activeIndex - 1);
            syncPlayback();
        });
        nextButton.addEventListener("click", () => {
            renderSlide(activeIndex + 1);
            syncPlayback();
        });
        newsCarousel.addEventListener("pointerenter", () => {
            pointerOverCarousel = true;
            syncPlayback();
        });
        newsCarousel.addEventListener("pointerleave", () => {
            pointerOverCarousel = false;
            syncPlayback();
        });
        newsCarousel.addEventListener("focusin", () => {
            focusWithinCarousel = true;
            syncPlayback();
        });
        newsCarousel.addEventListener("focusout", (event) => {
            if (!newsCarousel.contains(event.relatedTarget)) {
                focusWithinCarousel = false;
                syncPlayback();
            }
        });
        document.addEventListener("visibilitychange", syncPlayback);
        reducedMotion.addEventListener("change", syncPlayback);
        controls.hidden = false;
        renderSlide(Math.max(activeIndex, 0));
        syncPlayback();
    }
}

const indexCarousel = document.querySelector("[data-index-carousel]");

if (indexCarousel) {
    const track = indexCarousel.querySelector("[data-index-track]");
    const viewport = indexCarousel.querySelector(".home-index");
    const slides = Array.from(indexCarousel.querySelectorAll("[data-index-slide]"));
    const controls = indexCarousel.querySelector("[data-index-controls]");
    const previousButton = indexCarousel.querySelector("[data-index-previous]");
    const nextButton = indexCarousel.querySelector("[data-index-next]");
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    if (track && viewport && slides.length > 1 && controls && previousButton && nextButton) {
        const originalCount = slides.length;
        const cloneSlides = () => slides.map((slide) => {
            const clone = slide.cloneNode(true);
            clone.classList.add("home-index-slide-clone");
            clone.removeAttribute("data-index-slide");
            clone.setAttribute("aria-hidden", "true");
            clone.setAttribute("inert", "");
            return clone;
        });
        const leadingClones = cloneSlides();
        const trailingClones = cloneSlides();
        track.prepend(...leadingClones);
        track.append(...trailingClones);
        const allSlides = [...leadingClones, ...slides, ...trailingClones];
        let activeIndex = originalCount;
        let interactionActive = false;
        let timerId = null;

        const slideStepWidth = () => {
            const firstSlide = slides[0].getBoundingClientRect();
            const secondSlide = slides[1].getBoundingClientRect();
            return secondSlide.left - firstSlide.left;
        };

        const visibleSlideCount = () => {
            const stepWidth = slideStepWidth();
            return stepWidth > 0
                ? Math.max(1, Math.round(viewport.clientWidth / stepWidth))
                : 1;
        };

        const updateVisibility = () => {
            const visibleCount = visibleSlideCount();
            allSlides.forEach((slide, slideIndex) => {
                const isInactive = slideIndex < activeIndex || slideIndex >= activeIndex + visibleCount;
                slide.setAttribute("aria-hidden", String(isInactive));
                slide.toggleAttribute("inert", isInactive);
            });
        };

        const setTrackPosition = () => {
            const stepWidth = slideStepWidth();
            const step = stepWidth && track.clientWidth
                ? (stepWidth / track.clientWidth) * 100
                : 0;
            track.style.transform = `translateX(-${activeIndex * step}%)`;
        };

        const renderSlide = (index) => {
            activeIndex = index;
            setTrackPosition();
            updateVisibility();
        };

        track.addEventListener("transitionend", (event) => {
            if (event.target !== track) return;
            if (activeIndex < originalCount) {
                activeIndex += originalCount;
            } else if (activeIndex >= originalCount * 2) {
                activeIndex -= originalCount;
            } else {
                return;
            }
            track.style.transition = "none";
            setTrackPosition();
            updateVisibility();
            window.requestAnimationFrame(() => {
                window.requestAnimationFrame(() => {
                    track.style.transition = "";
                });
            });
        });

        const syncPlayback = () => {
            window.clearInterval(timerId);
            if (!reducedMotion.matches && !interactionActive && !document.hidden) {
                timerId = window.setInterval(() => renderSlide(activeIndex + 1), 2000);
            }
        };

        indexCarousel.classList.add("is-carousel");
        previousButton.addEventListener("click", () => {
            renderSlide(activeIndex - 1);
            syncPlayback();
        });
        nextButton.addEventListener("click", () => {
            renderSlide(activeIndex + 1);
            syncPlayback();
        });
        indexCarousel.addEventListener("pointerenter", () => {
            interactionActive = true;
            syncPlayback();
        });
        indexCarousel.addEventListener("pointerleave", () => {
            interactionActive = false;
            syncPlayback();
        });
        indexCarousel.addEventListener("focusin", () => {
            interactionActive = true;
            syncPlayback();
        });
        indexCarousel.addEventListener("focusout", (event) => {
            if (!indexCarousel.contains(event.relatedTarget)) {
                interactionActive = false;
                syncPlayback();
            }
        });
        document.addEventListener("visibilitychange", syncPlayback);
        reducedMotion.addEventListener("change", syncPlayback);
        window.addEventListener("resize", () => renderSlide(activeIndex));
        renderSlide(activeIndex);
        controls.hidden = false;
        syncPlayback();
    }
}
