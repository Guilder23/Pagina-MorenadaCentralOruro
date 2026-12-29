const mobileNavigation = document.querySelector(".mobile-nav");
const desktopDropdowns = document.querySelectorAll(".site-nav .nav-dropdown");
const siteHeader = document.querySelector(".site-header");

if (siteHeader) {
    let previousScrollY = window.scrollY;

    window.addEventListener("scroll", () => {
        const currentScrollY = window.scrollY;
        const scrollDifference = currentScrollY - previousScrollY;
        const navigationIsOpen = Boolean(mobileNavigation && mobileNavigation.open)
            || Array.from(desktopDropdowns).some((dropdown) => dropdown.open);

        if (currentScrollY < 80) {
            siteHeader.classList.remove("is-hidden", "is-fixed");
            previousScrollY = currentScrollY;
            return;
        }

        if (navigationIsOpen) {
            if (siteHeader.classList.contains("site-header-cover")) {
                siteHeader.classList.add("is-fixed");
            }
            siteHeader.classList.remove("is-hidden");
        } else if (Math.abs(scrollDifference) < 6) {
            return;
        } else if (scrollDifference < 0) {
            if (siteHeader.classList.contains("site-header-cover")) {
                siteHeader.classList.add("is-fixed");
            }
            siteHeader.classList.remove("is-hidden");
        } else {
            siteHeader.classList.add("is-hidden");
        }

        previousScrollY = currentScrollY;
    }, { passive: true });
}

desktopDropdowns.forEach((dropdown) => {
    dropdown.addEventListener("toggle", () => {
        if (!dropdown.open) return;
        desktopDropdowns.forEach((other) => {
            if (other !== dropdown) other.open = false;
        });
    });
});

document.addEventListener("click", (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;

    desktopDropdowns.forEach((dropdown) => {
        if (!dropdown.contains(target)) dropdown.open = false;
    });
    if (mobileNavigation && !mobileNavigation.contains(target)) {
        mobileNavigation.open = false;
    }
    if (mobileNavigation && target.closest(".mobile-nav a")) {
        mobileNavigation.open = false;
    }
});

document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape") return;
    desktopDropdowns.forEach((dropdown) => {
        dropdown.open = false;
    });
    if (mobileNavigation) mobileNavigation.open = false;
});
