document.body.dataset.pageEnhanced = "cancionero";

document.querySelectorAll(".song-content audio").forEach((audio) => {
    audio.addEventListener("play", () => {
        document.querySelectorAll(".song-content audio").forEach((otherAudio) => {
            if (otherAudio !== audio) otherAudio.pause();
        });
    });
});
