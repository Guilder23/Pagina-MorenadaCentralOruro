document.body.dataset.pageEnhanced = "galeria";

const galleryButtons = document.querySelectorAll("[data-gallery-open]");
if (galleryButtons.length && typeof HTMLDialogElement !== "undefined") {
    const dialog = document.createElement("dialog");
    const closeButton = document.createElement("button");
    const image = document.createElement("img");
    const caption = document.createElement("p");

    dialog.className = "gallery-lightbox";
    dialog.setAttribute("aria-label", "Visor de fotografías");
    closeButton.type = "button";
    closeButton.textContent = "Cerrar";
    image.alt = "";
    dialog.append(closeButton, image, caption);
    document.body.append(dialog);

    let activeButton;
    const closeDialog = () => {
        dialog.close();
        if (activeButton) activeButton.focus();
    };

    galleryButtons.forEach((button) => {
        button.addEventListener("click", () => {
            const photo = button.querySelector("img");
            if (!photo || typeof dialog.showModal !== "function") return;
            activeButton = button;
            image.src = photo.src;
            image.alt = photo.alt;
            caption.textContent = button.getAttribute("aria-label") || "";
            dialog.showModal();
            closeButton.focus();
        });
    });

    closeButton.addEventListener("click", closeDialog);
    dialog.addEventListener("cancel", (event) => {
        event.preventDefault();
        closeDialog();
    });
    dialog.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        event.preventDefault();
        closeDialog();
    });
    dialog.addEventListener("click", (event) => {
        if (event.target === dialog) closeDialog();
    });
}
