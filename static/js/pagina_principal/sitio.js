const mobileNavigation = document.querySelector(".mobile-nav");
const desktopDropdowns = document.querySelectorAll(".site-nav .nav-dropdown");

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
